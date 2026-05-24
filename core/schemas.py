"""Shared Pydantic models passed between agents."""
from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


# ---------- JD parser ----------

class JDStructured(BaseModel):
    job_title: str
    company: str
    location: str | None = None
    seniority: Literal["intern", "junior", "mid", "senior", "lead", "unknown"] = "unknown"
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    keywords_ats: list[str] = Field(default_factory=list, description="Verbatim phrases an ATS would match")
    raw_summary: str


# ---------- Resume parser ----------

class ResumeStructured(BaseModel):
    full_name: str
    contact: dict[str, str] = Field(default_factory=dict)
    summary: str
    skills: list[str] = Field(default_factory=list)
    experience: list[dict] = Field(default_factory=list)
    education: list[dict] = Field(default_factory=list)
    projects: list[dict] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


# ---------- Gap analyzer ----------

class GapItem(BaseModel):
    skill: str
    importance: Literal["must", "nice"]
    user_has_it: bool
    evidence: str | None = None
    recommendation: str | None = None


class GapAnalysis(BaseModel):
    overall_fit_score: int = Field(ge=0, le=100)
    matched: list[GapItem]
    missing: list[GapItem]
    transferable: list[GapItem]
    summary: str


# ---------- Portfolio matcher ----------

class PortfolioPick(BaseModel):
    title: str
    why_relevant: str
    bullet_points: list[str]
    metrics: list[str] = Field(default_factory=list)


class PortfolioMatch(BaseModel):
    top_picks: list[PortfolioPick]
    suggested_new_projects: list[str] = Field(default_factory=list)


# ---------- Cover letter ----------

class CoverLetter(BaseModel):
    subject_line: str
    greeting: str
    opening: str
    body_paragraphs: list[str]
    closing: str
    signature: str

    def render(self) -> str:
        parts = [
            f"Subject: {self.subject_line}",
            "",
            self.greeting,
            "",
            self.opening,
            "",
            *[p for p in self.body_paragraphs],
            "",
            self.closing,
            "",
            self.signature,
        ]
        return "\n".join(parts)


# ---------- ATS scorer ----------

class ATSScore(BaseModel):
    score: int = Field(ge=0, le=100)
    keyword_coverage_pct: float
    matched_keywords: list[str]
    missing_keywords: list[str]
    formatting_warnings: list[str]
    quick_fixes: list[str]


# ---------- Critic ----------

class CriticVerdict(BaseModel):
    approve: bool
    issues: list[str]
    rewrite_suggestions: list[str]
    severity: Literal["low", "medium", "high"]


# ---------- Final package ----------

class JobApplicationPackage(BaseModel):
    jd: JDStructured
    resume: ResumeStructured
    gap: GapAnalysis
    portfolio: PortfolioMatch
    cover_letter: CoverLetter
    ats: ATSScore
    critic: CriticVerdict
    interview_prep: list[str]
    metadata: dict = Field(default_factory=dict)
