"""Local LLM service powered by Ollama (Qwen)."""

from typing import Any, Dict, List, Optional
import requests
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage


class LLMService:
    """Manages local LLM inference via Ollama."""

    def __init__(
        self,
        model: str = "qwen2.5:3b",
        base_url: str = "http://localhost:11434",
        temperature: float = 0.1,
        num_predict: int = 2048,
    ):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.temperature = temperature
        self.num_predict = num_predict
        self._client = ChatOllama(
            model=self.model,
            base_url=self.base_url,
            temperature=self.temperature,
            num_predict=self.num_predict,
        )

    @property
    def client(self) -> ChatOllama:
        return self._client

    def check_status(self) -> Dict[str, Any]:
        """Check Ollama server reachability and installed models."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=3)
            if resp.status_code != 200:
                return {"running": False, "models": [], "error": f"HTTP {resp.status_code}"}
            models = [m.get("name", "") for m in resp.json().get("models", [])]
            has_llm = any(self.model in m for m in models)
            return {
                "running": True,
                "models": models,
                "has_llm": has_llm,
                "error": None if has_llm else f"Model '{self.model}' not found. Run: ollama pull {self.model}",
            }
        except Exception as exc:
            return {
                "running": False,
                "models": [],
                "has_llm": False,
                "error": f"Ollama not reachable at {self.base_url}: {exc}",
            }

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate a response from the local LLM."""
        messages: List[Any] = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))
        response = self._client.invoke(messages)
        return str(response.content).strip()

