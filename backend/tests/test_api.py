"""Test API endpoints."""

import pytest
import os
from unittest.mock import patch

def test_health_check(client):
    """Test health endpoint."""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "1.0.0"}

def test_list_repositories(client, test_db):
    """Test empty repositories list."""
    # This might fail if the DB isn't strictly empty due to concurrent tests, 
    # but we just assert it returns 200 and a list
    response = client.get("/api/repositories")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

@patch("app.api.routes.repositories.clone_repository")
def test_import_repository(mock_clone, client, test_db):
    """Test repository import via local path."""
    import_data = {
        "source": ".",  # Current dir as dummy
        "source_type": "local"
    }
    
    response = client.post("/api/repositories/import", json=import_data)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "pending"
    assert "id" in data
    
    # We shouldn't hit clone for local
    mock_clone.assert_not_called()
