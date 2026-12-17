# KNOX AI – 5–7 Minute Live Demonstration Script

## 1. Introduction (0:00 – 0:45)
- **Hook**: "Organizations store critical knowledge across hundreds of PDFs—policies, security specs, and financial reports—yet searching them manually is slow and error-prone."
- **Product**: "**KNOX AI – Knowledge Intelligence System** is a 100% local, privacy-first Document Intelligence & RAG platform powered by **Ollama** (`qwen2.5:3b` + `nomic-embed-text`), **ChromaDB**, **PyMuPDF**, **SQLite**, and **Streamlit**."

## 2. Problem & Solution Overview (0:45 – 1:30)
- **Problem**: Cloud AI tools risk data leakage; basic PDF chatbots hallucinate, lack page-level citations, and cannot compare documents or detect contradictions.
- **Solution**: KNOX AI runs entirely on local hardware with hybrid retrieval (Semantic + BM25 + RRF), strict `[Filename, p. X]` citations, multi-document comparison, conflict detection, interactive knowledge graphs, and downloadable PDF reports.

## 3. System Architecture (1:30 – 2:15)
- **Frontend**: 8-page dark-charcoal/electric-violet Streamlit SaaS UI (`app.py`, `ui/`).
- **Core RAG**: `DocumentProcessor` (PyMuPDF + `%PDF-` validation) → `TextChunker` → `EmbeddingService` (`nomic-embed-text`, 768-dim) → `VectorStore` (ChromaDB) → `RetrievalService` (Hybrid RRF) → `RAGPipeline` (`qwen2.5:3b`).
- **Services & Persistence**: `ComparisonService`, `ConflictDetectionService`, `KnowledgeGraphService` (NetworkX + PyVis), `ReportService` (`fpdf2`), `DBManager` (SQLite).

## 4. Live Application Demonstration (2:15 – 6:00)
1. **Dashboard**: Show live metrics (Indexed Documents, Total Pages, Vector Chunks, Chat Sessions) and Ollama status (`qwen2.5:3b` online).
2. **Document Library**: Upload 2–3 sample PDFs (e.g., `hr_policy_2026.pdf`, `security_architecture.pdf`, `q3_financial_summary.pdf`) and click **Process & Index Uploaded PDFs**.
3. **AI Chat**:
   - *Direct factual*: `"What is the incident response SLA?"` → Expected: `15 minutes` with `[security_architecture.pdf, p. 2]` citation.
   - *Cross-document*: `"What is the Q3 R&D spend and the security incident response SLA?"` → Expected: `$3.8M` and `15 minutes` with citations from both PDFs.
   - *Anti-hallucination*: `"What is the CEO's favorite coffee flavor?"` → Expected: `"The provided documents do not contain sufficient evidence to answer this question."`
4. **Document Comparison & Conflict Detection**: Select 2 documents and show structured similarities/differences tables and contradiction auditing.
5. **Knowledge Graph**: Click **Build Knowledge Graph** to display the interactive PyVis entity-relationship network.
6. **Insights & Reports**: Generate an executive summary and click **Download PDF Report**.

## 5. Conclusion (6:00 – 6:30)
- Summarize: 100% local, zero API keys, 17/17 automated tests passing, ready for private enterprise or academic deployment.

