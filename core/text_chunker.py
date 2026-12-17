"""Intelligent text chunking preserving document and page metadata."""

from dataclasses import dataclass
from typing import Any, Dict, List

from langchain_text_splitters import RecursiveCharacterTextSplitter

from core.document_processor import ProcessedDocument


@dataclass
class TextChunk:
    """A single indexed text chunk with full provenance."""

    chunk_id: str
    doc_id: str
    filename: str
    page_number: int
    chunk_index: int
    text: str
    metadata: Dict[str, Any]


class TextChunker:
    """Splits extracted PDF pages into overlapping semantic chunks."""

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " ", ""],
            length_function=len,
        )

    def chunk_document(self, doc: ProcessedDocument) -> List[TextChunk]:
        """Split all pages of a ProcessedDocument into TextChunk objects."""
        chunks: List[TextChunk] = []
        global_idx = 0

        for page in doc.pages:
            splits = self.splitter.split_text(page.text)
            for split_text in splits:
                split_text = split_text.strip()
                if not split_text:
                    continue
                chunk_id = f"{doc.doc_id}_p{page.page_number}_c{global_idx}"
                meta = {
                    "chunk_id": chunk_id,
                    "doc_id": doc.doc_id,
                    "filename": doc.filename,
                    "page_number": page.page_number,
                    "chunk_index": global_idx,
                    "title": doc.metadata.get("title", doc.filename),
                }
                chunks.append(
                    TextChunk(
                        chunk_id=chunk_id,
                        doc_id=doc.doc_id,
                        filename=doc.filename,
                        page_number=page.page_number,
                        chunk_index=global_idx,
                        text=split_text,
                        metadata=meta,
                    )
                )
                global_idx += 1

        return chunks

