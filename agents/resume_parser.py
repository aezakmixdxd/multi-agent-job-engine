"""Resume parser agent. Raw resume text → structured ResumeStructured."""
from __future__ import annotations

from core.llm import chat_structured
from core.schemas import ResumeStructured

SYSTEM = """You are a Resume Parser. Extract structured data from a candidate's resume.

Rules:
- Preserve metrics and quantifiers verbatim ("cut latency 40%", "managed 5-person team").
- experience entries: {company, role, period, bullets: [...]}
- projects entries: {name, stack, summary, link?, bullets: [...]}
- education entries: {school, degree, period, gpa?}
- Skills should be deduplicated and normalized (e.g. "py" → "Python")."""


async def parse_resume(resume_text: str) -> ResumeStructured:
    user = f"Parse this resume:\n\n---\n{resume_text}\n---"
    return await chat_structured(SYSTEM, user, ResumeStructured)
