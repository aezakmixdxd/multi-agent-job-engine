"""Critic agent. Reflection step — reviews cover letter + ATS output, flags issues."""
from __future__ import annotations

from core.config import settings
from core.llm import chat_structured
from core.schemas import ATSScore, CoverLetter, CriticVerdict, GapAnalysis, JDStructured

SYSTEM = """You are a brutally honest hiring-manager Critic. Review the generated application
artifacts and flag anything that would get this candidate rejected.

Specifically check:
1. Cover letter — does it overclaim? Generic clichés? Misalignment with seniority? Factual drift
   from the resume (claiming experience the candidate doesn't have)?
2. ATS score — if score < 65 and missing keywords are critical, flag as high severity.
3. Gap analysis — any "transferable" framings that would feel dishonest to a hiring manager?

Rules:
- approve: true only if no high-severity issues.
- severity: "high" if any factual fabrication or score-killer issue. "medium" for tone/clarity.
  "low" for nitpicks.
- rewrite_suggestions: concrete, line-level edits. Quote the original phrase + suggested replacement."""


async def critique(
    jd: JDStructured,
    gap: GapAnalysis,
    cover_letter: CoverLetter,
    ats: ATSScore,
) -> CriticVerdict:
    user = (
        f"JD:\n{jd.model_dump_json(indent=2)}\n\n"
        f"GAP:\n{gap.model_dump_json(indent=2)}\n\n"
        f"COVER LETTER:\n{cover_letter.render()}\n\n"
        f"ATS:\n{ats.model_dump_json(indent=2)}\n\n"
        "Review and produce verdict."
    )
    return await chat_structured(SYSTEM, user, CriticVerdict, model=settings.model_critic, temperature=0.1)
