"""
LLM Hallucination Detection System — Streamlit Web Application
==============================================================
Run with: streamlit run app/main.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Make the project root importable
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

import streamlit as st
import plotly.graph_objects as go

from verification.claim_extractor import ClaimExtractor
from verification.verifier import Verifier
from verification.scorer import HallucinationScorer
from verification.llm_client import LLMClient, MODELS
from verification.storage import save_report, save_feedback, get_all_reports, get_feedback_stats

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LLM Hallucination Detector",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Singleton init ─────────────────────────────────────────────────────────────
@st.cache_resource(show_spinner="Loading NLP models…")
def _load_pipeline():
    extractor = ClaimExtractor()
    verifier  = Verifier()
    scorer    = HallucinationScorer()
    llm       = LLMClient()
    return extractor, verifier, scorer, llm


# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("⚙️ Settings")
    page = st.radio("Navigate", ["🔍 Detect", "📊 Dashboard", "ℹ️ About"])
    st.divider()
    model_choice = st.selectbox(
        "LLM Model",
        list(MODELS.keys()),
        format_func=lambda k: MODELS[k]["display"],
    )
    multi_model = st.checkbox("Compare multiple models", value=False)
    if multi_model:
        compare_models = st.multiselect(
            "Models to compare",
            list(MODELS.keys()),
            default=list(MODELS.keys())[:2],
            format_func=lambda k: MODELS[k]["display"],
        )
    st.divider()
    verified_t = st.slider("Verified threshold", 0.4, 0.9, 0.65, 0.05)
    uncertain_t = st.slider("Uncertain threshold", 0.1, 0.5, 0.35, 0.05)


# ── Helpers ───────────────────────────────────────────────────────────────────

BADGE_EMOJI = {"VERIFIED": "✅", "UNCERTAIN": "⚠️", "HALLUCINATION": "❌"}
BADGE_COLOR = {"VERIFIED": "green", "UNCERTAIN": "orange", "HALLUCINATION": "red"}


def _gauge(score: float) -> go.Figure:
    color = "green" if score < 0.3 else ("orange" if score < 0.6 else "red")
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=round(score * 100, 1),
            title={"text": "Hallucination Score %"},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": color},
                "steps": [
                    {"range": [0, 30],  "color": "#d4edda"},
                    {"range": [30, 60], "color": "#fff3cd"},
                    {"range": [60, 100],"color": "#f8d7da"},
                ],
            },
        )
    )
    fig.update_layout(height=250, margin=dict(t=30, b=10, l=10, r=10))
    return fig


def _run_detection(prompt: str, model: str, extractor, verifier, scorer, llm):
    with st.spinner(f"Querying {MODELS[model]['display']}…"):
        answer = llm.generate(prompt, model)
    with st.spinner("Extracting claims…"):
        claims = extractor.extract(answer)
    with st.spinner("Verifying against knowledge sources…"):
        results = verifier.verify_claims(claims)
    scorer_inst = HallucinationScorer(verified_t, uncertain_t)
    report = scorer_inst.score(prompt, answer, model, results)
    return report


def _render_report(report, show_feedback: bool = True):
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Claims", report.num_claims)
    col2.metric("Verified ✅", report.num_verified)
    col3.metric("Uncertain ⚠️", report.num_uncertain)
    col4.metric("Hallucinated ❌", report.num_hallucinated)

    st.plotly_chart(_gauge(report.overall_score), use_container_width=True)

    st.subheader("LLM Answer")
    st.info(report.llm_answer)

    st.subheader("Claim-by-Claim Verification")
    for i, claim in enumerate(report.scored_claims, 1):
        emoji = BADGE_EMOJI[claim.badge]
        color = BADGE_COLOR[claim.badge]
        with st.expander(f"{emoji} Claim {i}: {claim.text[:80]}…", expanded=False):
            st.markdown(
                f"**Badge:** :{color}[{claim.badge}]  &nbsp; "
                f"**Confidence:** `{claim.confidence:.2%}`  &nbsp; "
                f"**Type:** `{claim.claim_type}`"
            )
            st.write("**Explanation:**", claim.explanation)
            if claim.evidence_snippets:
                st.write("**Evidence:**")
                for snippet, url in zip(claim.evidence_snippets, claim.evidence_urls):
                    st.markdown(f"> {snippet[:300]}…  \n> 🔗 [{url}]({url})")
            if show_feedback:
                correct = st.selectbox(
                    "Flag this verdict as:",
                    ["— no flag —", "VERIFIED", "UNCERTAIN", "HALLUCINATION"],
                    key=f"flag_{i}",
                )
                note = st.text_input("Optional note:", key=f"note_{i}")
                if st.button("Submit feedback", key=f"fb_{i}") and correct != "— no flag —":
                    report_id = save_report(report)
                    save_feedback(report_id, claim.text, claim.badge, correct, note)
                    st.success("Feedback saved — thank you!")


# ── Page: Detect ──────────────────────────────────────────────────────────────
if "Detect" in page:
    st.title("🔍 LLM Hallucination Detector")
    st.write(
        "Enter a prompt, choose a model, and the system will extract factual claims "
        "from the LLM response, verify them against Wikipedia and Wikidata, and report a "
        "hallucination score."
    )

    prompt = st.text_area(
        "Your Prompt",
        placeholder="e.g. Who invented the telephone and when?",
        height=120,
    )

    col_run, col_clear = st.columns([1, 5])
    run_clicked = col_run.button("🚀 Analyse", type="primary")

    if run_clicked and prompt.strip():
        extractor, verifier, scorer, llm = _load_pipeline()

        if multi_model and len(compare_models) > 1:
            tabs = st.tabs([MODELS[m]["display"] for m in compare_models])
            for tab, m in zip(tabs, compare_models):
                with tab:
                    report = _run_detection(prompt, m, extractor, verifier, scorer, llm)
                    _render_report(report)
        else:
            report = _run_detection(prompt, model_choice, extractor, verifier, scorer, llm)
            save_report(report)
            _render_report(report)

    elif run_clicked:
        st.warning("Please enter a prompt first.")


# ── Page: Dashboard ───────────────────────────────────────────────────────────
elif "Dashboard" in page:
    st.title("📊 Analytics Dashboard")
    stats = get_feedback_stats()
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Reports", stats["total_reports"])
    c2.metric("User Feedback Entries", stats["total_feedback"])
    c3.metric("Avg Hallucination Score", f"{stats['avg_hallucination_score']:.1%}")

    reports = get_all_reports(50)
    if reports:
        import pandas as pd
        df = pd.DataFrame(reports)[["created_at", "model", "overall_score", "num_claims", "num_hallucinated"]]
        df.columns = ["Timestamp", "Model", "Score", "Claims", "Hallucinated"]
        df["Score"] = df["Score"].map("{:.1%}".format)
        st.dataframe(df, use_container_width=True)

        import plotly.express as px
        raw_df = pd.DataFrame(reports)
        fig = px.scatter(
            raw_df,
            x="created_at",
            y="overall_score",
            color="model",
            title="Hallucination Score Over Time",
            labels={"overall_score": "Score", "created_at": "Time"},
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No reports yet. Run some analyses in the Detect tab!")


# ── Page: About ───────────────────────────────────────────────────────────────
elif "About" in page:
    st.title("ℹ️ About")
    st.markdown("""
## LLM Hallucination Detection System

This system automatically assesses whether statements generated by large language models are factual or hallucinated.

### Pipeline
1. **Prompt** → LLM generates an answer
2. **Claim Extraction** — spaCy splits the answer into atomic factual claims
3. **Multi-Source Verification** — Wikipedia + Wikidata evidence retrieval
4. **Semantic Similarity Scoring** — Sentence Transformers (all-MiniLM-L6-v2)
5. **Report** — per-claim badges (✅ / ⚠️ / ❌) and an overall hallucination score

### Supported Models
| Model | Provider |
|---|---|
| GPT-3.5 Turbo | OpenAI |
| GPT-4o | OpenAI |
| Gemini 1.5 Flash | Google |
| Llama 3 (8B) | Groq |
| Claude 3 Haiku | Anthropic |

### Citation
If you use this system in research, please cite the accompanying report in `report/`.
    """)
