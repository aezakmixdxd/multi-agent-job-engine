"""Cover letter writer agent. Tailored, no clichés."""
from __future__ import annotations

from core.config import settings
from core.llm import chat_structured
from core.schemas import (
    CoverLetter,
    GapAnalysis,
    JDStructured,
    PortfolioMatch,
    ResumeStructured,
)

SYSTEM = """You are a Cover Letter Writer. Produce a tailored, human-sounding cover letter.

Strict rules:
- 280-380 words total in body_paragraphs combined.
- 3 body paragraphs: (1) hook + why this company, (2) proof via specific project + metric,
  (3) what you'd do in first 90 days.
- NO clichés: avoid "passionate", "results-driven", "team player", "synergy", "leverage",
  "I am writing to express my interest".
- Reference the company name and one specific JD responsibility.
- Tone: confident, direct, no overclaiming. Match candidate's seniority — for junior/intern
  applications, lead with curiosity + learning velocity, not fake authority.
- subject_line: "Application: [Role] — [Candidate Name]"."""


async def write_cover_letter(
    jd: JDStructured,
    resume: ResumeStructured,
    gap: GapAnalysis,
    portfolio: PortfolioMatch,
) -> CoverLetter:
    user = (
        f"JD:\n{jd.model_dump_json(indent=2)}\n\n"
        f"RESUME:\n{resume.model_dump_json(indent=2)}\n\n"
        f"GAP ANALYSIS:\n{gap.model_dump_json(indent=2)}\n\n"
        f"PORTFOLIO PICKS:\n{portfolio.model_dump_json(indent=2)}\n\n"
        "Write the cover letter."
    )
    return await chat_structured(SYSTEM, user, CoverLetter, model=settings.model_cover, temperature=0.6)
