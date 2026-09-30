"""Pytest configuration and shared fixtures."""

import os
import pytest
import pytest_asyncio
import aiosqlite
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app
from app.database import init_db, DB_PATH
from app.config import settings

@pytest.fixture
def sample_repo_path():
    """Return the absolute path to the sample repository."""
    # Compute relative to the tests directory
    tests_dir = Path(__file__).parent.parent.parent
    path = tests_dir / "examples" / "sample-repository"
    return str(path.absolute())

@pytest_asyncio.fixture
async def test_db():
    """Setup a test database."""
    # Change DB path for tests
    original_db = settings.database_url
    settings.database_url = "test_repolens.db"
    
    # Initialize schema
    await init_db()
    
    yield settings.database_url
    
    # Cleanup
    if os.path.exists("test_repolens.db"):
        os.remove("test_repolens.db")
    if os.path.exists("test_repolens.db-wal"):
        os.remove("test_repolens.db-wal")
    if os.path.exists("test_repolens.db-shm"):
        os.remove("test_repolens.db-shm")
        
    settings.database_url = original_db

@pytest.fixture
def client():
    """Test client for FastAPI."""
    return TestClient(app)
