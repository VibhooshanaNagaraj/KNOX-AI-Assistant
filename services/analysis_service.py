"""Intelligent analysis service: summaries, key insights, missing info, and topic summaries."""

from typing import Any, Dict, List, Optional

from core.llm_service import LLMService
from core.vector_store import VectorStore


class AnalysisService:
    """Provides document summarization, insight extraction, and gap analysis."""

    def __init__(self, vector_store: VectorStore, llm_service: LLMService):
        self.vector_store = vector_store
        self.llm_service = llm_service

    def generate_insights(
        self,
        doc_ids: Optional[List[str]] = None,
        topic: str = "",
        max_chunks: int = 12,
    ) -> Dict[str, str]:
        """Generate executive summary, key insights, and missing information analysis."""
        chunks = self.vector_store.get_all_chunks(doc_ids=doc_ids)[:max_chunks]
        if not chunks:
            return {
                "summary": "No indexed content available.",
                "insights": "",
                "missing_info": "",
            }

        context = "\n\n".join(
            f"[{c['metadata'].get('filename', 'Doc')}, p.{c['metadata'].get('page_number', '?')}]: {c['text'][:450]}"
            for c in chunks
        )
        topic_instruction = f"Focus specifically on the topic: '{topic}'.\n" if topic else ""

        prompt = (
            f"{topic_instruction}"
            f"Analyze the following document excerpts and provide:\n"
            f"1. **Executive Summary** (concise, evidence-backed)\n"
            f"2. **Key Insights** (bulleted list with [Filename, p. X] citations)\n"
            f"3. **Missing Information / Gaps** (what important details, metrics, or edge cases are absent)\n\n"
            f"Excerpts:\n{context}"
        )

        result = self.llm_service.generate(
            prompt=prompt,
            system_prompt="You are KNOX AI, an analytical intelligence engine. Ground every point in the provided excerpts.",
        )
        return {"full_report": result}

