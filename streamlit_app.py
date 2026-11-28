from __future__ import annotations
import sys
from pathlib import Path

import streamlit as st

# Ensure src/ is importable when running `streamlit run streamlit_app.py`
ROOT = Path(__file__).resolve().parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
    
from src.job_fit_scorer.config import BORDERLINE_FIT_THRESHOLD,DEFAULT_RESUME_PATH,STRONG_FIT_THRESHOLD
from src.job_fit_scorer.ingest import extract_jd_from_image, extract_jd_from_text
from src.job_fit_scorer.schemas import FitReport
from src.job_fit_scorer.scorer import evaluate_job_fit
from src.job_fit_scorer.resume_builder import build_resume_json, resume_json_to_markdown




def load_default_resume() -> str:
    if not DEFAULT_RESUME_PATH.exists():
        return ""
    return DEFAULT_RESUME_PATH.read_text(encoding="utf-8")


def render_markdown_export(report: FitReport) -> str:
    """Format the FitReport into a clean downloadable Markdown document."""
    lines = [
        f"# Job Fit Report: {report.job_spec.role_title}",
        f"**Company:** {report.job_spec.company or 'Not specified'}",
        f"**Callback Probability:** {report.callback_probability}% (`{report.tier}`)",
        "",
        "## Score Breakdown",
        f"- **Must-Have Skills (50%):** {report.rubric.must_have_score}/100",
        f"- **Experience Depth (30%):** {report.rubric.experience_depth_score}/100",
        f"- **Domain & Bonus Fit (20%):** {report.rubric.domain_and_bonus_score}/100",
        "",
    ]
    if report.rubric.unmet_hard_blockers:
        lines.append("## Unmet Hard Blockers")
        lines.extend(f"- {b}" for b in report.rubric.unmet_hard_blockers)
        lines.append("")

    if report.callback_probability > STRONG_FIT_THRESHOLD:
        lines.append("## What This Job Emphasizes")
        lines.extend(f"- {item}" for item in report.job_emphasis_summary)
        lines.append("\n## How to Put Your Best Foot Forward")
        lines.extend(f"- {item}" for item in report.best_foot_forward)
        lines.append("\n## Tailored Interview Prep Questions")
        lines.extend(f"1. {q}" for q in report.interview_prep_questions)
        lines.append("\n## High-Signal Questions to Ask the Interviewer")
        lines.extend(f"- {q}" for q in report.questions_to_ask_interviewer)
    else:
        lines.append("## Lacking Gaps")
        lines.extend(f"- {gap}" for gap in report.lacking_gaps)
        lines.append("\n## Transferable Bridges in Your Background")
        lines.extend(f"- {bridge}" for bridge in report.transferable_bridges)

    return "\n".join(lines)


# --- Page Config --------------------------------------------------------------
st.set_page_config(page_title="Job Fit & Interview Copilot", page_icon="🎯", layout="wide")
st.title("🎯 Job Fit & Interview Copilot")
st.caption(
    "Upload a screenshot (or paste text) of any job description to check your callback odds "
    "against your default resume and generate tailored interview prep or gap analysis."
)

# --- Sidebar: Default Resume State & Optional Override ------------------------
""" with st.sidebar:
    st.header("📄 Active Resume")
    default_resume = load_default_resume()
    override_file = st.file_uploader(
        "Optional: override default resume (.md or .txt)",
        type=["md", "txt", "pdf", "jpeg"],
    )
    if override_file is not None:
        active_resume = override_file.read().decode("utf-8")
        st.success(f"Using uploaded resume: `{override_file.name}`")
    else:
        active_resume = default_resume
        if active_resume:
            st.info(f"Loaded default resume (`{DEFAULT_RESUME_PATH.name}`)")
        else:
            st.error("`data/default_resume.md` not found or empty!")

    with st.expander("Preview Active Resume"):
        st.markdown(active_resume or "_No resume loaded._") """
        
with st.sidebar:
    st.header("📄 Active Resume")
    default_resume = load_default_resume()

    if "built_resume_json" not in st.session_state:
        st.session_state["built_resume_json"] = None
    if "built_resume_md" not in st.session_state:
        st.session_state["built_resume_md"] = None
    if "built_resume_name" not in st.session_state:
        st.session_state["built_resume_name"] = None

    override_file = st.file_uploader(
        "Optional: upload resume (.md, .txt, .pdf, .jpeg)",
        type=["md", "txt", "pdf", "jpg", "jpeg", "png", "webp"],
        key="resume_override_uploader",
    )

    # Clear converted state if the user removes or swaps the uploaded file
    if override_file is None:
        st.session_state["built_resume_json"] = None
        st.session_state["built_resume_md"] = None
        st.session_state["built_resume_name"] = None
    elif st.session_state["built_resume_name"] != override_file.name:
        st.session_state["built_resume_json"] = None
        st.session_state["built_resume_md"] = None
        st.session_state["built_resume_name"] = override_file.name

    if override_file is not None:
        ext = Path(override_file.name).suffix.lower()

        # Convert to structured JSON -> Markdown on button click
        if st.button("Convert to Markdown", use_container_width=True):
            with st.spinner("Parsing resume into JSON and rendering Markdown..."):
                try:
                    profile, builder_provider = build_resume_json(
                        file_bytes=override_file.getvalue(),
                        filename=override_file.name,
                        mime_type=override_file.type or "application/octet-stream",
                    )
                    converted_md = resume_json_to_markdown(profile)
                    st.session_state["built_resume_json"] = profile.model_dump()
                    st.session_state["built_resume_md"] = converted_md
                    st.caption(f"Converted via `{builder_provider}`")
                except Exception as err:
                    st.error(f"Failed to convert resume: {err}")

        if st.session_state["built_resume_md"]:
            active_resume = st.session_state["built_resume_md"]
            st.success(f"Using Markdown built from `{override_file.name}`")
        elif ext in {".md", ".txt"}:
            active_resume = override_file.getvalue().decode("utf-8", errors="replace")
            st.info(
                f"Loaded raw `{override_file.name}`. Click **Convert to Markdown** "
                "to normalize via JSON schema."
            )
        else:
            active_resume = default_resume
            st.warning(
                f"`{override_file.name}` is a {ext or 'binary'} file—click **Convert to Markdown** "
                "to parse it into Markdown for scoring."
            )
    else:
        active_resume = default_resume
        if active_resume:
            st.info(f"Loaded default resume (`{DEFAULT_RESUME_PATH.name}`)")
        else:
            st.error("`data/default_resume.md` not found or empty!")

    if st.session_state["built_resume_md"] is not None:
        with st.expander("📝 Edit Converted Resume Markdown", expanded=True):
            edited_md = st.text_area(
                "Tweak or add missing details before scoring",
                value=st.session_state["built_resume_md"],
                height=320,
                key="resume_md_editor",
            )
            st.session_state["built_resume_md"] = edited_md
            active_resume = edited_md

        col_dl, col_save = st.columns(2)
        with col_dl:
            st.download_button(
                label="⬇️ Download .md",
                data=st.session_state["built_resume_md"],
                file_name=f"{Path(st.session_state['built_resume_name'] or 'resume').stem}.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with col_save:
            if st.button("💾 Save as Default", use_container_width=True):
                DEFAULT_RESUME_PATH.write_text(
                    st.session_state["built_resume_md"], encoding="utf-8"
                )
                st.success(f"Saved to `{DEFAULT_RESUME_PATH.name}`!")

    if st.session_state["built_resume_md"]:
        with st.expander("📝 Converted Resume Markdown"):
            st.code(st.session_state["built_resume_md"], language="markdown")
        st.download_button(
            label="⬇️ Download Converted Resume (.md)",
            data=st.session_state["built_resume_md"],
            file_name=f"{Path(st.session_state['built_resume_name'] or 'resume').stem}.md",
            mime="text/markdown",
            use_container_width=True,
        )

    with st.expander("Preview Active Resume"):
        st.markdown(active_resume or "_No resume loaded._")

# --- Main Input Area: Screenshot Upload or Text Paste -------------------------
tab_img, tab_txt = st.tabs(["📸 Upload JD Screenshot", "📝 Paste JD Text"])

uploaded_image = None
pasted_text = ""

with tab_img:
    uploaded_image = st.file_uploader(
        "Drop a screenshot of the job posting",
        type=["png", "jpg", "jpeg", "webp"],
    )
    if uploaded_image is not None:
        st.image(uploaded_image, caption="Uploaded JD Screenshot", width=420)

with tab_txt:
    pasted_text = st.text_area(
        "Or paste the full job description text here",
        height=220,
        placeholder="Paste job responsibilities, requirements, and qualifications...",
    )

analyze_clicked = st.button("Analyze Fit & Generate Plan", type="primary", use_container_width=True)

# --- Execution & Conditional Output -------------------------------------------
if analyze_clicked:
    if not active_resume.strip():
        st.error("Cannot score without a resume. Populate `data/default_resume.md` first.")
        st.stop()

    if uploaded_image is None and not pasted_text.strip():
        st.warning("Please upload a JD screenshot or paste the job description text first.")
        st.stop()

    with st.spinner("1/2 Extracting structured requirements from job posting..."):
        try:
            if uploaded_image is not None:
                job_spec, extract_provider = extract_jd_from_image(
                    uploaded_image.getvalue(),
                    mime_type=uploaded_image.type or "image/png",
                )
            else:
                job_spec, extract_provider = extract_jd_from_text(pasted_text)
        except Exception as err:
            st.error(f"Failed to parse job description: {err}")
            st.stop()

    with st.spinner("2/2 Scoring resume evidence and generating tailored guidance..."):
        try:
            report, score_provider = evaluate_job_fit(job_spec, active_resume)
        except Exception as err:
            st.error(f"Failed during fit evaluation: {err}")
            st.stop()

    st.divider()

    # Header Metrics
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Callback Probability", f"{report.callback_probability}%")
    col2.metric("Must-Haves (50%)", f"{report.rubric.must_have_score}/100")
    col3.metric("Experience Depth (30%)", f"{report.rubric.experience_depth_score}/100")
    col4.metric("Domain & Bonus (20%)", f"{report.rubric.domain_and_bonus_score}/100")

    st.caption(f"Extracted via `{extract_provider}` · Scored via `{score_provider}`")

    # Conditional Routing Banner & Content
    if report.callback_probability > STRONG_FIT_THRESHOLD:
        st.success(
            f"**Strong Fit ({report.callback_probability}% > {STRONG_FIT_THRESHOLD}%):** "
            f"High callback likelihood for **{job_spec.role_title}**. Prepare to interview!"
        )

        left, right = st.columns(2)
        with left:
            st.subheader("🎯 What the Job Emphasizes")
            for item in report.job_emphasis_summary:
                st.markdown(f"- {item}")

        with right:
            st.subheader("🚀 How to Put Your Best Foot Forward")
            for item in report.best_foot_forward:
                st.markdown(f"- {item}")

        st.subheader("🎤 Tailored Interview Prep Questions")
        for idx, q in enumerate(report.interview_prep_questions, start=1):
            st.markdown(f"**{idx}.** {q}")

        st.subheader("💡 Smart Questions to Ask the Interviewer")
        for q in report.questions_to_ask_interviewer:
            st.markdown(f"- {q}")

    elif report.callback_probability >= BORDERLINE_FIT_THRESHOLD:
        st.warning(
            f"**Borderline Fit ({report.callback_probability}% — between {BORDERLINE_FIT_THRESHOLD}% and {STRONG_FIT_THRESHOLD}%):** "
            "You have solid overlap, but specific gaps could hold back a callback."
        )
        left, right = st.columns(2)
        with left:
            st.subheader("⚠️ Gaps Lacking")
            for gap in report.lacking_gaps:
                st.markdown(f"- {gap}")
        with right:
            st.subheader("🌉 Transferable Bridges in Your Resume")
            for bridge in report.transferable_bridges:
                st.markdown(f"- {bridge}")

    else:
        st.error(
            f"**Low Fit ({report.callback_probability}% < {BORDERLINE_FIT_THRESHOLD}%):** "
            "Likely filtered out before interview unless you address major blockers."
        )
        if report.rubric.unmet_hard_blockers:
            st.subheader("🚫 Unmet Hard Blockers")
            for blocker in report.rubric.unmet_hard_blockers:
                st.markdown(f"- {blocker}")

        st.subheader("⚠️ Primary Gaps")
        for gap in report.lacking_gaps:
            st.markdown(f"- {gap}")

    # Evidence Audit & Extracted JD Inspection
    with st.expander("🔍 Inspect Requirement-by-Requirement Evidence"):
        for m in report.rubric.requirement_matches:
            badge = {"matched": "✅", "partial match": "🟡", "missing": "❌"}[m.status]
            st.markdown(f"{badge} **{m.requirement}** (`{m.status}`) — _{m.resume_evidence}_")

    with st.expander("📋 Inspect Extracted Job Posting JSON"):
        st.json(job_spec.model_dump())

    # Downloadable Report
    md_report = render_markdown_export(report)
    st.download_button(
        label="⬇️ Download Full Report (.md)",
        data=md_report,
        file_name=f"fit_report_{job_spec.role_title.lower().replace(' ', '_')}.md",
        mime="text/markdown",
    )