"""Opt-in GitHub transport check using an isolated checkout."""

import os
import pytest


@pytest.mark.skipif(not os.getenv("REPOLENS_REMOTE_TEST"), reason="requires GitHub")
def test_remote(client):
    payload = {
        "source": "https://github.com/Atharva1909/Reoplens",
        "source_type": "github",
    }
    rid = client.post("/api/repositories/import", json=payload).json()["id"]
    status = client.get(f"/api/repositories/{rid}/status").json()
    print("Remote status", status)
    assert status["status"] == "completed" and status["stats"]["commits"] > 0
    assert client.get(f"/api/repositories/{rid}/changes").json()
    for question, expected in [
        ("Where is clone_repository implemented?", "backend/app/utils/git.py"),
        (
            "Which file defines the PythonParser class?",
            "backend/app/parser/python_parser.py",
        ),
        ("Where does the scanner count lines?", "backend/app/services/scanner.py"),
    ]:
        result = client.post(f"/api/query/{rid}", json={"question": question}).json()
        paths = [f["path"] for f in result["relevant_files"]]
        print(question, paths.index(expected) + 1 if expected in paths else "miss")
