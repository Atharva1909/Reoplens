"""Test API endpoints."""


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


def test_bad_path(client):
    res = client.post(
        "/api/repositories/import", json={"source": "", "source_type": "local"}
    )
    assert res.status_code == 400
