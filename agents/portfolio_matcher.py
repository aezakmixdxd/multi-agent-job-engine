"""Portfolio matcher agent. Picks resume projects most relevant to JD; suggests new ones."""
from __future__ import annotations

from core.llm import chat_structured
from core.schemas import JDStructured, PortfolioMatch, ResumeStructured

SYSTEM = """You are a Portfolio Matcher. Given a JD and a candidate resume, identify which
existing projects (or experience entries) best demonstrate fit, and what new projects
would close the most important gaps.

Rules:
- top_picks: max 3, ranked by relevance. For each, write 2-4 STAR-style bullets a recruiter
  would scan in 6 seconds. Pull metrics from the resume verbatim if present.
- suggested_new_projects: concrete buildable scope (1-2 weeks each), tied to specific JD requirements.
  Format: "[Project name] — [stack] — demonstrates [JD requirement]".
- Skip generic advice. Be specific to THIS JD."""


async def match_portfolio(jd: JDStructured, resume: ResumeStructured) -> PortfolioMatch:
    user = (
        f"JD:\n{jd.model_dump_json(indent=2)}\n\n"
        f"RESUME:\n{resume.model_dump_json(indent=2)}"
    )
    return await chat_structured(SYSTEM, user, PortfolioMatch)
