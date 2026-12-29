def analyze(client, path, force=False):
    result = client.post(
        "/api/repositories/import",
        params={"force": force},
        json={"source": str(path), "source_type": "local"},
    )
    assert result.status_code == 200, result.text
    rid = result.json()["id"]
    status = client.get(f"/api/repositories/{rid}/status").json()
    assert status["status"] == "completed", status
    return rid, status["stats"]


def test_flow(client, tmp_path):
    (tmp_path / "a.py").write_text(
        "from z import lookup\ndef run():\n    return lookup()\n"
    )
    (tmp_path / "z.py").write_text("def lookup():\n    return 5\n")
    (tmp_path / "Page.java").write_text(
        "class Page { void load(){ show(); } void show(){} }"
    )
    (tmp_path / "README.md").write_text("# Setup\nUse python to run the app.")
    (tmp_path / "style.css").write_text(".box { color: blue; }")
    (tmp_path / "index.html").write_text('<div class="box">Hello</div>')
    (tmp_path / "app.js").write_text("function start(){ return 5; }")
    rid, stats = analyze(client, tmp_path)
    assert not stats["warnings"], stats
    assert stats["supported_files"] == 7
    prefix = f"/api/repositories/{rid}"
    rows = client.get(prefix + "/files").json()
    assert (
        "lookup"
        in client.get(
            prefix
            + "/files/"
            + next(x["id"] for x in rows if x["relative_path"] == "a.py")
        ).json()["content"]
    )
    graph = client.get(f"/api/graph/{rid}?depth=5").json()
    assert {"IMPORTS", "CALLS", "REFERENCES"} <= {e["type"] for e in graph["edges"]}, (
        graph
    )
    answer = client.post(
        f"/api/query/{rid}", json={"question": "Where is lookup defined?"}
    ).json()
    assert answer["relevant_files"], answer
    import os

    if os.getenv("LIVE_TEST"):
        print(answer)
        assert (
            answer["retrieval_metadata"]["vector_results_count"] > 0
            and answer["ai_generated"]
        )
    else:
        rid2, _ = analyze(client, tmp_path, True)
        assert rid != rid2
        assert (
            client.get(f"/api/repositories/{rid2}/files/" + rows[0]["id"]).status_code
            == 404
        )


def test_history_and_localization(client, tmp_path):
    import subprocess

    def git(*args):
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=Test Author",
                "-c",
                "user.email=test@example.invalid",
                *args,
            ],
            cwd=tmp_path,
            check=True,
        )

    git("init")
    (tmp_path / "app.py").write_text(
        "def a(): return b()\ndef b(): return c()\ndef c(): return 1/0\n"
    )
    git("add", "app.py")
    git("commit", "-m", "Example")
    rid, stats = analyze(client, tmp_path)
    assert stats["commits"] == 1, stats
    result = client.post(
        f"/api/query/{rid}/localize", json={"question": 'File "app.py", line 3, in c'}
    ).json()
    top = result["candidates"][0]
    assert top["name"] == "c" and top["changes"][0]["author"] == "Test Author"
    assert top["line_commit"] == top["changes"][0]["revision"], top
    cached = client.post(
        "/api/repositories/import",
        json={"source": str(tmp_path), "source_type": "local"},
    ).json()
    assert (
        client.get("/api/repositories/" + cached["id"] + "/status").json()["stats"][
            "reuse"
        ]
        == rid
    )


def test_depth_and_resolution(client, tmp_path):
    (tmp_path / "a.js").write_text(
        'import { b } from "./b.js";\nfunction start(){ b(); }'
    )
    (tmp_path / "b.js").write_text("function b(){ c(); }\nfunction c(){ return 5; }")
    (tmp_path / "other.js").write_text("function b(){ return 10; }")
    rid, _ = analyze(client, tmp_path)
    uid = client.get(f"/api/entities/{rid}?search=start").json()[0]["id"]

    def neighbors(depth):
        rows = client.get(f"/api/graph/{rid}?center={uid}&depth={depth}").json()[
            "nodes"
        ]
        return {(r["file_path"], r["name"]) for r in rows}

    assert ("b.js", "b") in neighbors(1)
    assert ("other.js", "b") not in neighbors(1)
    assert ("b.js", "c") not in neighbors(1)
    assert ("b.js", "c") in neighbors(2)


def test_failures(client, tmp_path):
    rid = client.post(
        "/api/repositories/import",
        json={"source": str(tmp_path), "source_type": "local"},
    ).json()["id"]
    assert client.get(f"/api/repositories/{rid}/status").json()["status"] == "error"
    (tmp_path / "bad.py").write_text("def broken(\n")
    _, stats = analyze(client, tmp_path)
    assert stats["warnings"]


def test_sample_traces(client, sample_repo_path):
    rid, _ = analyze(client, sample_repo_path)
    cases = [
        ('File "src/auth/service.py", line 15, in login_user', "login_user"),
        ('File "src/app.py", line 34, in create_app', "create_app"),
        ("TypeError at formatDate (js/utils.js:2:3)", "formatDate"),
        ("Error at validatePassword (ts/validator.ts:14:5)", "validatePassword"),
    ]
    for question, name in cases:
        result = client.post(
            f"/api/query/{rid}/localize", json={"question": question}
        ).json()
        assert result["candidates"][0]["name"] == name, result


def test_compiled_ui(client):
    from app.main import ui

    if (ui / "index.html").exists():
        html = client.get("/")
        assert html.status_code == 200 and 'id="root"' in html.text
        import re

        bundle = re.search('src="(/assets/[^"]+.js)"', html.text)
        assert bundle and client.get(bundle.group(1)).status_code == 200


def test_bad_citation(client, tmp_path, monkeypatch):
    from app.api.routes.query import llm_provider

    (tmp_path / "doc.md").write_text("The installation guide.")
    rid, _ = analyze(client, tmp_path)

    async def yes():
        return True

    async def invalid(*args):
        return "See [E99]"

    monkeypatch.setattr(llm_provider, "is_available", yes)
    monkeypatch.setattr(llm_provider, "generate_response", invalid)
    result = client.post(
        f"/api/query/{rid}", json={"question": "installation guide"}
    ).json()
    assert result["relevant_entities"] and not result["ai_generated"]
    assert "unknown evidence" in result["answer"]


def test_legacy_artifacts_and_recovery(client, tmp_path):
    from app.graph.store import location

    (tmp_path / "info.txt").write_text("Guide", encoding="utf16")
    rid, stats = analyze(client, tmp_path)
    assert not stats["warnings"]
    location(rid).rename(tmp_path / "moved.kuzu")
    status = client.get(f"/api/repositories/{rid}/status").json()
    assert status["status"] == "rebuild_required"
    assert "knowledge graph" in status["error"]
    replacement, _ = analyze(client, tmp_path)
    assert replacement != rid


def test_frame_without_directory_and_search_outage(client, tmp_path, monkeypatch):
    from app.api.routes.query import hybrid_retrieval

    (tmp_path / "Backend").mkdir()
    (tmp_path / "Backend" / "main.py").write_text("def submit():\n    return 42\n")
    rid, _ = analyze(client, tmp_path)

    async def unavailable(*args):
        raise RuntimeError("offline")

    monkeypatch.setattr(hybrid_retrieval, "retrieve", unavailable)
    r = client.post(
        f"/api/query/{rid}/localize", json={"question": "main.py line 2"}
    ).json()
    assert r["warning"]
    assert r["candidates"][0]["file_path"] == "Backend/main.py"
    assert r["candidates"][0]["name"] == "submit"


def test_dependencies(client, tmp_path):
    (tmp_path / "main.py").write_text(
        "import helper as h\nfrom helper import lookup as find\ndef go():\n    return h.lookup()+find()\n"
    )
    (tmp_path / "helper.py").write_text("def lookup(): return 1")
    (tmp_path / "other.py").write_text("def lookup(): return 2")
    rid, _ = analyze(client, tmp_path)
    g = client.get(f"/api/graph/{rid}/dependencies").json()
    nodes = {n["id"]: n for n in g["nodes"]}
    calls = [l for l in g["links"] if l["kind"] == "calls"]
    assert calls and all(
        nodes[l["target"]]["path"] == "helper.py" and l["line"] == 4 for l in calls
    )
    assert {l["kind"] for l in g["links"]} == {"calls", "imports"}


def test_js_dependency_aliases(client, tmp_path):
    (tmp_path / "lib.js").write_text("export function read(){ return 1; }")
    (tmp_path / "ui.js").write_text(
        "import {read as load} from './lib.js';\nfunction show(){\n return load(); }"
    )
    (tmp_path / "data.js").write_text(
        "const db = require('./lib');\nfunction get(){ return db.read(); }"
    )
    rid, _ = analyze(client, tmp_path)
    result = client.get(f"/api/graph/{rid}/dependencies").json()
    assert {
        (l["detail"], l["line"]) for l in result["links"] if l["kind"] == "calls"
    } == {("load", 3), ("db.read", 2)}
