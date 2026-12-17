"""Document Comparison and Conflict Detection pages."""

import pandas as pd
import streamlit as st

from database.db_manager import DBManager
from services.comparison_service import ComparisonService
from services.conflict_detection import ConflictDetectionService


def render_comparison(db: DBManager, comparison_service: ComparisonService) -> None:
    """Render the Document Comparison page."""
    st.markdown('<div class="knox-header">Document Comparison</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="knox-subheader">Compare two or more documents side-by-side with structured similarities, differences, and evidence.</div>',
        unsafe_allow_html=True,
    )

    docs = [d for d in db.list_documents() if d["status"] == "indexed"]
    if len(docs) < 2:
        st.info("Index at least 2 PDF documents in the Document Library to run a comparison.")
        return

    doc_map = {d["id"]: d["filename"] for d in docs}
    selected = st.multiselect(
        "Select Documents to Compare (2 or more)",
        options=list(doc_map.keys()),
        default=list(doc_map.keys())[:2],
        format_func=lambda x: doc_map[x],
    )
    focus_topic = st.text_input("Optional Focus Topic", placeholder="e.g., pricing, architecture, compliance")

    if st.button("Run Document Comparison", disabled=len(selected) < 2):
        with st.spinner("Analyzing documents for similarities and differences..."):
            try:
                result = comparison_service.compare_documents(selected, focus_topic=focus_topic)
                st.session_state["last_comparison"] = result
            except Exception as exc:
                st.error(f"Comparison failed: {exc}")
                return

    if "last_comparison" in st.session_state:
        res = st.session_state["last_comparison"]
        st.markdown("### Executive Summary")
        st.markdown(f'<div class="knox-card">{res.get("executive_summary", "")}</div>', unsafe_allow_html=True)

        sims = res.get("similarities", [])
        if sims:
            st.markdown("### Similarities")
            st.dataframe(pd.DataFrame(sims), use_container_width=True, hide_index=True)

        diffs = res.get("differences", [])
        if diffs:
            st.markdown("### Differences")
            st.dataframe(pd.DataFrame(diffs), use_container_width=True, hide_index=True)


def render_conflict_detection(db: DBManager, conflict_service: ConflictDetectionService) -> None:
    """Render the Conflict Detection page."""
    st.markdown('<div class="knox-header">Conflict Detection</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="knox-subheader">Identify genuine contradictions across documents with exact source citations.</div>',
        unsafe_allow_html=True,
    )

    docs = [d for d in db.list_documents() if d["status"] == "indexed"]
    if len(docs) < 2:
        st.info("Index at least 2 PDF documents to run conflict detection.")
        return

    doc_map = {d["id"]: d["filename"] for d in docs}
    selected = st.multiselect(
        "Select Documents to Audit",
        options=list(doc_map.keys()),
        default=list(doc_map.keys())[:2],
        format_func=lambda x: doc_map[x],
    )

    if st.button("Detect Contradictions", disabled=len(selected) < 2):
        with st.spinner("Auditing documents for mutually exclusive claims..."):
            try:
                result = conflict_service.detect_conflicts(selected)
                st.session_state["last_conflicts"] = result
            except Exception as exc:
                st.error(f"Conflict detection failed: {exc}")
                return

    if "last_conflicts" in st.session_state:
        res = st.session_state["last_conflicts"]
        if res.get("summary"):
            st.info(res["summary"])
        conflicts = res.get("conflicts", [])
        if not conflicts:
            st.success("No genuine contradictions detected across the selected documents.")
            return

        for c in conflicts:
            st.markdown(
                f"""
                <div class="knox-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem;">
                        <strong>{c.get('topic', 'Conflict')}</strong>
                        <span class="knox-badge">{c.get('severity', 'Medium')}</span>
                    </div>
                    <p><strong>Statement A</strong> ({c.get('source_a', 'Unknown')}): {c.get('statement_a', '')}</p>
                    <p><strong>Statement B</strong> ({c.get('source_b', 'Unknown')}): {c.get('statement_b', '')}</p>
                    <p style="color:#94a3b8; font-size:0.9rem;"><em>Analysis: {c.get('explanation', '')}</em></p>
                </div>
                """,
                unsafe_allow_html=True,
            )

