# KNOX AI – Knowledge Intelligence System

**KNOX AI** is a local-first, production-oriented Document Intelligence & RAG platform built with **Streamlit**, **LangChain**, **Ollama** (`qwen2.5:3b` + `nomic-embed-text`), **ChromaDB**, **PyMuPDF**, and **SQLite**.

## Key Features
- **Document Intelligence**: Multi-PDF upload, `%PDF-` magic-byte & size validation, path-traversal sanitization, page-level metadata extraction, re-indexing, and deletion.
- **Hybrid RAG**: Combines ChromaDB semantic search + BM25 keyword search + Reciprocal Rank Fusion (RRF) reranking with strict inline `[Filename, p. X]` citations.
- **Document Comparison**: Structured side-by-side similarities and differences with supporting evidence.
- **Conflict Detection**: Audits multiple documents for genuine, mutually exclusive contradictions.
- **Knowledge Graph**: Extracts entities and relationships into an interactive PyVis network linked to source pages.
- **Intelligent Analysis & PDF Reports**: Executive summaries, key insights, gap analysis, and downloadable PDF reports.
- **Persistent Chat History**: SQLite-backed multi-session conversations.

## Prerequisites
1. **Python 3.11+** (tested on Python 3.14.4 in Ubuntu WSL2)
2. **Ollama** installed on Windows or Linux ([ollama.com/download](https://ollama.com/download))
3. Pull the required local models:
   ```bash
   ollama pull qwen2.5:3b
   ollama pull nomic-embed-text
   ```

## Installation & Run (Windows + WSL2 Recommended)
If Windows Application Control blocks `grpcio`/`cygrpc` in a native Windows `.venv`, run KNOX AI inside **Ubuntu WSL2** with mirrored networking:

1. In `%USERPROFILE%\.wslconfig`, enable mirrored networking:
   ```ini
   [wsl2]
   networkingMode=mirrored
   ```
   Then run `wsl --shutdown` and reopen Ubuntu.
2. Create the virtual environment on Ubuntu's native filesystem and install dependencies:
   ```bash
   cd /mnt/c/Users/vibho/KnoxAI/KNOX-AI
   python3 -m venv ~/knox_venv
   ~/knox_venv/bin/pip install --upgrade pip
   ~/knox_venv/bin/pip install -r requirements.txt
   cp .env.example .env
   ```
3. Launch KNOX AI:
   ```bash
   ~/knox_venv/bin/streamlit run app.py --server.port 8501
   ```
   Open `http://localhost:8501` in your browser.

## Storage & Backup
- **Uploaded PDFs**: `data/uploads/`
- **Metadata & Chat History**: `data/knox_ai.db` (SQLite)
- **Vector Embeddings**: `chroma_db/` (ChromaDB)
Back up `data/` and `chroma_db/` regularly to preserve your indexed knowledge base.

## Running Tests
```bash
~/knox_venv/bin/python -m pytest tests/test_core.py tests/test_security_audit.py -vv
```

## Troubleshooting
- **Ollama not reachable from WSL2**: Ensure `networkingMode=mirrored` is set in `%USERPROFILE%\.wslconfig` and Ollama is running on Windows (`curl http://localhost:11434/api/tags`).
- **Slow first response**: `qwen2.5:3b` and `nomic-embed-text` load into RAM on first inference (~8–16s on CPU); subsequent queries are faster.
