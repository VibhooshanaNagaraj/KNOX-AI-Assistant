"""RAG pipeline for grounded, citation-backed question answering."""

from typing import Any, Dict, List, Optional

from core.llm_service import LLMService
from core.retrieval_service import RetrievalService


RAG_SYSTEM_PROMPT = """You are KNOX AI, a Document Intelligence Assistant.
Answer the user's question directly and concisely using ONLY the provided Context Excerpts.
Rules:
1. Read all Context Excerpts carefully and extract the relevant answer even if the question uses different wording.
2. Never invent facts not present in the Context Excerpts.
3. Cite the exact filename and page number shown in the Source header (e.g. [filename.pdf, p. 1]).
4. Only if the Context Excerpts contain no relevant information at all, reply: "The provided documents do not contain sufficient evidence to answer this question." """


class RAGPipeline:
    """Orchestrates hybrid retrieval and grounded LLM generation."""

    def __init__(self, retrieval_service: RetrievalService, llm_service: LLMService):
        self.retrieval_service = retrieval_service
        self.llm_service = llm_service

    def answer_question(
        self,
        question: str,
        doc_ids: Optional[List[str]] = None,
        chat_history: Optional[List[Dict[str, str]]] = None,
        top_k: int = 5,
    ) -> Dict[str, Any]:
        """Retrieve relevant evidence and generate a grounded answer with citations."""
        hits = self.retrieval_service.hybrid_search(
            query=question,
            top_k_final=top_k,
            doc_ids=doc_ids,
        )

        if not hits:
            return {
                "answer": "No relevant evidence was found in the indexed documents for your query.",
                "citations": [],
                "context_used": [],
            }

        context_blocks: List[str] = []
        citations: List[Dict[str, Any]] = []
        seen_cites = set()

        for idx, hit in enumerate(hits, start=1):
            meta = hit["metadata"]
            fname = meta.get("filename", "Unknown")
            page = meta.get("page_number", "?")
            context_blocks.append(f"[{idx}] Source: {fname} (Page {page})\n{hit['text']}")

            cite_key = (fname, page)
            if cite_key not in seen_cites:
                seen_cites.add(cite_key)
                citations.append(
                    {
                        "filename": fname,
                        "page_number": page,
                        "score": hit["score"],
                        "retrieval_mode": hit.get("retrieval_mode", "hybrid"),
                        "excerpt": hit["text"][:280] + ("..." if len(hit["text"]) > 280 else ""),
                    }
                )

        history_text = ""
        if chat_history:
            recent = chat_history[-4:]
            history_text = "\n".join(f"{m['role'].capitalize()}: {m['content']}" for m in recent)
            history_text = f"Recent Conversation:\n{history_text}\n\n"

        prompt = (
            f"{history_text}"
            f"Context Excerpts:\n"
            + "\n\n---\n\n".join(context_blocks)
            + f"\n\nQuestion: {question}\n\nAnswer (with inline [DocumentName, p. PageNumber] citations):"
        )

        answer = self.llm_service.generate(prompt=prompt, system_prompt=RAG_SYSTEM_PROMPT)
        return {
            "answer": answer,
            "citations": citations,
            "context_used": hits,
        }

