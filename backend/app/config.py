import os
from pathlib import Path
from pydantic_settings import BaseSettings

# Points to d:\RAG_MCP (project root), two levels up from backend/app/config.py
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    anthropic_api_key: str = ""
    chroma_persist_dir: str = str(PROJECT_ROOT / "data" / "chromadb")
    upload_dir: str = str(PROJECT_ROOT / "data" / "uploads")
    analysis_cache_dir: str = str(PROJECT_ROOT / "data" / "analysis_cache")
    embedding_model: str = "all-MiniLM-L6-v2"
    claude_model: str = "claude-sonnet-4-20250514"
    chunk_size: int = 1500
    chunk_overlap: int = 200
    top_k_retrieval: int = 15

    model_config = {
        "env_file": str(PROJECT_ROOT / "backend" / ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()

os.makedirs(settings.chroma_persist_dir, exist_ok=True)
os.makedirs(settings.upload_dir, exist_ok=True)
os.makedirs(settings.analysis_cache_dir, exist_ok=True)
