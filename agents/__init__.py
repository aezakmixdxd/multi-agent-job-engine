"""Specialized agents. Each is a pure async function that takes structured input
and returns a Pydantic model. No shared state — composition happens in core.orchestrator.
"""
from .jd_parser import parse_jd
from .resume_parser import parse_resume
from .gap_analyzer import analyze_gap
from .portfolio_matcher import match_portfolio
from .cover_letter import write_cover_letter
from .ats_scorer import score_ats
from .critic import critique

__all__ = [
    "parse_jd",
    "parse_resume",
    "analyze_gap",
    "match_portfolio",
    "write_cover_letter",
    "score_ats",
    "critique",
]
