"""Unit tests for KNOX AI core modules."""

from pathlib import Path
from unittest.mock import MagicMock

import pymupdf as fitz
import pytest

from core.document_processor import DocumentProcessor
from core.retrieval_service import RetrievalService
from core.text_chunker import TextChunker
from database.db_manager import DBManager
from services.report_service import ReportService


def _create_sample_pdf(path: Path, text: str = "KNOX AI test document content on page one.") -> Path:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    doc.save(str(path))
    doc.close()
    return path


def test_db_manager_documents_and_chat(tmp_path: Path):
    db = DBManager(tmp_path / "test.db")
    db.upsert_document("doc1", "sample.pdf", "/tmp/sample.pdf", 1024, 2, 5, "indexed")
    doc = db.get_document("doc1")
    assert doc is not None
    assert doc["filename"] == "sample.pdf"
    assert doc["status"] == "indexed"

    db.create_session("sess1", "Test Session")
    db.add_message("sess1", "user", "Hello KNOX")
    db.add_message("sess1", "assistant", "Hi there", [{"filename": "sample.pdf", "page_number": 1}])
    msgs = db.get_messages("sess1")
    assert len(msgs) == 2
    assert msgs[1]["citations"][0]["page_number"] == 1

    db.delete_document("doc1")
    assert db.get_document("doc1") is None


def test_document_processor_and_chunker(tmp_path: Path):
    pdf_path = _create_sample_pdf(tmp_path / "policy.pdf", "Remote work is allowed up to 3 days per week.")
    processor = DocumentProcessor()
    processed = processor.process_pdf(pdf_path)

    assert processed.filename == "policy.pdf"
    assert processed.page_count == 1
    assert "Remote work" in processed.pages[0].text

    chunker = TextChunker(chunk_size=100, chunk_overlap=20)
    chunks = chunker.chunk_document(processed)
    assert len(chunks) >= 1
    assert chunks[0].page_number == 1
    assert chunks[0].filename == "policy.pdf"


def test_document_processor_validation(tmp_path: Path):
    processor = DocumentProcessor()
    txt_file = tmp_path / "notes.txt"
    txt_file.write_text("not a pdf")
    with pytest.raises(ValueError, match="Unsupported file type"):
        processor.validate_pdf(txt_file)


def test_hybrid_retrieval_rrf():
    mock_vs = MagicMock()
    mock_vs.similarity_search.return_value = [
        {
            "text": "Remote work policy allows 3 days.",
            "metadata": {"chunk_id": "c1", "filename": "a.pdf", "page_number": 1},
            "score": 0.9,
        }
    ]
    mock_vs.get_all_chunks.return_value = [
        {
            "text": "Remote work policy allows 3 days.",
            "metadata": {"chunk_id": "c1", "filename": "a.pdf", "page_number": 1},
        },
        {
            "text": "Office snacks are provided daily.",
            "metadata": {"chunk_id": "c2", "filename": "b.pdf", "page_number": 2},
        },
    ]

    retriever = RetrievalService(mock_vs)
    results = retriever.hybrid_search("remote work policy", top_k_final=2)
    assert len(results) >= 1
    assert results[0]["metadata"]["chunk_id"] == "c1"
    assert "semantic" in results[0]["retrieval_mode"]


def test_report_service_pdf_generation(tmp_path: Path):
    service = ReportService()
    out = tmp_path / "report.pdf"
    service.generate_pdf_report(
        output_path=out,
        title="Test Intelligence Report",
        documents=[{"filename": "a.pdf", "page_count": 3, "chunk_count": 10}],
        summary_text="All systems operational.",
    )
    assert out.exists()
    assert out.stat().st_size > 500

