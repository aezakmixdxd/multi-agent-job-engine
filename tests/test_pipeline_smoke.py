"""Smoke test with a stubbed LLM so you can verify wiring without API costs."""
from __future__ import annotations

import asyncio
import json
from unittest.mock import patch

from core.orchestrator import run_pipeline
from core.schemas import (
    ATSScore,
    CoverLetter,
    CriticVerdict,
    GapAnalysis,
    JDStructured,
    PortfolioMatch,
    PortfolioPick,
    ResumeStructured,
)


def _fake_response(schema):
    samples = {
        JDStructured: JDStructured(
            job_title="Junior Data Analyst",
            company="Aksara Data",
            location="Jakarta",
            seniority="junior",
            required_skills=["SQL", "Python", "pandas", "Statistics"],
            preferred_skills=["dbt", "BigQuery"],
            responsibilities=["Build SQL pipelines", "A/B test analysis"],
            keywords_ats=["SQL", "Python", "pandas", "BigQuery", "A/B testing"],
            raw_summary="Junior DA at fintech.",
        ),
        ResumeStructured: ResumeStructured(
            full_name="Dimas Rizki",
            contact={"email": "x@y.com"},
            summary="Aspiring DA",
            skills=["Python", "SQL", "pandas"],
            experience=[],
            education=[],
            projects=[],
            certifications=[],
        ),
        GapAnalysis: GapAnalysis(
            overall_fit_score=78,
            matched=[],
            missing=[],
            transferable=[],
            summary="Strong technical match, light on dbt.",
        ),
        PortfolioMatch: PortfolioMatch(
            top_picks=[PortfolioPick(
                title="Cohort Retention Notebook",
                why_relevant="Demonstrates SQL + cohort analysis directly applicable.",
                bullet_points=["1.5M rows analyzed", "Found 18% retention drop"],
            )],
        ),
        CoverLetter: CoverLetter(
            subject_line="Application: Junior Data Analyst — Dimas Rizki",
            greeting="Dear Aksara Data team,",
            opening="Aksara's focus on SEA fintech caught my attention.",
            body_paragraphs=["Body 1.", "Body 2.", "Body 3."],
            closing="Looking forward to talking.",
            signature="Dimas Rizki",
        ),
        ATSScore: ATSScore(
            score=72,
            keyword_coverage_pct=80.0,
            matched_keywords=["SQL", "Python", "pandas"],
            missing_keywords=["BigQuery"],
            formatting_warnings=[],
            quick_fixes=["Add 'BigQuery' to skills if relevant."],
        ),
        CriticVerdict: CriticVerdict(
            approve=True,
            issues=[],
            rewrite_suggestions=[],
            severity="low",
        ),
    }
    return samples[schema]


async def fake_chat_structured(system, user, schema, **kw):
    return _fake_response(schema)


async def fake_chat(system, user, **kw):
    return json.dumps([
        "Tell me about yourself.",
        "Walk me through a recent SQL query you optimized.",
        "How would you design an A/B test for onboarding?",
        "What's a hypothesis test you've run?",
        "How do you avoid p-hacking?",
        "Describe a time you turned ambiguous data into a recommendation.",
        "You're missing dbt — how would you ramp up?",
        "What's your weakness as an analyst?",
    ])


async def fake_fetch_jd(source: str) -> str:
    return source


def test_pipeline_smoke():
    with patch("core.orchestrator.fetch_jd", fake_fetch_jd), \
         patch("core.llm.chat_structured", fake_chat_structured), \
         patch("agents.jd_parser.chat_structured", fake_chat_structured), \
         patch("agents.resume_parser.chat_structured", fake_chat_structured), \
         patch("agents.gap_analyzer.chat_structured", fake_chat_structured), \
         patch("agents.portfolio_matcher.chat_structured", fake_chat_structured), \
         patch("agents.cover_letter.chat_structured", fake_chat_structured), \
         patch("agents.ats_scorer.chat_structured", fake_chat_structured), \
         patch("agents.critic.chat_structured", fake_chat_structured), \
         patch("core.orchestrator.chat", fake_chat):
        pkg = asyncio.run(run_pipeline("Junior DA at Aksara Data", "Dimas Rizki resume text"))

    assert pkg.gap.overall_fit_score == 78
    assert pkg.ats.score == 72
    assert pkg.critic.approve
    assert len(pkg.interview_prep) == 8
    assert "Junior Data Analyst" in pkg.cover_letter.subject_line
    assert pkg.metadata["timings"]["total"] >= 0
    print("✅ Pipeline smoke test passed.")
    print(f"   Fit: {pkg.gap.overall_fit_score} | ATS: {pkg.ats.score} | Approved: {pkg.critic.approve}")
    print(f"   Interview prep questions: {len(pkg.interview_prep)}")
    print(f"   Cover letter subject: {pkg.cover_letter.subject_line}")


if __name__ == "__main__":
    test_pipeline_smoke()
