"""Hybrid retrieval service combining semantic search, BM25 keyword search, and RRF reranking."""

import re
from typing import Any, Dict, List, Optional

from rank_bm25 import BM25Okapi

from core.vector_store import VectorStore


def _tokenize(text: str) -> List[str]:
    return re.findall(r"\b\w+\b", text.lower())


class RetrievalService:
    """Executes semantic, keyword (BM25), and hybrid RRF retrieval."""

    def __init__(self, vector_store: VectorStore):
        self.vector_store = vector_store

    def keyword_search(
        self,
        query: str,
        top_k: int = 6,
        doc_ids: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Perform BM25 keyword-based retrieval over stored chunks."""
        chunks = self.vector_store.get_all_chunks(doc_ids=doc_ids)
        if not chunks:
            return []

        corpus = [_tokenize(c["text"]) for c in chunks]
        bm25 = BM25Okapi(corpus)
        query_tokens = _tokenize(query)
        if not query_tokens:
            return []

        scores = bm25.get_scores(query_tokens)
        ranked = sorted(
            zip(chunks, scores),
            key=lambda x: x[1],
            reverse=True,
        )[:top_k]

        results: List[Dict[str, Any]] = []
        for chunk, score in ranked:
            if score > 0:
                results.append(
                    {
                        "text": chunk["text"],
                        "metadata": chunk["metadata"],
                        "score": float(score),
                        "source": "keyword",
                    }
                )
        return results

    def hybrid_search(
        self,
        query: str,
        top_k_semantic: int = 6,
        top_k_keyword: int = 6,
        top_k_final: int = 5,
        doc_ids: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Combine semantic and keyword search using Reciprocal Rank Fusion (RRF) + term-overlap reranking."""
        semantic_hits = self.vector_store.similarity_search(query, top_k=top_k_semantic, doc_ids=doc_ids)
        keyword_hits = self.keyword_search(query, top_k=top_k_keyword, doc_ids=doc_ids)

        rrf_k = 60
        fused: Dict[str, Dict[str, Any]] = {}

        for rank, item in enumerate(semantic_hits, start=1):
            cid = item["metadata"].get("chunk_id", item["text"][:40])
            entry = fused.setdefault(
                cid,
                {
                    "text": item["text"],
                    "metadata": item["metadata"],
                    "rrf_score": 0.0,
                    "sources": set(),
                },
            )
            entry["rrf_score"] += 1.0 / (rrf_k + rank)
            entry["sources"].add("semantic")

        for rank, item in enumerate(keyword_hits, start=1):
            cid = item["metadata"].get("chunk_id", item["text"][:40])
            entry = fused.setdefault(
                cid,
                {
                    "text": item["text"],
                    "metadata": item["metadata"],
                    "rrf_score": 0.0,
                    "sources": set(),
                },
            )
            entry["rrf_score"] += 1.0 / (rrf_k + rank)
            entry["sources"].add("keyword")

        # Lightweight reranking boost for exact query term overlap
        query_terms = set(_tokenize(query))
        reranked: List[Dict[str, Any]] = []
        for entry in fused.values():
            doc_terms = set(_tokenize(entry["text"]))
            overlap = len(query_terms & doc_terms) / max(1, len(query_terms))
            final_score = entry["rrf_score"] + 0.01 * overlap
            reranked.append(
                {
                    "text": entry["text"],
                    "metadata": entry["metadata"],
                    "score": round(final_score, 4),
                    "retrieval_mode": "+".join(sorted(entry["sources"])),
                }
            )

        reranked.sort(key=lambda x: x["score"], reverse=True)
        return reranked[:top_k_final]

