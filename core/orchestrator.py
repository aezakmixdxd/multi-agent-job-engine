"""Multi-agent orchestrator.

Long-chain logic flow:

    [JD text]                    [Resume text]
        │                              │
        ▼                              ▼
  parse_jd  ────────┐         ┌──── parse_resume      (parallel, stage 1)
                    ▼         ▼
                  analyze_gap                          (stage 2: depends on both)
                    │         │
        ┌───────────┼─────────┼──────────────┐
        ▼           ▼         ▼              ▼
  match_portfolio  score_ats  (interview_prep)        (parallel, stage 3)
        │           │
        └─────┬─────┘
              ▼
       write_cover_letter                              (stage 4: needs gap + portfolio)
              │
              ▼
          critique                                     (stage 5: reflection)
              │
              ▼
     [if not approved & severity=high] ──► rewrite cover letter ──► re-critique (1 retry)
              │
              ▼
   JobApplicationPackage
"""
from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, AsyncIterator

from agents import (
    analyze_gap,
    critique,
    match_portfolio,
    parse_jd,
    parse_resume,
    score_ats,
    write_cover_letter,
)
from core.io import fetch_jd, read_resume
from core.llm import chat
from core.schemas import (
    CoverLetter,
    JobApplicationPackage,
)

log = logging.getLogger(__name__)


async def _interview_prep(jd_json: str, gap_json: str) -> list[str]:
    """Lightweight side-task: 8 interview questions tailored to JD + gaps."""
    sys = (
        "You are an interview coach. Generate 8 likely questions a hiring manager will ask, "
        "tailored to the JD and the candidate's specific gaps. Mix: 2 behavioral, 4 technical "
        "(matching the JD), 2 about the gaps (so candidate is prepared to address weaknesses). "
        "Return ONLY a JSON array of 8 strings, no prose."
    )
    user = f"JD:\n{jd_json}\n\nGAPS:\n{gap_json}"
    raw = await chat(sys, user, json_mode=True, temperature=0.4)
    import json as _json
    try:
        data = _json.loads(raw)
        if isinstance(data, dict):
            for v in data.values():
                if isinstance(v, list):
                    return [str(x) for x in v][:8]
        if isinstance(data, list):
            return [str(x) for x in data][:8]
    except Exception:
        pass
    return []


async def _rewrite_cover_letter(original: CoverLetter, suggestions: list[str]) -> CoverLetter:
    from core.config import settings
    from core.llm import chat_structured

    sys = (
        "Apply the critic's suggestions to the cover letter. Preserve structure (subject_line, "
        "greeting, opening, body_paragraphs, closing, signature). Return the corrected JSON."
    )
    user = (
        f"ORIGINAL:\n{original.model_dump_json(indent=2)}\n\n"
        f"CRITIC SUGGESTIONS:\n" + "\n".join(f"- {s}" for s in suggestions) + "\n\n"
        "Return the rewritten cover letter as JSON."
    )
    return await chat_structured(sys, user, CoverLetter, model=settings.model_cover, temperature=0.4)


async def run_pipeline(
    jd_source: str,
    resume_source: str,
    progress: AsyncIterator | None = None,
) -> JobApplicationPackage:
    """End-to-end pipeline. Returns full package."""
    started = time.monotonic()
    metadata: dict[str, Any] = {"timings": {}}

    # Stage 0: ingest
    t = time.monotonic()
    jd_text, resume_text = await asyncio.gather(
        fetch_jd(jd_source),
        asyncio.to_thread(read_resume, resume_source),
    )
    metadata["timings"]["ingest"] = round(time.monotonic() - t, 2)
    log.info("ingest done in %.2fs", metadata["timings"]["ingest"])

    # Stage 1: parse JD + resume in parallel
    t = time.monotonic()
    jd, resume = await asyncio.gather(parse_jd(jd_text), parse_resume(resume_text))
    metadata["timings"]["parse"] = round(time.monotonic() - t, 2)
    log.info("parse done in %.2fs", metadata["timings"]["parse"])

    # Stage 2: gap analysis (depends on both)
    t = time.monotonic()
    gap = await analyze_gap(jd, resume)
    metadata["timings"]["gap"] = round(time.monotonic() - t, 2)
    log.info("gap done in %.2fs (fit=%d)", metadata["timings"]["gap"], gap.overall_fit_score)

    # Stage 3: portfolio + ATS + interview prep in parallel
    t = time.monotonic()
    portfolio, ats, prep = await asyncio.gather(
        match_portfolio(jd, resume),
        score_ats(jd, resume, resume_text),
        _interview_prep(jd.model_dump_json(), gap.model_dump_json()),
    )
    metadata["timings"]["portfolio_ats_prep"] = round(time.monotonic() - t, 2)

    # Stage 4: cover letter (needs gap + portfolio)
    t = time.monotonic()
    cover = await write_cover_letter(jd, resume, gap, portfolio)
    metadata["timings"]["cover_letter"] = round(time.monotonic() - t, 2)

    # Stage 5: critic + reflection loop
    t = time.monotonic()
    verdict = await critique(jd, gap, cover, ats)
    metadata["timings"]["critic_v1"] = round(time.monotonic() - t, 2)
    metadata["critic_rewrites"] = 0

    if not verdict.approve and verdict.severity == "high" and verdict.rewrite_suggestions:
        log.info("Critic rejected (high severity). Rewriting cover letter.")
        cover = await _rewrite_cover_letter(cover, verdict.rewrite_suggestions)
        verdict = await critique(jd, gap, cover, ats)
        metadata["critic_rewrites"] = 1
        metadata["timings"]["critic_v2"] = round(time.monotonic() - time.monotonic(), 2)

    metadata["timings"]["total"] = round(time.monotonic() - started, 2)
    metadata["fit_score"] = gap.overall_fit_score
    metadata["ats_score"] = ats.score
    metadata["approved"] = verdict.approve

    return JobApplicationPackage(
        jd=jd,
        resume=resume,
        gap=gap,
        portfolio=portfolio,
        cover_letter=cover,
        ats=ats,
        critic=verdict,
        interview_prep=prep,
        metadata=metadata,
    )


async def run_batch(
    jd_sources: list[str],
    resume_source: str,
    max_concurrent: int = 3,
) -> list[JobApplicationPackage]:
    """Run pipeline against N JDs with shared resume. Bounded concurrency."""
    sem = asyncio.Semaphore(max_concurrent)

    async def _one(jd: str) -> JobApplicationPackage:
        async with sem:
            try:
                return await run_pipeline(jd, resume_source)
            except Exception as e:
                log.error("Pipeline failed for %s: %s", jd[:60], e)
                raise

    return await asyncio.gather(*(_one(j) for j in jd_sources), return_exceptions=False)
