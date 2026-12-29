"""Select disposable storage before importing app modules."""

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

root = Path(tempfile.mkdtemp(prefix="repolens-test-"))
os.environ.update(
    DATABASE_URL=str(root / "test.db"),
    VECTOR_DB_PATH=str(root / "vectors"),
    REPO_STORAGE_PATH=str(root / "repos"),
    ANONYMIZED_TELEMETRY="False",
)
from app.main import app


@pytest.fixture
def sample_repo_path():
    return str(Path(__file__).resolve().parents[2] / "examples" / "sample-repository")


@pytest.fixture
def test_db():
    return root / "test.db"


@pytest.fixture
def client(monkeypatch):
    if not os.getenv("LIVE_TEST"):
        from app.api.routes import query
        from app.services import analysis

        async def offline():
            return False

        monkeypatch.setattr(query.llm_provider, "is_available", offline)
        monkeypatch.setattr(query.vector_store, "available", False)
        monkeypatch.setattr(analysis, "vectors", lambda *args: True)
    with TestClient(app) as test:
        yield test
