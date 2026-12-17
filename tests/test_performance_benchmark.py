"""Phase 4: Performance & Load Benchmark Suite for KNOX AI."""

import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import psutil
import pymupdf as fitz

from config.settings import settings
from core.document_processor import DocumentProcessor
from core.embedding_service import EmbeddingService
from core.llm_service import LLMService
from core.rag_pipeline import RAGPipeline
from core.retrieval_service import RetrievalService
from core.text_chunker import TextChunker
from core.vector_store import VectorStore


def _make_pdf(path: Path, pages: int) -> Path:
    doc = fitz.open()
    for i in range(1, pages + 1):
        p = doc.new_page()
        p.insert_text(
            (72, 72),
            f"KNOX AI Benchmark Page {i}. "
            "Local RAG architecture uses nomic-embed-text for 768-dim embeddings, "
            "ChromaDB for vector storage, BM25 for keyword search, and qwen2.5:3b for grounded answers. " * 4,
        )
    doc.save(str(path))
    doc.close()
    return path


def test_performance_benchmarks(tmp_path: Path):
    proc = DocumentProcessor()
    chunker = TextChunker(chunk_size=1000, chunk_overlap=200)
    emb = EmbeddingService(model=settings.embedding_model, base_url=settings.ollama_base_url)
    llm = LLMService(model=settings.llm_model, base_url=settings.ollama_base_url)

    rss_before_mb = round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 1)
    size_results = {}

    for label, pages in [("small_2p", 2), ("medium_15p", 15), ("large_50p", 50)]:
        pdf_path = _make_pdf(tmp_path / f"{label}.pdf", pages)
        vs = VectorStore(tmp_path / f"chroma_{label}", emb, f"bench_{label}")

        t0 = time.perf_counter()
        parsed = proc.process_pdf(pdf_path)
        chunks = chunker.chunk_document(parsed)
        t_ingest = round(time.perf_counter() - t0, 3)

        t1 = time.perf_counter()
        added = vs.add_chunks(chunks)
        t_embed_insert = round(time.perf_counter() - t1, 3)

        ret = RetrievalService(vs)
        t2 = time.perf_counter()
        hits = ret.hybrid_search("What model is used for embeddings?")
        t_retrieve = round(time.perf_counter() - t2, 3)

        size_results[label] = {
            "pages": pages,
            "chunks": added,
            "pdf_parse_chunk_s": t_ingest,
            "embed_and_chroma_s": t_embed_insert,
            "hybrid_retrieve_s": t_retrieve,
            "hits": len(hits),
        }

    # Full RAG E2E timing on medium_15p
    vs_med = VectorStore(tmp_path / "chroma_medium_15p", emb, "bench_medium_15p")
    rag = RAGPipeline(RetrievalService(vs_med), llm)
    t3 = time.perf_counter()
    res = rag.answer_question("Which model is used for 768-dim embeddings?")
    t_rag_total = round(time.perf_counter() - t3, 3)
    assert len(res["citations"]) >= 1

    # Concurrent retrieval test (2 workers)
    ret_med = RetrievalService(vs_med)
    t4 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(ret_med.hybrid_search, "ChromaDB vector storage")
        f2 = pool.submit(ret_med.hybrid_search, "qwen2.5:3b grounded answers")
        assert len(f1.result()) >= 1 and len(f2.result()) >= 1
    t_concurrent_ret = round(time.perf_counter() - t4, 3)

    rss_after_mb = round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 1)
    report = {
        "sizes": size_results,
        "rag_total_s": t_rag_total,
        "concurrent_2x_retrieve_s": t_concurrent_ret,
        "rss_before_mb": rss_before_mb,
        "rss_after_mb": rss_after_mb,
    }
    print("PERF_BENCHMARK_JSON=" + json.dumps(report))

