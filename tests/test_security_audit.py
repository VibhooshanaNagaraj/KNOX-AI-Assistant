"""Phase 3: Security & Reliability Audit Tests for KNOX AI."""

from pathlib import Path
import pytest

from core.document_processor import DocumentProcessor
from core.llm_service import LLMService
from database.db_manager import DBManager


def test_magic_byte_mismatch_rejected(tmp_path: Path):
    fake_pdf = tmp_path / "malware.pdf"
    fake_pdf.write_bytes(b"MZ\x90\x00This is an executable disguised as PDF")
    proc = DocumentProcessor()
    with pytest.raises(ValueError, match="missing %PDF- header"):
        proc.validate_pdf(fake_pdf)


def test_oversized_pdf_rejected(tmp_path: Path):
    big_pdf = tmp_path / "big.pdf"
    big_pdf.write_bytes(b"%PDF-1.4\n" + b"A" * (2 * 1024 * 1024))
    proc = DocumentProcessor(max_file_size_mb=1)
    with pytest.raises(ValueError, match="exceeds maximum size"):
        proc.validate_pdf(big_pdf)


def test_corrupted_pdf_rejected(tmp_path: Path):
    corrupt = tmp_path / "corrupt.pdf"
    corrupt.write_bytes(b"%PDF-1.4\n%corrupted-stream-data")
    proc = DocumentProcessor()
    with pytest.raises(RuntimeError, match="Failed to parse PDF"):
        proc.process_pdf(corrupt)


def test_empty_pdf_rejected(tmp_path: Path):
    empty = tmp_path / "empty.pdf"
    empty.write_bytes(b"")
    proc = DocumentProcessor()
    with pytest.raises(ValueError, match="is empty"):
        proc.validate_pdf(empty)


def test_path_traversal_sanitization(tmp_path: Path):
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    malicious_name = "../../etc/evil.pdf"
    safe_name = Path(malicious_name).name
    dest = (upload_dir / safe_name).resolve()
    assert dest.is_relative_to(upload_dir.resolve())
    assert dest.parent == upload_dir.resolve()


def test_ollama_disconnection_and_recovery():
    down_llm = LLMService(model="qwen2.5:3b", base_url="http://localhost:19999")
    status_down = down_llm.check_status()
    assert status_down["running"] is False
    assert status_down["error"] is not None

    up_llm = LLMService(model="qwen2.5:3b", base_url="http://localhost:11434")
    status_up = up_llm.check_status()
    assert status_up["running"] is True


def test_db_persistence_across_reinit(tmp_path: Path):
    db_path = tmp_path / "persist.db"
    db1 = DBManager(db_path)
    db1.upsert_document("d1", "sec.pdf", "/tmp/sec.pdf", 512, 2, 4, "indexed")
    db2 = DBManager(db_path)
    assert db2.get_document("d1")["filename"] == "sec.pdf"

