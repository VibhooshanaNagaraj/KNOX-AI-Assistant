# KNOX AI – Phase 4: Performance & Load Benchmark Report

**Date**: 2026-12-16  
**Test Suite**: `tests/test_performance_benchmark.py` (`1 passed in 47.48s`)  
**Hardware**: CPU-only local inference (no NVIDIA GPU detected)

---

## 1. PDF Ingestion, Embedding & Retrieval Benchmarks

| Workload | Pages | Chunks | PDF Parse + Chunk (s) | Embed + ChromaDB Insert (s) | Hybrid Retrieve (s) |
|---|---|---|---|---|---|
| Small | 2 | 2 | 0.008 | 8.629 *(cold model load)* | 0.228 |
| Medium | 15 | 15 | 0.008 | 1.166 | 0.068 |
| Large | 50 | 50 | 0.016 | 3.888 | 0.067 |

## 2. End-to-End RAG & Concurrency
- **Total RAG Response Time (`qwen2.5:3b` on CPU)**: `26.208 s`
- **Concurrent 2-Worker Hybrid Retrieval**: `0.124 s`
- **Process Memory (RSS)**: `167.2 MB` (baseline) → `210.2 MB` (after 50-page benchmark, `+43.0 MB`)

## 3. Bottlenecks & Architecture Observations
1. **Primary Bottleneck**: CPU-bound `qwen2.5:3b` token generation (`~26s` for full RAG response) and cold-start model loading into RAM (`~8.6s` on first `nomic-embed-text` call).
2. **Streamlit Reruns**: `app.py` already uses `@st.cache_resource` on `init_services()`, preventing repeated ChromaDB/Ollama client initialization across UI reruns.
3. **Retrieval**: Hybrid semantic + BM25 + RRF retrieval is fast (`0.067s–0.228s`), so no accuracy-sacrificing chunking changes were needed.

