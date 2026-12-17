# KNOX AI v1.0.0 – Release Notes

**Release Date**: 2026-12-16

## Highlights
- **100% Local AI**: Powered by Ollama (`qwen2.5:3b` + `nomic-embed-text`) with zero paid API keys.
- **Hybrid RAG + Citations**: Semantic + BM25 + RRF retrieval with inline `[Filename, p. X]` citations.
- **Full Intelligence Suite**: Document Comparison, Conflict Detection, Interactive Knowledge Graph, Executive Insights, and PDF Report Export.
- **Verified Quality**: 17/17 automated tests passing across unit, security, E2E RAG, Playwright browser UI, advanced multi-PDF RAG, and performance benchmarks.

## Release Checklist
- [x] `.env.example` verified (no real secrets)
- [x] `.gitignore` excludes `.env`, `data/*.db`, `data/uploads/*`, `chroma_db/*`
- [x] `README.md` includes Windows + WSL2, Ollama, and troubleshooting instructions
- [x] All automated test suites passing

