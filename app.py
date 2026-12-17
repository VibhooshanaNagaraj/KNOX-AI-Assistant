"""KNOX AI - Knowledge Intelligence System (Streamlit Entry Point)."""

import streamlit as st

from config.settings import settings
from core.document_processor import DocumentProcessor
from core.embedding_service import EmbeddingService
from core.llm_service import LLMService
from core.rag_pipeline import RAGPipeline
from core.retrieval_service import RetrievalService
from core.text_chunker import TextChunker
from core.vector_store import VectorStore
from database.db_manager import DBManager
from services.analysis_service import AnalysisService
from services.comparison_service import ComparisonService
from services.conflict_detection import ConflictDetectionService
from services.knowledge_graph import KnowledgeGraphService
from services.report_service import ReportService
from ui.analytics import render_insights_and_reports, render_knowledge_graph, render_settings
from ui.chat import render_chat
from ui.comparison import render_comparison, render_conflict_detection
from ui.dashboard import render_dashboard
from ui.documents import render_documents
from ui.styles import apply_custom_css

st.set_page_config(
    page_title="KNOX AI | Knowledge Intelligence System",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_custom_css()


@st.cache_resource
def init_services():
    """Initialize persistent backend services once per server process."""
    db = DBManager(settings.sqlite_db_path)
    processor = DocumentProcessor(max_file_size_mb=settings.max_file_size_mb)
    chunker = TextChunker(chunk_size=settings.chunk_size, chunk_overlap=settings.chunk_overlap)
    embedding_service = EmbeddingService(model=settings.embedding_model, base_url=settings.ollama_base_url)
    llm_service = LLMService(
        model=settings.llm_model,
        base_url=settings.ollama_base_url,
        temperature=settings.llm_temperature,
        num_predict=settings.llm_max_tokens,
    )
    vector_store = VectorStore(
        persist_dir=settings.chroma_db_dir,
        embedding_service=embedding_service,
        collection_name=settings.collection_name,
    )
    retrieval_service = RetrievalService(vector_store=vector_store)
    rag_pipeline = RAGPipeline(retrieval_service=retrieval_service, llm_service=llm_service)
    comparison_service = ComparisonService(vector_store=vector_store, llm_service=llm_service)
    conflict_service = ConflictDetectionService(vector_store=vector_store, llm_service=llm_service)
    kg_service = KnowledgeGraphService(vector_store=vector_store, llm_service=llm_service)
    analysis_service = AnalysisService(vector_store=vector_store, llm_service=llm_service)
    report_service = ReportService()
    return {
        "db": db,
        "processor": processor,
        "chunker": chunker,
        "llm": llm_service,
        "vector_store": vector_store,
        "rag": rag_pipeline,
        "comparison": comparison_service,
        "conflict": conflict_service,
        "kg": kg_service,
        "analysis": analysis_service,
        "report": report_service,
    }


svc = init_services()

with st.sidebar:
    st.markdown("## ⚡ KNOX AI")
    st.caption("Knowledge Intelligence System")
    st.divider()
    page = st.radio(
        "Navigation",
        options=[
            "Dashboard",
            "Document Library",
            "AI Chat",
            "Document Comparison",
            "Conflict Detection",
            "Knowledge Graph",
            "Insights & Reports",
            "Settings",
        ],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption(f"Model: `{settings.llm_model}`")
    st.caption(f"Embeddings: `{settings.embedding_model}`")

if page == "Dashboard":
    render_dashboard(svc["db"], svc["vector_store"], svc["llm"])
elif page == "Document Library":
    render_documents(svc["db"], svc["processor"], svc["chunker"], svc["vector_store"])
elif page == "AI Chat":
    render_chat(svc["db"], svc["rag"])
elif page == "Document Comparison":
    render_comparison(svc["db"], svc["comparison"])
elif page == "Conflict Detection":
    render_conflict_detection(svc["db"], svc["conflict"])
elif page == "Knowledge Graph":
    render_knowledge_graph(svc["db"], svc["kg"])
elif page == "Insights & Reports":
    render_insights_and_reports(svc["db"], svc["analysis"], svc["report"])
elif page == "Settings":
    render_settings(svc["db"], svc["llm"])

