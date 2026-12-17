# Changelog

All notable changes to **KNOX AI – Knowledge Intelligence System** are documented in this file.

## [1.0.0] - 2026-12-16
### Added
- Complete 8-page dark-themed Streamlit SaaS UI (`Dashboard`, `Document Library`, `AI Chat`, `Document Comparison`, `Conflict Detection`, `Knowledge Graph`, `Insights & Reports`, `Settings`).
- Hybrid RAG pipeline combining ChromaDB semantic search, BM25 keyword search, and Reciprocal Rank Fusion (RRF) with `qwen2.5:3b` and `nomic-embed-text` via Ollama.
- Multi-document comparison, contradiction/conflict detection, interactive PyVis knowledge graph, and downloadable `fpdf2` PDF intelligence reports.
- Persistent SQLite storage (`DBManager`) for document metadata and multi-session chat history.
- Automated test suites: `tests/test_core.py`, `tests/test_security_audit.py`, `tests/test_qa_e2e.py`, `tests/test_ui_playwright.py`, `tests/test_advanced_rag.py`, and `tests/test_performance_benchmark.py`.

### Security
- Sanitized uploaded filenames with `Path(uf.name).name` and enforced `upload_dir` containment in `ui/documents.py` to prevent path traversal.
- Added `%PDF-` magic-byte header validation in `core/document_processor.py`.

