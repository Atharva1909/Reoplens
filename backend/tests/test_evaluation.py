"""Small reproducible retrieval benchmark. No generation or remote model required."""

import os

import pytest
from app.api.routes import query

QUESTIONS = [
    ("Where is login_user defined?", "src/auth/service.py"),
    ("Where does the application register routes?", "src/app.py"),
    ("How are product fields validated?", "src/api/validators.py"),
    ("Where does the project format currency?", "js/utils.js"),
    ("Where is TypedApiClient defined?", "ts/client.ts"),
    ("Which function writes request logs?", "src/utils/logger.py"),
    ("Where is get_user_by_username implemented?", "src/database/models.py"),
    ("Where is the TypeScript password validator?", "ts/validator.ts"),
]


@pytest.mark.skipif(not os.environ.get("LIVE_TEST"), reason="requires local embeddings")
def test_benchmark(client, sample_repo_path, monkeypatch):
    async def offline():
        return False

    monkeypatch.setattr(query.llm_provider, "is_available", offline)
    rid = client.post(
        "/api/repositories/import",
        json={"source": sample_repo_path, "source_type": "local"},
    ).json()["id"]
    stats = client.get(f"/api/repositories/{rid}/status").json()
    print("Analysis", stats)
    assert stats["status"] == "completed" and stats["stats"]["total_entities"] > 0
    for mode in ("lexical", "fusion", "graph"):
        monkeypatch.setattr(query.vector_store, "available", mode != "lexical")
        ranks = []
        times = []
        for q, expected in QUESTIONS:
            r = client.post(
                f"/api/query/{rid}",
                json={"question": q, "graph_depth": 2 if mode == "graph" else 0},
            ).json()
            paths = [f["path"] for f in r["relevant_files"]]
            times.append(r["retrieval_metadata"]["retrieval_time_ms"])
            ranks.append(paths.index(expected) + 1 if expected in paths else 0)
            if mode != "lexical":
                assert r["retrieval_metadata"]["vector_results_count"] > 0
        print(
            mode,
            "ranks",
            ranks,
            "Top1",
            ranks.count(1),
            "Top5",
            sum(0 < x <= 5 for x in ranks),
            "MRR",
            round(sum(1 / x for x in ranks if x) / len(ranks), 3),
            "mean ms",
            round(sum(times) / len(times), 1),
        )
