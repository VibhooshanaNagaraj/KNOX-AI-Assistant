"""Conflict detection service for identifying genuine contradictions across documents."""

import json
import re
from typing import Any, Dict, List

from core.llm_service import LLMService
from core.vector_store import VectorStore


CONFLICT_SYSTEM_PROMPT = """You are a rigorous Fact-Checking & Conflict Detection Analyst.
Analyze the provided document excerpts to find GENUINE CONTRADICTIONS (mutually exclusive claims, conflicting numbers, dates, policies, or conclusions).
CRITICAL RULE:
- Do NOT label merely different or complementary information as a contradiction.
- Only report a conflict if two statements directly contradict each other with sufficient evidence.
Output valid JSON ONLY with this schema:
{
  "conflicts": [
    {
      "topic": "Short topic name",
      "severity": "High | Medium | Low",
      "statement_a": "Exact claim from Document A",
      "source_a": "Filename, p. X",
      "statement_b": "Contradictory claim from Document B",
      "source_b": "Filename, p. Y",
      "explanation": "Why these two statements are mutually contradictory."
    }
  ],
  "summary": "Brief summary of conflict analysis."
}"""


class ConflictDetectionService:
    """Detects contradictory statements across multiple documents with provenance."""

    def __init__(self, vector_store: VectorStore, llm_service: LLMService):
        self.vector_store = vector_store
        self.llm_service = llm_service

    def detect_conflicts(self, doc_ids: List[str]) -> Dict[str, Any]:
        """Analyze selected documents for genuine contradictions."""
        if len(doc_ids) < 2:
            raise ValueError("Conflict detection requires at least 2 documents.")

        excerpts: List[str] = []
        for did in doc_ids:
            chunks = self.vector_store.get_all_chunks(doc_ids=[did])[:5]
            for c in chunks:
                fname = c["metadata"].get("filename", "Unknown")
                page = c["metadata"].get("page_number", "?")
                excerpts.append(f"[{fname}, p.{page}]: {c['text'][:450]}")

        prompt = "Document Excerpts:\n" + "\n\n".join(excerpts) + "\n\nIdentify genuine contradictions in JSON:"
        raw = self.llm_service.generate(prompt=prompt, system_prompt=CONFLICT_SYSTEM_PROMPT)

        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(0))
                if "conflicts" in data:
                    return data
            except json.JSONDecodeError:
                pass

        return {
            "conflicts": [],
            "summary": raw,
        }

