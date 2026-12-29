"""Read local history without executing project scripts."""

import os
import subprocess
from pathlib import Path
from app.config import settings


def git(path, *args, timeout=45, stdin=None):
    command = [
        "git",
        "-c",
        "core.hooksPath=" + os.devnull,
        "-c",
        "core.fsmonitor=false",
        "-c",
        "credential.interactive=false",
        "-c",
        "core.quotePath=false",
        *args,
    ]
    return subprocess.run(
        command,
        cwd=path,
        input=stdin,
        timeout=timeout,
        capture_output=True,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1"},
        check=True,
        encoding="utf8",
        errors="replace",
    ).stdout


def transfer(path, label, *args, stdin=None):
    timeout = settings.git_timeout_seconds
    try:
        git(path, *args, timeout=timeout, stdin=stdin)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"{label} timed out after {timeout} seconds. Retry on a stable connection "
            "or increase GIT_TIMEOUT_SECONDS and restart RepoLens."
        ) from exc
    except subprocess.CalledProcessError as exc:
        reason = (exc.stderr or "").lower()
        if "not found" in reason or "authentication" in reason:
            message = "Check the URL and public repository access."
        elif "resolve host" in reason or "connect" in reason:
            message = "Check the network connection to GitHub and retry."
        else:
            message = "Check Git installation, free disk space and repository access."
        raise RuntimeError(f"{label} failed. {message}") from exc


def clone_repository(url, dest):
    # Preserve the entire default branch history without downloading every blob.
    transfer(
        None,
        "Downloading commit history",
        "clone",
        "--single-branch",
        "--no-checkout",
        "--filter=blob:none",
        "--no-tags",
        "--",
        url,
        dest,
    )


def checkout_sources(dest):
    # Non-cone patterns let Git fetch source blobs in a single batch.
    def pattern(value):
        return "".join(
            f"[{c.lower()}{c.upper()}]" if c.isascii() and c.isalpha() else c
            for c in value
        )

    rules = ["*" + pattern(ext) for ext in settings.supported_extensions]
    rules.append(pattern("readme"))
    rules.extend("!**/" + pattern(d) + "/**" for d in settings.ignored_directories)
    rules.append("!**/.*/**")
    transfer(
        dest,
        "Selecting project files",
        "sparse-checkout",
        "set",
        "--no-cone",
        "--stdin",
        stdin="\n".join(rules) + "\n",
    )
    transfer(dest, "Downloading project files", "checkout", "--quiet", "HEAD")


def history(path):
    if not (Path(path) / ".git").exists():
        return []
    raw = git(
        path,
        "log",
        "-300",
        "--no-ext-diff",
        "--no-renames",
        "--diff-merges=first-parent",
        "--no-textconv",
        "--format=%x1e%H%x1f%an%x1f%aI%x1f%s",
        "--name-only",
        "-z",
    )
    ignored = {d.casefold() for d in settings.ignored_directories}
    rows = []
    for chunk in raw.split("\x1e")[1:]:
        header, *paths = chunk.split("\0")
        fields = header.split("\x1f", 3)
        if len(fields) == 4:
            rows.extend(
                (*fields, p.lstrip("\n"))
                for p in paths
                if p.strip()
                and ignored.isdisjoint(p.lstrip("\n").casefold().split("/")[:-1])
            )
    return rows


def blame(path, revision, file, line):
    return git(
        path, "blame", "--line-porcelain", "-L", f"{line},{line}", revision, "--", file
    ).split()[0]
