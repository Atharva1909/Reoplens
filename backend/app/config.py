"""Application configuration from environment variables."""

import os
from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """RepoLens configuration with safe defaults for local-first operation."""

    # Paths
    repo_storage_path: str = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "repo_storage"
    )
    database_url: str = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "repolens.db"
    )
    vector_db_path: str = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "chroma_data"
    )

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"

    # Embedding
    embedding_model: str = "all-MiniLM-L6-v2"

    # Analysis Limits
    git_timeout_seconds: int = 600
    max_file_size: int = 1_048_576  # 1MB
    max_context_size: int = 8000  # chars for LLM context
    graph_max_depth: int = 2

    # Server
    host: str = "127.0.0.1"
    port: int = 8000

    # Scanner defaults
    ignored_directories: list[str] = [
        ".git",
        "node_modules",
        "env",
        "repo_storage",
        "chroma_data",
        "venv",
        "virtualenv",
        "site-packages",
        ".venv",
        "__pycache__",
        "dist",
        "build",
        "target",
        "coverage",
        ".idea",
        ".vscode",
        ".eggs",
        "*.egg-info",
        ".pytest_cache",
        ".mypy_cache",
        ".tox",
        "htmlcov",
        ".next",
        ".nuxt",
    ]

    supported_extensions: dict[str, str] = {
        ".java": "java",
        ".html": "html",
        ".css": "css",
        ".md": "documentation",
        ".rst": "documentation",
        ".txt": "documentation",
        ".mjs": "javascript",
        ".cjs": "javascript",
        ".py": "python",
        ".js": "javascript",
        ".jsx": "javascript",
        ".ts": "typescript",
        ".tsx": "typescript",
    }

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

# Ensure directories exist
Path(settings.repo_storage_path).mkdir(parents=True, exist_ok=True)
