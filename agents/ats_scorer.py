"""ATS scorer agent. Quantitative keyword/format scan."""
from __future__ import annotations

import re

from core.llm import chat_structured
from core.schemas import ATSScore, JDStructured, ResumeStructured

SYSTEM = """You are an ATS Compatibility Scorer. Evaluate how well a resume will pass
through Applicant Tracking Systems (Workday, Greenhouse, Lever, Taleo, etc.) for a given JD.

Rules:
- score 0-100. Weight: 60% keyword coverage, 25% formatting safety, 15% section completeness.
- keyword_coverage_pct: actual % of JD ATS keywords found in resume (compute precisely from inputs).
- formatting_warnings: things that break ATS parsing (tables, columns, images, headers/footers,
  special characters in headings, embedded text in graphics).
- quick_fixes: prioritized, copy-pasteable rewrites (e.g. "Replace 'data viz' with 'data visualization'").
- matched/missing keywords: cite the exact JD keyword."""


def _precompute_keyword_match(jd: JDStructured, resume_text: str) -> dict:
    """Deterministic precheck so the LLM can't hallucinate coverage."""
    resume_lc = resume_text.lower()
    matched, missing = [], []
    for kw in jd.keywords_ats:
        if re.search(r"\b" + re.escape(kw.lower()) + r"\b", resume_lc):
            matched.append(kw)
        else:
            missing.append(kw)
    total = len(jd.keywords_ats) or 1
    return {
        "matched": matched,
        "missing": missing,
        "coverage_pct": round(100 * len(matched) / total, 1),
    }


async def score_ats(jd: JDStructured, resume: ResumeStructured, raw_resume_text: str) -> ATSScore:
    precheck = _precompute_keyword_match(jd, raw_resume_text)
    user = (
        f"JD:\n{jd.model_dump_json(indent=2)}\n\n"
        f"RESUME (structured):\n{resume.model_dump_json(indent=2)}\n\n"
        f"DETERMINISTIC KEYWORD SCAN (use these numbers verbatim, do not recompute):\n"
        f"- Matched: {precheck['matched']}\n"
        f"- Missing: {precheck['missing']}\n"
        f"- Coverage: {precheck['coverage_pct']}%\n\n"
        "Produce the ATS score. matched_keywords/missing_keywords/keyword_coverage_pct "
        "MUST equal the deterministic scan above. Use your judgment for formatting + score."
    )
    return await chat_structured(SYSTEM, user, ATSScore)
