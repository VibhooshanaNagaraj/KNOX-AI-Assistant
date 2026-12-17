"""Embedding service powered by Ollama (nomic-embed-text)."""

from typing import List
import requests
from langchain_ollama import OllamaEmbeddings


class EmbeddingService:
    """Manages local embedding generation via Ollama."""

    def __init__(self, model: str = "nomic-embed-text", base_url: str = "http://localhost:11434"):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self._client = OllamaEmbeddings(model=self.model, base_url=self.base_url)

    @property
    def client(self) -> OllamaEmbeddings:
        return self._client

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return self._client.embed_documents(texts)

    def embed_query(self, text: str) -> List[float]:
        return self._client.embed_query(text)

    def is_available(self) -> bool:
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=3)
            if resp.status_code != 200:
                return False
            models = [m.get("name", "") for m in resp.json().get("models", [])]
            return any(self.model in m for m in models)
        except Exception:
            return False

