"""Gap analyzer agent. Compares JD requirements vs resume → fit score + gaps."""
from __future__ import annotations

import json

from core.llm import chat_structured
from core.schemas import GapAnalysis, JDStructured, ResumeStructured

SYSTEM = """You are a Gap Analyzer. Compare a job description against a candidate's resume
and produce an honest, actionable fit assessment.

Rules:
- Score 0-100. Anchor: 90+ = strong fit, 70-89 = applyable with tailoring,
  50-69 = stretch, <50 = significant retraining needed.
- "matched" = skill in JD AND clearly present in resume (cite evidence).
- "missing" = required by JD AND absent/unclear in resume.
- "transferable" = candidate has adjacent skills that could substitute (cite evidence + how to frame).
- Be specific in recommendations: "build a small Streamlit dashboard with Plotly to demonstrate X"
  rather than "learn data viz"."""


async def analyze_gap(jd: JDStructured, resume: ResumeStructured) -> GapAnalysis:
    user = (
        f"JOB DESCRIPTION:\n{jd.model_dump_json(indent=2)}\n\n"
        f"CANDIDATE RESUME:\n{resume.model_dump_json(indent=2)}\n\n"
        "Produce the gap analysis."
    )
    return await chat_structured(SYSTEM, user, GapAnalysis)
