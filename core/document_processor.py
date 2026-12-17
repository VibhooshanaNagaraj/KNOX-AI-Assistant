"""PDF document extraction and validation using PyMuPDF."""

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

import pymupdf as fitz  # PyMuPDF


@dataclass
class PageContent:
    """Represents extracted text and metadata for a single PDF page."""

    doc_id: str
    filename: str
    page_number: int
    text: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ProcessedDocument:
    """Represents a fully extracted PDF document."""

    doc_id: str
    filename: str
    file_path: str
    file_size: int
    page_count: int
    metadata: Dict[str, Any]
    pages: List[PageContent]


class DocumentProcessor:
    """Validates and extracts text and metadata from PDF files."""

    def __init__(self, max_file_size_mb: int = 50):
        self.max_file_size_bytes = max_file_size_mb * 1024 * 1024

    @staticmethod
    def compute_doc_id(file_path: Path) -> str:
        """Compute a deterministic SHA-256 prefix for a file."""
        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                hasher.update(chunk)
        return hasher.hexdigest()[:16]

    def validate_pdf(self, file_path: Path) -> None:
        """Validate that the file exists, is a PDF, and is within size limits."""
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        if file_path.suffix.lower() != ".pdf":
            raise ValueError(f"Unsupported file type '{file_path.suffix}'. Only PDF files are supported.")
        size = file_path.stat().st_size
        if size == 0:
            raise ValueError(f"File '{file_path.name}' is empty.")
        if size > self.max_file_size_bytes:
            raise ValueError(
                f"File '{file_path.name}' exceeds maximum size of {self.max_file_size_bytes // (1024 * 1024)} MB."
            )
        with open(file_path, "rb") as f:
            header = f.read(5)
        if header != b"%PDF-":
            raise ValueError(f"File '{file_path.name}' is not a valid PDF (missing %PDF- header).")

    def process_pdf(self, file_path: Path) -> ProcessedDocument:
        """Extract text page-by-page and document metadata from a PDF."""
        file_path = Path(file_path)
        self.validate_pdf(file_path)

        doc_id = self.compute_doc_id(file_path)
        file_size = file_path.stat().st_size
        pages: List[PageContent] = []

        try:
            with fitz.open(str(file_path)) as pdf:
                raw_meta = pdf.metadata or {}
                doc_meta = {
                    "title": raw_meta.get("title") or file_path.stem,
                    "author": raw_meta.get("author") or "Unknown",
                    "subject": raw_meta.get("subject") or "",
                    "creator": raw_meta.get("creator") or "",
                    "page_count": len(pdf),
                }

                for idx, page in enumerate(pdf, start=1):
                    text = page.get_text("text") or ""
                    cleaned = "\n".join(line.strip() for line in text.splitlines() if line.strip())
                    if cleaned:
                        pages.append(
                            PageContent(
                                doc_id=doc_id,
                                filename=file_path.name,
                                page_number=idx,
                                text=cleaned,
                                metadata={
                                    "doc_id": doc_id,
                                    "filename": file_path.name,
                                    "page_number": idx,
                                    "title": doc_meta["title"],
                                },
                            )
                        )
        except Exception as exc:
            raise RuntimeError(f"Failed to parse PDF '{file_path.name}': {exc}") from exc

        if not pages:
            raise ValueError(f"No extractable text found in '{file_path.name}' (it may be scanned/image-only).")

        return ProcessedDocument(
            doc_id=doc_id,
            filename=file_path.name,
            file_path=str(file_path),
            file_size=file_size,
            page_count=doc_meta["page_count"],
            metadata=doc_meta,
            pages=pages,
        )

