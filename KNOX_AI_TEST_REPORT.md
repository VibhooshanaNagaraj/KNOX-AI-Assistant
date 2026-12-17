# KNOX AI – Automated QA & Validation Report

**Date**: 2026-12-16  
**Environment**: Ubuntu WSL2 (`/home/vibhoo/knox_venv`, Python `3.14.4`) + Windows Ollama (`http://localhost:11434`)  
**Models**: `qwen2.5:3b` (LLM), `nomic-embed-text` (768-dim embeddings)

---

## 1. Environment & Ollama Verification
- **Virtual Environment**: `/home/vibhoo/knox_venv` (`pip check`: `No broken requirements found.`)
- **Ollama Connectivity**: `LLMService.check_status()` returned `running=True`, `has_llm=True`.
- **Embeddings**: `EmbeddingService.is_available()` returned `True`, `embed_query("health check")` returned `768` dimensions.

## 2. Document Ingestion & Duplicate Handling
- **Sample PDF**: `knox_overview.pdf` (1 page) processed via `DocumentProcessor.process_pdf()` and `TextChunker`.
- **ChromaDB Insertion**: `VectorStore.add_chunks()` inserted `1` chunk.
- **Duplicate Handling**: Re-inserting the same chunks via `upsert` kept `vs.count() == 1` (no duplicate chunks).

## 3. RAG Question-Answering & Citation Accuracy
All 5 benchmark questions passed with exact source attribution (`knox_overview.pdf`, `p. 1`):

| # | Question | Expected Evidence | Citations | Latency (s) | Status |
|---|---|---|---|---|---|
| 1 | What is the project name? | Intelligent Document Assistant | 1 | 16.363 | PASSED |
| 2 | Which LLM model does KNOX AI use? | Qwen | 1 | 7.220 | PASSED |
| 3 | Which embedding model is configured? | nomic-embed-text | 1 | 4.664 | PASSED |
| 4 | Which technologies are used? | Streamlit | 1 | 7.134 | PASSED |
| 5 | What is the purpose of KNOX AI? | question answering | 1 | 5.848 | PASSED |

## 4. Dashboard Validation
- Verified `DBManager.list_documents()` count (`1`), total pages (`1`), and `VectorStore.count()` (`1`) match actual stored records.

## 5. UI & Navigation Testing (Playwright Browser Automation)
- **Test File**: `tests/test_ui_playwright.py` (`1 passed in 76.08s`)
- **Browser**: Chromium (Playwright `1.66.0`, headless) against live `streamlit run app.py --server.port 8502`
- **Verified Workflows**:
  1. **Dashboard**: Initial load and updated metrics after PDF ingestion.
  2. **Document Library**: Uploaded `knox_ui_qa.pdf` via `<input type="file">`, clicked **Process & Index Uploaded PDFs**, verified indexing, and cleaned up via **Delete**.
  3. **AI Chat**: Submitted `"What is the project name?"`, verified `"Intelligent Document Assistant"` in the `qwen2.5:3b` response.
  4. **All 8 Sidebar Pages**: Verified navigation and headings for Dashboard, Document Library, AI Chat, Document Comparison, Conflict Detection, Knowledge Graph, Insights & Reports, and Settings.
- **Browser Console Errors**: `0`
- **Screenshots**: Saved in `tests/screenshots/` (`01_dashboard_initial.png`, `02_document_library_indexed.png`, `03_ai_chat_response.png`, `04_dashboard_updated.png`, `05_settings.png`).

## 6. Edge-Case Results
- **Unrelated / No-Answer Question**: Handled gracefully without crashing.
- **Empty Query**: Returned `"No relevant evidence was found..."` without calling LLM unnecessarily.
- **Very Long Query**: Handled cleanly.
- **Invalid File (`.txt`) / Empty PDF / Corrupted PDF**: Raised `ValueError` / `RuntimeError` as expected.
- **Ollama Unavailable**: `LLMService.check_status()` returned `running=False` with diagnostic error.

## 7. Performance Measurements
- **PDF Processing**: `0.009 s`
- **Embedding Generation + ChromaDB Insert**: `0.311 s`
- **RAG Question-Answering**: `4.664 s – 16.363 s` (CPU-bound `qwen2.5:3b` inference is the primary bottleneck; first query includes model warm-up).

## 8. Bugs Discovered & Fixes Implemented
- **Bug**: `RAG_SYSTEM_PROMPT` in `core/rag_pipeline.py` was overly conservative on paraphrased queries (e.g., `"Which embedding model is configured?"` vs `"Embedding model: nomic-embed-text"`), causing `qwen2.5:3b` to refuse answering.
- **Fix**: Refined `RAG_SYSTEM_PROMPT` in `core/rag_pipeline.py` to extract relevant facts even when question phrasing differs, while still prohibiting invented facts. Re-ran `tests/test_qa_e2e.py` and all assertions passed.

## 9. Final Summary
- **Total Tests Executed**: `8` (`5` in `tests/test_core.py` + `2` in `tests/test_qa_e2e.py` + `1` in `tests/test_ui_playwright.py`)
- **Passed**: `8`
- **Failed**: `0`
- **Fixed Issues**: `1` (`RAG_SYSTEM_PROMPT` conservatism)
- **Remaining Issues**: None
- **Overall Status**: **FULLY VERIFIED & READY FOR LOCAL USE**

