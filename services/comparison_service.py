"""Document comparison service for structured multi-document analysis."""

import json
import re
from typing import Any, Dict, List

from core.llm_service import LLMService
from core.vector_store import VectorStore


COMPARISON_SYSTEM_PROMPT = """You are an expert Document Comparison Analyst.
Compare the provided documents strictly based on their excerpts.
Output valid JSON ONLY with this exact schema:
{
  "executive_summary": "Brief 2-3 sentence overview of how the documents relate.",
  "similarities": [
    {"aspect": "Topic/Area", "finding": "What is shared", "evidence": "DocA p.X & DocB p.Y"}
  ],
  "differences": [
    {"aspect": "Topic/Area", "doc_a_position": "...", "doc_b_position": "...", "evidence": "DocA p.X vs DocB p.Y"}
  ]
}
Do not invent facts not present in the excerpts."""


class ComparisonService:
    """Compares two or more indexed documents and extracts similarities and differences."""

    def __init__(self, vector_store: VectorStore, llm_service: LLMService):
        self.vector_store = vector_store
        self.llm_service = llm_service

    def _sample_doc_context(self, doc_id: str, max_chunks: int = 6) -> str:
        chunks = self.vector_store.get_all_chunks(doc_ids=[doc_id])
        selected = chunks[:max_chunks]
        return "\n".join(
            f"[{c['metadata'].get('filename', 'Doc')} p.{c['metadata'].get('page_number', '?')}]: {c['text'][:500]}"
            for c in selected
        )

    def compare_documents(self, doc_ids: List[str], focus_topic: str = "") -> Dict[str, Any]:
        """Compare 2+ documents and return structured similarities and differences."""
        if len(doc_ids) < 2:
            raise ValueError("Please select at least 2 documents to compare.")

        contexts = [self._sample_doc_context(did) for did in doc_ids]
        combined = "\n\n====================\n\n".join(contexts)
        topic_clause = f"Focus especially on: {focus_topic}\n" if focus_topic else ""

        prompt = f"{topic_clause}Document Excerpts:\n{combined}\n\nReturn the comparison JSON:"
        raw = self.llm_service.generate(prompt=prompt, system_prompt=COMPARISON_SYSTEM_PROMPT)

        parsed = self._extract_json(raw)
        if parsed:
            return parsed

        return {
            "executive_summary": raw,
            "similarities": [],
            "differences": [],
        }

    @staticmethod
    def _extract_json(text: str) -> Dict[str, Any] | None:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            return None
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            return None

