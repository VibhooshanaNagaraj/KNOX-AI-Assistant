# KNOX AI – Phase 3: Security & Reliability Audit Report

**Date**: 2026-12-16  
**Test Suite**: `tests/test_security_audit.py` + `tests/test_core.py`  
**Result**: **12 passed, 0 failed** (`12.04s`)

---

## 1. Tests Executed
| Test | Category | Result |
|---|---|---|
| `test_magic_byte_mismatch_rejected` | MIME / Magic-Byte Validation | PASSED |
| `test_oversized_pdf_rejected` | Upload Size Enforcement (50 MB default) | PASSED |
| `test_corrupted_pdf_rejected` | Malformed / Corrupted PDF Handling | PASSED |
| `test_empty_pdf_rejected` | Empty File Rejection | PASSED |
| `test_path_traversal_sanitization` | Path Traversal Prevention | PASSED |
| `test_ollama_disconnection_and_recovery` | LLM Availability & Recovery | PASSED |
| `test_db_persistence_across_reinit` | SQLite Persistence & Consistency | PASSED |
| `tests/test_core.py` (5 tests) | Core Regression Suite | PASSED |

## 2. Vulnerabilities Discovered & Fixed
1. **Path Traversal in File Upload (`Medium`)** — `ui/documents.py`:
   - *Issue*: `dest = settings.upload_dir / uf.name` trusted the raw uploaded filename.
   - *Fix*: Sanitized with `Path(uf.name).name` and enforced `dest.resolve().is_relative_to(settings.upload_dir.resolve())`.
2. **Missing PDF Magic-Byte Validation (`Low`)** — `core/document_processor.py`:
   - *Issue*: `validate_pdf()` only checked the `.pdf` extension, allowing disguised non-PDF binaries to reach PyMuPDF.
   - *Fix*: Added `%PDF-` header check before parsing.

## 3. Secrets, Privacy & External Network Audit
- **Secrets**: No hardcoded API keys or credentials; `.env` is gitignored and `.env.example` contains only local Ollama configuration.
- **External Network**: All inference (`qwen2.5:3b`) and embeddings (`nomic-embed-text`) run locally via Ollama (`http://localhost:11434`). ChromaDB telemetry is disabled (`anonymized_telemetry=False`).

## 4. Remaining Risks
- Single-user local deployment assumes trusted local filesystem access (no multi-tenant user authentication).

## 5. Final Security Assessment
**PASS — HARDENED FOR LOCAL PRODUCTION USE**

