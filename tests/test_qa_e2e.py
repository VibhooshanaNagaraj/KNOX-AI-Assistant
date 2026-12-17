"""Automated End-to-End QA & Performance Suite for KNOX AI (Phases 1-7)."""

import json
import sys
import time
from pathlib import Path

import pymupdf as fitz
import pytest

from config.settings import settings
from core.document_processor import DocumentProcessor
from core.embedding_service import EmbeddingService
from core.llm_service import LLMService
from core.rag_pipeline import RAGPipeline
from core.retrieval_service import RetrievalService
from core.text_chunker import TextChunker
from core.vector_store import VectorStore
from database.db_manager import DBManager


def _make_qa_pdf(path: Path) -> Path:
    doc = fitz.open()
    page = doc.new_page()
    text = (
        "Company name: KNOX AI\n"
        "Project: Intelligent Document Assistant\n"
        "Technology: Python, Streamlit, Ollama, ChromaDB\n"
        "LLM: Qwen 2.5 3B\n"
        "Embedding model: nomic-embed-text\n"
        "Purpose: Local document question answering."
    )
    page.insert_text((72, 72), text)
    doc.save(str(path))
    doc.close()
    return path


def test_phase1_environment_and_ollama():
    llm = LLMService(model=settings.llm_model, base_url=settings.ollama_base_url)
    emb = EmbeddingService(model=settings.embedding_model, base_url=settings.ollama_base_url)
    status = llm.check_status()
    assert status["running"] is True
    assert status["has_llm"] is True
    assert emb.is_available() is True
    vec = emb.embed_query("health check")
    assert len(vec) == 768


def test_phase2_3_4_6_7_full_rag_and_edge_cases(tmp_path: Path):
    metrics = {}
    db = DBManager(tmp_path / "qa.db")
    proc = DocumentProcessor(max_file_size_mb=settings.max_file_size_mb)
    chunker = TextChunker(chunk_size=500, chunk_overlap=100)
    emb = EmbeddingService(model=settings.embedding_model, base_url=settings.ollama_base_url)
    vs = VectorStore(tmp_path / "chroma", emb, "knox_qa_suite")
    ret = RetrievalService(vs)
    llm = LLMService(model=settings.llm_model, base_url=settings.ollama_base_url)
    rag = RAGPipeline(ret, llm)

    # Phase 2: Ingestion
    pdf_path = _make_qa_pdf(tmp_path / "knox_overview.pdf")
    t0 = time.perf_counter()
    parsed = proc.process_pdf(pdf_path)
    metrics["pdf_processing_s"] = round(time.perf_counter() - t0, 3)
    assert parsed.page_count == 1

    chunks = chunker.chunk_document(parsed)
    assert len(chunks) >= 1

    t1 = time.perf_counter()
    added = vs.add_chunks(chunks)
    metrics["embedding_and_insert_s"] = round(time.perf_counter() - t1, 3)
    assert added == len(chunks)

    db.upsert_document(
        doc_id=parsed.doc_id,
        filename=parsed.filename,
        file_path=parsed.file_path,
        file_size=parsed.file_size,
        page_count=parsed.page_count,
        chunk_count=added,
        status="indexed",
        metadata=parsed.metadata,
    )

    # Duplicate handling (upsert should not duplicate chunks)
    vs.add_chunks(chunks)
    assert vs.count() == added

    # Phase 4: Dashboard metrics consistency
    docs = db.list_documents()
    assert len(docs) == 1
    assert sum(d["page_count"] for d in docs) == 1
    assert vs.count() == added

    # Phase 3 & 7: 5 RAG Questions + latency
    qa_pairs = [
        ("What is the project name?", "Intelligent Document Assistant"),
        ("Which LLM model does KNOX AI use?", "Qwen"),
        ("Which embedding model is configured?", "nomic-embed-text"),
        ("Which technologies are used?", "Streamlit"),
        ("What is the purpose of KNOX AI?", "question answering"),
    ]
    qa_results = []
    for q, expected_kw in qa_pairs:
        tq = time.perf_counter()
        res = rag.answer_question(q)
        elapsed = round(time.perf_counter() - tq, 3)
        assert expected_kw.lower() in res["answer"].lower(), f"Missing '{expected_kw}' in: {res['answer']}"
        assert len(res["citations"]) >= 1
        assert res["citations"][0]["filename"] == "knox_overview.pdf"
        assert res["citations"][0]["page_number"] == 1
        qa_results.append({"question": q, "elapsed_s": elapsed, "citations": len(res["citations"])})

    metrics["qa_results"] = qa_results

    # Unrelated / no-answer question
    unrel = rag.answer_question("What is the capital of Mars in 2099?")
    assert isinstance(unrel["answer"], str) and len(unrel["answer"]) > 0

    # Empty query
    empty_res = rag.answer_question("")
    assert "No relevant evidence" in empty_res["answer"] or len(empty_res["answer"]) > 0

    # Very long query
    long_q = "Explain " + ("KNOX AI " * 100)
    long_res = rag.answer_question(long_q)
    assert len(long_res["answer"]) > 0

    # Phase 6: Edge cases
    bad_txt = tmp_path / "bad.txt"
    bad_txt.write_text("not a pdf")
    with pytest.raises(ValueError):
        proc.process_pdf(bad_txt)

    empty_pdf = tmp_path / "empty.pdf"
    empty_pdf.write_bytes(b"")
    with pytest.raises(ValueError):
        proc.process_pdf(empty_pdf)

    corrupt_pdf = tmp_path / "corrupt.pdf"
    corrupt_pdf.write_bytes(b"%PDF-1.4\n%corrupted-bytes")
    with pytest.raises(RuntimeError):
        proc.process_pdf(corrupt_pdf)

    # Ollama unavailable check
    bad_llm = LLMService(model="qwen2.5:3b", base_url="http://localhost:19999")
    bad_status = bad_llm.check_status()
    assert bad_status["running"] is False

    print("QA_METRICS_JSON=" + json.dumps(metrics))

