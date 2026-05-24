"""Streamlit demo UI. Run: streamlit run ui/app.py"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.orchestrator import run_pipeline  # noqa: E402

st.set_page_config(page_title="Multi-Agent Job Engine", page_icon="🎯", layout="wide")
st.title("🎯 Multi-Agent Job Application Engine")
st.caption("JD → 7-agent pipeline → tailored cover letter, ATS score, gap analysis, interview prep")

with st.sidebar:
    st.header("Inputs")
    jd_input = st.text_area("Job description (text or URL)", height=200)
    resume_file = st.file_uploader("Resume (PDF / DOCX / TXT)", type=["pdf", "docx", "txt", "md"])
    resume_text = st.text_area("...or paste resume text", height=150)
    run_btn = st.button("🚀 Run Pipeline", type="primary", use_container_width=True)

if run_btn:
    if not jd_input:
        st.error("JD is required.")
        st.stop()

    resume_source = None
    if resume_file:
        target = ROOT / "uploads" / resume_file.name
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(resume_file.read())
        resume_source = str(target)
    elif resume_text:
        resume_source = resume_text
    else:
        st.error("Provide resume file or text.")
        st.stop()

    with st.spinner("Running 7-agent pipeline..."):
        pkg = asyncio.run(run_pipeline(jd_input, resume_source))

    c1, c2, c3 = st.columns(3)
    c1.metric("Fit Score", f"{pkg.gap.overall_fit_score}/100")
    c2.metric("ATS Score", f"{pkg.ats.score}/100", f"{pkg.ats.keyword_coverage_pct:.0f}% kw")
    c3.metric("Critic", "✅ Approved" if pkg.critic.approve else f"⚠️ {pkg.critic.severity}")

    tabs = st.tabs(["📋 JD", "📊 Gap", "💼 Portfolio", "✉️ Cover Letter", "🎯 ATS", "🧪 Critic", "🎤 Interview"])
    with tabs[0]:
        st.json(pkg.jd.model_dump())
    with tabs[1]:
        st.write(f"**Summary:** {pkg.gap.summary}")
        st.write("### Matched"); st.json([m.model_dump() for m in pkg.gap.matched])
        st.write("### Missing"); st.json([m.model_dump() for m in pkg.gap.missing])
        st.write("### Transferable"); st.json([m.model_dump() for m in pkg.gap.transferable])
    with tabs[2]:
        for p in pkg.portfolio.top_picks:
            st.subheader(p.title)
            st.write(p.why_relevant)
            for b in p.bullet_points:
                st.markdown(f"- {b}")
        if pkg.portfolio.suggested_new_projects:
            st.write("### Suggested new projects")
            for s in pkg.portfolio.suggested_new_projects:
                st.markdown(f"- {s}")
    with tabs[3]:
        st.code(pkg.cover_letter.render(), language="text")
    with tabs[4]:
        st.write(f"**Score:** {pkg.ats.score}/100 — coverage {pkg.ats.keyword_coverage_pct:.0f}%")
        st.write("**Matched:**", ", ".join(pkg.ats.matched_keywords) or "none")
        st.write("**Missing:**", ", ".join(pkg.ats.missing_keywords) or "none")
        if pkg.ats.formatting_warnings:
            st.warning("\n".join(pkg.ats.formatting_warnings))
        if pkg.ats.quick_fixes:
            st.write("**Quick fixes:**")
            for f in pkg.ats.quick_fixes:
                st.markdown(f"- {f}")
    with tabs[5]:
        st.write(f"**Approved:** {pkg.critic.approve}  |  **Severity:** {pkg.critic.severity}")
        if pkg.critic.issues:
            st.write("### Issues"); [st.markdown(f"- {i}") for i in pkg.critic.issues]
        if pkg.critic.rewrite_suggestions:
            st.write("### Rewrite suggestions"); [st.markdown(f"- {s}") for s in pkg.critic.rewrite_suggestions]
    with tabs[6]:
        for i, q in enumerate(pkg.interview_prep, 1):
            st.markdown(f"**Q{i}.** {q}")

    with st.expander("📦 Raw package JSON"):
        st.json(pkg.model_dump())
    st.success(f"Done in {pkg.metadata['timings'].get('total', 0)}s")
