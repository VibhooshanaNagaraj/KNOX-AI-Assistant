"""Knowledge Graph extraction and visualization using NetworkX and PyVis."""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import networkx as nx
from pyvis.network import Network

from core.llm_service import LLMService
from core.vector_store import VectorStore


KG_SYSTEM_PROMPT = """You are a Knowledge Graph Extraction Engine.
Extract key entities (people, organizations, concepts, technologies, metrics, policies) and their relationships from the text.
Output valid JSON ONLY with this schema:
{
  "triples": [
    {
      "source": "Entity A",
      "relation": "relationship_verb",
      "target": "Entity B",
      "evidence": "Filename, p. X"
    }
  ]
}
Extract up to 20 high-value, accurate triples supported by the text."""


class KnowledgeGraphService:
    """Builds and visualizes an evidence-linked knowledge graph."""

    def __init__(self, vector_store: VectorStore, llm_service: LLMService):
        self.vector_store = vector_store
        self.llm_service = llm_service

    def extract_graph(self, doc_ids: Optional[List[str]] = None, max_chunks: int = 10) -> Tuple[nx.DiGraph, List[Dict[str, Any]]]:
        """Extract entities and relationships into a NetworkX DiGraph."""
        chunks = self.vector_store.get_all_chunks(doc_ids=doc_ids)[:max_chunks]
        graph = nx.DiGraph()
        if not chunks:
            return graph, []

        context = "\n\n".join(
            f"[{c['metadata'].get('filename', 'Doc')}, p.{c['metadata'].get('page_number', '?')}]: {c['text'][:400]}"
            for c in chunks
        )
        prompt = f"Text Excerpts:\n{context}\n\nExtract knowledge graph triples in JSON:"
        raw = self.llm_service.generate(prompt=prompt, system_prompt=KG_SYSTEM_PROMPT)

        triples: List[Dict[str, Any]] = []
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(0))
                triples = data.get("triples", [])
            except json.JSONDecodeError:
                triples = []

        for t in triples:
            src = str(t.get("source", "")).strip()
            rel = str(t.get("relation", "related_to")).strip()
            tgt = str(t.get("target", "")).strip()
            ev = str(t.get("evidence", "")).strip()
            if src and tgt:
                graph.add_node(src, title=src)
                graph.add_node(tgt, title=tgt)
                graph.add_edge(src, tgt, label=rel, title=f"{rel} ({ev})", evidence=ev)

        return graph, triples

    @staticmethod
    def render_pyvis_html(graph: nx.DiGraph, output_path: Path) -> str:
        """Render a NetworkX graph to an interactive dark-themed PyVis HTML string."""
        net = Network(height="520px", width="100%", bgcolor="#0e1117", font_color="#f8fafc", directed=True)
        net.barnes_hut(gravity=-3500, central_gravity=0.3, spring_length=140)

        for node in graph.nodes():
            degree = graph.degree(node)
            net.add_node(
                node,
                label=node,
                size=16 + min(degree * 4, 24),
                color="#8b5cf6" if degree > 2 else "#3b82f6",
                font={"color": "#f8fafc", "size": 13},
            )

        for u, v, data in graph.edges(data=True):
            net.add_edge(
                u,
                v,
                label=data.get("label", ""),
                title=data.get("title", ""),
                color="#64748b",
                arrows="to",
            )

        net.save_graph(str(output_path))
        return output_path.read_text(encoding="utf-8")

