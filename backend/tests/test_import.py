import subprocess

import pytest

from app.config import settings
from app.utils import git as transport


def test_sparse_checkout_and_history(tmp_path):
    source = tmp_path / "source"
    source.mkdir()

    def run(*args):
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=test@example.invalid",
                "-c",
                "commit.gpgsign=false",
                *args,
            ],
            cwd=source,
            check=True,
        )

    run("init")
    run("config", "uploadpack.allowFilter", "true")
    for name in [
        "Backend/virtualenv/lib/module.py",
        "Backend/data.db",
        "Backend/main.py",
        "Frontend/src/App.jsx",
        "README.md",
    ]:
        f = source / name
        f.parent.mkdir(exist_ok=True, parents=True)
        f.write_text("sample")
    run("add", ".")
    run("commit", "-m", "Initial")
    (source / "Backend/main.py").write_text("value=2")
    run("add", ".")
    run("commit", "-m", "Update")
    dest = tmp_path / "checkout"
    transport.clone_repository(source.as_uri(), dest)
    transport.checkout_sources(dest)
    assert not (dest / "Backend/virtualenv").exists()
    assert not (dest / "Backend/data.db").exists()
    assert (dest / "Frontend/src/App.jsx").is_file()
    assert (dest / "Backend/main.py").read_text() == "value=2"
    rows = transport.history(dest)
    assert len({row[0] for row in rows}) == 2
    assert all("virtualenv" not in row[-1] for row in rows)


def test_transfer_error(monkeypatch):
    monkeypatch.setattr(settings, "git_timeout_seconds", 42)

    def fail(*args, **kwargs):
        assert kwargs["timeout"] == 42
        raise subprocess.TimeoutExpired(["git", "private-path"], 42)

    monkeypatch.setattr(transport, "git", fail)
    with pytest.raises(
        RuntimeError, match="Downloading commit history timed out after 42"
    ) as error:
        transport.clone_repository("url", "dest")
    assert "private-path" not in str(error.value)
