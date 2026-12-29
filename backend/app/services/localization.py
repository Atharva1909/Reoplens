"""Rank observed locations separately from inferred dependencies."""

import asyncio
import re

from app.utils.git import blame, git


async def locate(db, repo, question, retriever):
    path = (
        await db.execute_fetchall(
            "SELECT local_path FROM repositories WHERE id=?", (repo,)
        )
    )[0][0]
    text = question.replace("\\", "/")
    matches = []
    rows = await db.execute_fetchall(
        "SELECT id,relative_path,line_count FROM files WHERE repo_id=?", (repo,)
    )
    # Match the longest path suffix. Only accept a bare filename if unique.
    from collections import Counter

    counts = Counter(f["relative_path"].split("/")[-1] for f in rows)
    for f in rows:
        rel = f["relative_path"]
        short = rel.split("/")[-1]
        names = [rel]
        if short != rel and counts[short] == 1:
            names.append(short)
        for name in names:
            pattern = (
                r"(?<![\w.-])"
                + re.escape(name)
                + r"""(?:["']?,?\s*(?:at\s+)?line\s*[:#]?\s*|:\s*|#L)(\d{1,9})"""
            )
            hits = list(re.finditer(pattern, text, re.IGNORECASE))
            for hit in hits:
                number = int(hit.group(1))
                if 1 <= number <= f["line_count"]:
                    matches.append((hit.start(), f, number))
            if hits:
                break
    candidates = {}
    for _, f, number in sorted(
        matches, key=lambda item: item[0], reverse='File "' in text
    )[:10]:
        rows = await db.execute_fetchall(
            """SELECT * FROM entities WHERE repo_id=? AND file_id=?
            AND start_line<=? AND end_line>=? ORDER BY end_line-start_line LIMIT 1""",
            (repo, f["id"], number, number),
        )
        e = (
            dict(rows[0])
            if rows
            else dict(
                id=f["id"], file_path=f["relative_path"], name="File", start_line=number
            )
        )
        candidates.setdefault(e["id"], dict(**e, reason="Stack frame", line=number))
    # Exact locations should still work when semantic search is unavailable.
    try:
        result = await retriever.retrieve(db, repo, question[:1600], 8, 2)
    except Exception:
        if not candidates:
            raise
        result = {
            "entities": [],
            "warning": "Additional search unavailable. Showing exact frames.",
        }
    for e in result["entities"]:
        candidates.setdefault(
            e["id"],
            dict(
                **e, reason="Search: " + ", ".join(e["sources"]), line=e["start_line"]
            ),
        )
    ranked = list(candidates.values())[:8]
    links = await retriever.expand(db, repo, [e["id"] for e in ranked[:3]], 2, {})
    for e in ranked:
        code = await db.execute_fetchall(
            """SELECT content FROM snapshots s JOIN files f ON f.id=s.file_id
                WHERE f.repo_id=? AND relative_path=?""",
            (repo, e["file_path"]),
        )
        if code:
            lines = code[0][0].splitlines()
            if 0 < e["line"] <= len(lines):
                e["source_line"] = lines[e["line"] - 1][:300]
        rows = await db.execute_fetchall(
            """SELECT * FROM changes WHERE repo_id=? AND path=?
            ORDER BY rowid LIMIT 4""",
            (repo, e["file_path"]),
        )
        e["changes"] = [dict(row) for row in rows]
        if rows and e["reason"] == "Stack frame":
            try:
                rev = rows[0]["revision"]
                content = await asyncio.to_thread(
                    git, path, "show", rev + ":" + e["file_path"]
                )
                snapshot = await db.execute_fetchall(
                    """SELECT content FROM snapshots s JOIN files f ON f.id=s.file_id
                    WHERE f.repo_id=? AND relative_path=?""",
                    (repo, e["file_path"]),
                )
                if snapshot and content.splitlines() == snapshot[0][0].splitlines():
                    e["line_commit"] = await asyncio.to_thread(
                        blame, path, rev, e["file_path"], e["line"]
                    )
                    e["line_author"] = (
                        await asyncio.to_thread(
                            git, path, "show", "-s", "--format=%an", e["line_commit"]
                        )
                    ).strip()
                else:
                    e["history_warning"] = (
                        "The source differs from the commit. Line attribution omitted."
                    )
            except Exception:
                e["history_warning"] = "Line attribution unavailable"
    return {
        "candidates": ranked,
        "warning": result.get("warning"),
        "relationships": links,
        "explanation": (
            f"Inspect {ranked[0]['name']} in {ranked[0]['file_path']} at line {ranked[0]['line']}. "
            f"The trace points to this location. Check its inputs and {len(links)} nearby relationships before attributing the failure to a change."
        )
        if matches
        else "No exact frame matched. These are search candidates, not verified causes.",
    }
