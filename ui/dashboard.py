"""Dashboard page for KNOX AI."""

import plotly.express as px
import pandas as pd
import streamlit as st

from core.llm_service import LLMService
from core.vector_store import VectorStore
from database.db_manager import DBManager


def render_dashboard(db: DBManager, vector_store: VectorStore, llm_service: LLMService) -> None:
    """Render the main intelligence overview dashboard."""
    st.markdown('<div class="knox-header">Knowledge Intelligence Dashboard</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="knox-subheader">Real-time overview of your indexed corpus, local AI engine, and intelligence sessions.</div>',
        unsafe_allow_html=True,
    )

    docs = db.list_documents()
    sessions = db.list_sessions()
    total_chunks = vector_store.count()
    total_pages = sum(d.get("page_count", 0) for d in docs)
    ollama_status = llm_service.check_status()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(
            f'<div class="knox-card"><div class="knox-metric-label">Indexed Documents</div>'
            f'<div class="knox-metric-value">{len(docs)}</div></div>',
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            f'<div class="knox-card"><div class="knox-metric-label">Total Pages</div>'
            f'<div class="knox-metric-value">{total_pages}</div></div>',
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            f'<div class="knox-card"><div class="knox-metric-label">Vector Chunks</div>'
            f'<div class="knox-metric-value">{total_chunks}</div></div>',
            unsafe_allow_html=True,
        )
    with col4:
        st.markdown(
            f'<div class="knox-card"><div class="knox-metric-label">Chat Sessions</div>'
            f'<div class="knox-metric-value">{len(sessions)}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("### Local AI Engine Status")
    if ollama_status["running"] and ollama_status["has_llm"]:
        st.success(f"Ollama is online and `{llm_service.model}` is ready for local inference.")
    elif ollama_status["running"]:
        st.warning(ollama_status["error"])
    else:
        st.error(
            f"Ollama is not reachable ({ollama_status['error']}). "
            "Install Ollama and run `ollama pull qwen2.5:3b` and `ollama pull nomic-embed-text`."
        )

    if docs:
        st.markdown("### Corpus Distribution")
        df = pd.DataFrame(
            [
                {
                    "Document": d["filename"],
                    "Pages": d["page_count"],
                    "Chunks": d["chunk_count"],
                    "Status": d["status"],
                }
                for d in docs
            ]
        )
        fig = px.bar(
            df,
            x="Document",
            y="Chunks",
            color="Pages",
            color_continuous_scale=["#3b82f6", "#8b5cf6"],
            template="plotly_dark",
        )
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=10, r=10, t=20, b=10),
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Upload PDF documents in the **Document Library** to populate your knowledge base.")

