"""Knowledge Graph, Insights & Reports, and Settings pages."""

from pathlib import Path
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from config.settings import settings
from core.llm_service import LLMService
from database.db_manager import DBManager
from services.analysis_service import AnalysisService
from services.knowledge_graph import KnowledgeGraphService
from services.report_service import ReportService


def render_knowledge_graph(db: DBManager, kg_service: KnowledgeGraphService) -> None:
    """Render the interactive Knowledge Graph page."""
    st.markdown('<div class="knox-header">Knowledge Graph</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="knox-subheader">Visualize extracted entities, relationships, and their supporting document evidence.</div>',
        unsafe_allow_html=True,
    )

    docs = [d for d in db.list_documents() if d["status"] == "indexed"]
    if not docs:
        st.info("Index at least 1 PDF document to build a Knowledge Graph.")
        return

    doc_map = {d["id"]: d["filename"] for d in docs}
    selected = st.multiselect(
        "Filter Documents (optional)",
        options=list(doc_map.keys()),
        format_func=lambda x: doc_map[x],
    )

    if st.button("Build Knowledge Graph"):
        with st.spinner("Extracting entities and relationships..."):
            try:
                graph, triples = kg_service.extract_graph(doc_ids=selected or None)
                html_path = settings.upload_dir.parent / "kg_graph.html"
                html_content = kg_service.render_pyvis_html(graph, html_path)
                st.session_state["kg_html"] = html_content
                st.session_state["kg_triples"] = triples
            except Exception as exc:
                st.error(f"Knowledge Graph extraction failed: {exc}")
                return

    if "kg_html" in st.session_state:
        components.html(st.session_state["kg_html"], height=540, scrolling=True)
        triples = st.session_state.get("kg_triples", [])
        if triples:
            st.markdown("### Extracted Relationships & Evidence")
            st.dataframe(pd.DataFrame(triples), use_container_width=True, hide_index=True)


def render_insights_and_reports(
    db: DBManager,
    analysis_service: AnalysisService,
    report_service: ReportService,
) -> None:
    """Render the Insights & PDF Reports page."""
    st.markdown('<div class="knox-header">Insights & Reports</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="knox-subheader">Generate executive summaries, gap analyses, and downloadable PDF intelligence reports.</div>',
        unsafe_allow_html=True,
    )

    docs = [d for d in db.list_documents() if d["status"] == "indexed"]
    if not docs:
        st.info("Index at least 1 PDF document to generate insights and reports.")
        return

    doc_map = {d["id"]: d["filename"] for d in docs}
    selected = st.multiselect(
        "Select Documents",
        options=list(doc_map.keys()),
        default=list(doc_map.keys()),
        format_func=lambda x: doc_map[x],
    )
    topic = st.text_input("Topic Focus (optional)", placeholder="Leave blank for full-corpus analysis")

    if st.button("Generate Intelligent Analysis"):
        with st.spinner("Synthesizing executive summary, insights, and gaps..."):
            try:
                res = analysis_service.generate_insights(doc_ids=selected or None, topic=topic)
                st.session_state["last_insights"] = res.get("full_report", "")
            except Exception as exc:
                st.error(f"Analysis failed: {exc}")

    if st.session_state.get("last_insights"):
        st.markdown("### Intelligence Synthesis")
        st.markdown(st.session_state["last_insights"])

    st.markdown("### Export PDF Report")
    report_title = st.text_input("Report Title", value="KNOX AI - Knowledge Intelligence Report")
    if st.button("Generate Downloadable PDF Report"):
        selected_docs = [d for d in docs if not selected or d["id"] in selected]
        pdf_path = settings.upload_dir.parent / "knox_intelligence_report.pdf"
        report_service.generate_pdf_report(
            output_path=pdf_path,
            title=report_title,
            documents=selected_docs,
            summary_text=st.session_state.get("last_insights", ""),
            comparison_data=st.session_state.get("last_comparison"),
            conflicts_data=st.session_state.get("last_conflicts"),
        )
        with open(pdf_path, "rb") as f:
            st.download_button(
                label="Download PDF Report",
                data=f.read(),
                file_name="knox_intelligence_report.pdf",
                mime="application/pdf",
            )


def render_settings(db: DBManager, llm_service: LLMService) -> None:
    """Render the Settings & System Diagnostics page."""
    st.markdown('<div class="knox-header">Settings & Diagnostics</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="knox-subheader">Configure local Ollama models, RAG parameters, and manage stored data.</div>',
        unsafe_allow_html=True,
    )

    status = llm_service.check_status()
    st.markdown("### Ollama Connection")
    st.json(status)

    st.markdown("### Active Configuration")
    st.code(
        f"OLLAMA_BASE_URL = {settings.ollama_base_url}\n"
        f"LLM_MODEL       = {settings.llm_model}\n"
        f"EMBEDDING_MODEL = {settings.embedding_model}\n"
        f"CHUNK_SIZE      = {settings.chunk_size}\n"
        f"CHUNK_OVERLAP   = {settings.chunk_overlap}",
        language="ini",
    )

    st.markdown("### Data Management")
    if st.button("Clear All Chat History"):
        db.clear_all_sessions()
        st.session_state.pop("active_session_id", None)
        st.success("All chat sessions and messages have been cleared.")

