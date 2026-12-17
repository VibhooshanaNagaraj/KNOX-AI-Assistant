"""ChromaDB vector store manager for persistent document embeddings."""

from pathlib import Path
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from core.embedding_service import EmbeddingService
from core.text_chunker import TextChunk


class VectorStore:
    """Manages persistent ChromaDB storage and similarity search."""

    def __init__(
        self,
        persist_dir: Path,
        embedding_service: EmbeddingService,
        collection_name: str = "knox_documents",
    ):
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.embedding_service = embedding_service
        self.collection_name = collection_name

        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(self, chunks: List[TextChunk]) -> int:
        """Embed and store TextChunk objects in ChromaDB."""
        if not chunks:
            return 0

        texts = [c.text for c in chunks]
        ids = [c.chunk_id for c in chunks]
        metadatas = [c.metadata for c in chunks]
        embeddings = self.embedding_service.embed_documents(texts)

        self.collection.upsert(
            ids=ids,
            documents=texts,
            metadatas=metadatas,
            embeddings=embeddings,
        )
        return len(chunks)

    def delete_document(self, doc_id: str) -> None:
        """Remove all chunks belonging to a document."""
        self.collection.delete(where={"doc_id": doc_id})

    def similarity_search(
        self,
        query: str,
        top_k: int = 6,
        doc_ids: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Perform semantic vector search."""
        if self.collection.count() == 0:
            return []

        query_embedding = self.embedding_service.embed_query(query)
        where_filter = {"doc_id": {"$in": doc_ids}} if doc_ids else None

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self.collection.count()),
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        items: List[Dict[str, Any]] = []
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        dists = results.get("distances", [[]])[0]

        for text, meta, dist in zip(docs, metas, dists):
            items.append(
                {
                    "text": text,
                    "metadata": meta,
                    "score": max(0.0, 1.0 - float(dist)),
                    "source": "semantic",
                }
            )
        return items

    def get_all_chunks(self, doc_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Retrieve all stored chunks (optionally filtered by doc_ids) for BM25/analysis."""
        if self.collection.count() == 0:
            return []

        where_filter = {"doc_id": {"$in": doc_ids}} if doc_ids else None
        results = self.collection.get(
            where=where_filter,
            include=["documents", "metadatas"],
        )

        items: List[Dict[str, Any]] = []
        for text, meta in zip(results.get("documents", []), results.get("metadatas", [])):
            items.append({"text": text, "metadata": meta})
        return items

    def count(self) -> int:
        return self.collection.count()

