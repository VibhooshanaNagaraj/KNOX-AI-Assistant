"""Application configuration for KNOX AI."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass
class Settings:
    """Centralized settings loaded from environment variables."""

    app_name: str = os.getenv("APP_NAME", "KNOX AI")
    app_tagline: str = "Knowledge Intelligence System"
    app_env: str = os.getenv("APP_ENV", "production")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    # Ollama
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    llm_model: str = os.getenv("LLM_MODEL", "qwen2.5:3b")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")
    llm_temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.1"))
    llm_max_tokens: int = int(os.getenv("LLM_MAX_TOKENS", "2048"))

    # Storage
    upload_dir: Path = field(default_factory=lambda: BASE_DIR / os.getenv("UPLOAD_DIR", "data/uploads"))
    chroma_db_dir: Path = field(default_factory=lambda: BASE_DIR / os.getenv("CHROMA_DB_DIR", "chroma_db"))
    sqlite_db_path: Path = field(default_factory=lambda: BASE_DIR / os.getenv("SQLITE_DB_PATH", "data/knox_ai.db"))

    # RAG
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "1000"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "200"))
    top_k_semantic: int = int(os.getenv("TOP_K_SEMANTIC", "6"))
    top_k_keyword: int = int(os.getenv("TOP_K_KEYWORD", "6"))
    top_k_final: int = int(os.getenv("TOP_K_FINAL", "5"))

    # Limits
    max_file_size_mb: int = 50
    collection_name: str = "knox_documents"

    def ensure_directories(self) -> None:
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.chroma_db_dir.mkdir(parents=True, exist_ok=True)
        self.sqlite_db_path.parent.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_directories()

