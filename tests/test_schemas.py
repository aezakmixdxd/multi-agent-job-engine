"""Schema sanity check — runs without LLM."""
from core.schemas import (
    ATSScore,
    CoverLetter,
    CriticVerdict,
    GapAnalysis,
    GapItem,
    JDStructured,
    JobApplicationPackage,
    PortfolioMatch,
    PortfolioPick,
    ResumeStructured,
)


def test_cover_letter_render():
    cl = CoverLetter(
        subject_line="Application: DA — Dimas",
        greeting="Hi team,",
        opening="Opening line.",
        body_paragraphs=["B1", "B2"],
        closing="Thanks.",
        signature="Dimas",
    )
    rendered = cl.render()
    assert "Subject: Application: DA — Dimas" in rendered
    assert "Hi team," in rendered
    assert "B1" in rendered
    print("✅ CoverLetter.render works.")


def test_full_package_assembly():
    pkg = JobApplicationPackage(
        jd=JDStructured(job_title="DA", company="X", raw_summary="."),
        resume=ResumeStructured(full_name="D", summary="."),
        gap=GapAnalysis(overall_fit_score=80, matched=[], missing=[], transferable=[], summary="."),
        portfolio=PortfolioMatch(top_picks=[]),
        cover_letter=CoverLetter(
            subject_line="x", greeting="x", opening="x",
            body_paragraphs=["x"], closing="x", signature="x",
        ),
        ats=ATSScore(
            score=70, keyword_coverage_pct=80.0,
            matched_keywords=[], missing_keywords=[],
            formatting_warnings=[], quick_fixes=[],
        ),
        critic=CriticVerdict(approve=True, issues=[], rewrite_suggestions=[], severity="low"),
        interview_prep=["q1"],
    )
    j = pkg.model_dump_json()
    assert "DA" in j
    print("✅ Full package serializes.")


if __name__ == "__main__":
    test_cover_letter_render()
    test_full_package_assembly()
