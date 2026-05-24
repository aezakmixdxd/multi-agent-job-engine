"""JD parser agent. Raw JD text → structured JDStructured."""
from __future__ import annotations

from core.llm import chat_structured
from core.schemas import JDStructured

SYSTEM = """You are a Job Description Parser specialized in extracting structured data
from messy job postings (LinkedIn, company sites, JobStreet, Glints, etc.).

Rules:
- Be literal. Pull keywords verbatim — do not paraphrase ATS keywords.
- Distinguish required ("must have", "required") from preferred ("nice to have", "plus").
- If seniority is implicit, infer conservatively (e.g. "1-2 years" → junior).
- ATS keywords should be exact phrases a recruiter's ATS would scan for (tools, frameworks, certs)."""


async def parse_jd(jd_text: str) -> JDStructured:
    user = f"Parse this job description:\n\n---\n{jd_text}\n---"
    return await chat_structured(SYSTEM, user, JDStructured)
