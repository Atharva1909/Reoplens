"""Snapshot each input once. Build indexes against the same source bytes."""

import asyncio
import hashlib
import json
import logging
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

import aiosqlite

from app.config import settings
from app.graph import builder, store
from app.parser.manager import ParserManager
from app.retrieval.vector_store import VectorStore
from app.services.scanner import RepositoryScanner
from app.utils.git import clone_repository, checkout_sources, history

log = logging.getLogger(__name__)


def snapshot(path):
    scan = RepositoryScanner().scan(path)
    contents = {}
    for f in scan.files:
        try:
            p = Path(f.path)
            if p.is_symlink() or not p.resolve().is_relative_to(Path(path).resolve()):
                raise ValueError("Outside repository")
            with p.open("rb") as source:
                raw = source.read(settings.max_file_size + 1)
            utf16 = raw.startswith((b"\xff\xfe", b"\xfe\xff"))
            if len(raw) > settings.max_file_size or (not utf16 and b"\0" in raw):
                raise ValueError("Oversized or binary")
            contents[f.relative_path] = raw.decode(
                "utf16" if utf16 else "utf8", "replace"
            )
        except Exception as exc:
            scan.scan_errors.append(f"{f.relative_path}: {exc}")
    if not contents:
        raise ValueError("No readable supported files found")
    try:
        changes = history(path)
    except Exception as exc:
        scan.scan_errors.append("Git history unavailable: " + str(exc))
        changes = []
    digest = hashlib.sha256()
    for name in sorted(contents):
        digest.update((name + "\0" + contents[name] + "\0").encode())
    digest.update(json.dumps(changes).encode())
    return scan, contents, changes, digest.hexdigest()


def parse(scan, contents):
    manager = ParserManager()
    results = []
    for f in scan.files:
        if f.relative_path not in contents:
            continue
        try:
            parser = manager.get_parser(
                "documentation" if f.language == "documentation" else f.extension
            )
            result = parser.parse(f.relative_path, contents[f.relative_path])
            scan.scan_errors.extend(
                f.relative_path + ": " + msg for msg in result.errors
            )
            if result.success:
                builder.scope(result)
                results.append(result)
        except Exception as exc:
            scan.scan_errors.append(f"{f.relative_path}: {exc}")
    if not results:
        raise ValueError("Parsing failed: " + str(scan.scan_errors[:3]))
    return results


def vectors(repo, entities, files):
    vector = VectorStore()
    grouped = defaultdict(list)
    for e in entities:
        grouped[e.file_path].append(asdict(e))
    summaries = [
        dict(
            file_id=files[p],
            file_path=p,
            language=rows[0]["language"],
            summary_text=vector.build_file_summary(p, rows[0]["language"], rows),
        )
        for p, rows in grouped.items()
    ]
    return vector.index_entities(
        repo, [asdict(e) for e in entities]
    ) and vector.index_file_summaries(repo, summaries)


async def missing_artifacts(db, repo, stats):
    """Validate persisted artifacts before presenting or reusing a completed run."""
    counts = await db.execute_fetchall(
        """SELECT COUNT(*), COUNT(s.file_id),
            (SELECT COUNT(DISTINCT revision) FROM changes WHERE repo_id=?)
            FROM files f LEFT JOIN snapshots s ON s.file_id=f.id WHERE f.repo_id=?""",
        (repo, repo),
    )
    files, snapshots, commits = counts[0]
    missing = []
    graph = store.location(repo)
    if not graph.is_file() or not graph.stat().st_size:
        missing.append("knowledge graph")
    if not files or files != snapshots or files != stats.get("supported_files"):
        missing.append("source snapshots")
    if stats.get("commits") != commits:
        missing.append("Git index")
    return missing


async def run_analysis(repo, path, url=None, force=False):
    async with aiosqlite.connect(settings.database_url, timeout=30) as db:
        await db.execute("PRAGMA foreign_keys=ON")

        async def stage(name, stats=None, error=None):
            final = name in ("completed", "error")
            await db.execute(
                """UPDATE analysis_runs SET status=?,stats_json=?,error_message=?,
                completed_at=CASE WHEN ? THEN CURRENT_TIMESTAMP END WHERE repo_id=?""",
                (name, json.dumps(stats or {}), error, final, repo),
            )
            await db.execute(
                "UPDATE repositories SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                ("analyzed" if name == "completed" else name, repo),
            )
            await db.commit()

        try:
            if url:
                await stage("cloning")
                await asyncio.to_thread(clone_repository, url, path)
                await stage("downloading_sources")
                await asyncio.to_thread(checkout_sources, path)
            await stage("scanning")
            scan, contents, changes, fingerprint = await asyncio.to_thread(
                snapshot, path
            )
            if not force and not scan.scan_errors:
                cached = await db.execute_fetchall(
                    """SELECT v.repo_id, a.stats_json FROM versions v JOIN repositories r ON r.id=v.repo_id JOIN analysis_runs a ON a.repo_id=v.repo_id
                    WHERE v.fingerprint=? AND COALESCE(r.url,r.local_path)=? AND r.status='analyzed'""",
                    (fingerprint, url or path),
                )
                if cached and not await missing_artifacts(
                    db, cached[0][0], json.loads(cached[0][1] or "{}")
                ):
                    await stage("cached", {"reuse": cached[0][0]})
                    return
            await stage("parsing")
            results = await asyncio.to_thread(parse, scan, contents)
            entities = [e for r in results for e in r.entities]
            files = {p: uuid4().hex for p in contents}
            await stage("resolving")
            edges = await asyncio.to_thread(builder.resolve, results)
            await stage("graph")
            await asyncio.to_thread(store.write, repo, files, entities, edges)
            await stage("indexing")
            warnings = scan.scan_errors
            if entities:
                try:
                    if not await asyncio.to_thread(vectors, repo, entities, files):
                        warnings.append("Semantic index incomplete")
                except Exception as exc:
                    warnings.append("Vector indexing unavailable: " + str(exc))
            else:
                warnings.append("No named symbols found")
            await db.executemany(
                "INSERT INTO files VALUES(?,?,?,?,?,?,?)",
                [
                    (
                        files[f.relative_path],
                        repo,
                        f.path,
                        f.relative_path,
                        f.language,
                        f.size,
                        f.line_count,
                    )
                    for f in scan.files
                    if f.relative_path in files
                ],
            )
            await db.executemany(
                "INSERT INTO snapshots VALUES(?,?)",
                [(fid, contents[p]) for p, fid in files.items()],
            )
            await db.executemany(
                """INSERT INTO entities(id,repo_id,file_id,name,type,start_line,end_line,code_snippet,
                parent_id,language,file_path,docstring,parameters,return_type) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                [
                    (
                        e.id,
                        repo,
                        files[e.file_path],
                        e.name,
                        e.type,
                        e.start_line,
                        e.end_line,
                        e.code_snippet[:5000],
                        e.parent_id,
                        e.language,
                        e.file_path,
                        e.docstring,
                        e.parameters,
                        e.return_type,
                    )
                    for e in entities
                ],
            )
            await db.executemany(
                "INSERT INTO relationships VALUES(?,?,?,?,?,?)",
                [(uuid4().hex, repo, *edge) for edge in edges],
            )
            await db.executemany(
                "INSERT INTO changes VALUES(?,?,?,?,?,?)",
                [(repo, *row) for row in changes],
            )
            try:
                await db.executemany(
                    "INSERT INTO entities_fts VALUES(?,?,?,?,?,?)",
                    [
                        (
                            e.id,
                            repo,
                            e.name,
                            e.code_snippet[:3000],
                            e.file_path,
                            e.docstring or "",
                        )
                        for e in entities
                    ],
                )
            except aiosqlite.OperationalError as exc:
                warnings.append("FTS unavailable: " + str(exc))
            if not warnings and not scan.skipped_large_files:
                await db.execute(
                    "INSERT INTO versions VALUES(?,?)", (repo, fingerprint)
                )
            await stage(
                "completed",
                dict(
                    total_files=scan.total_files_found,
                    supported_files=len(files),
                    total_entities=len(entities),
                    total_relationships=len(edges),
                    languages=scan.language_distribution,
                    commits=len({c[0] for c in changes}),
                    warnings=warnings,
                    skipped_large=scan.skipped_large_files,
                ),
            )
        except Exception as exc:
            log.exception("Analysis failed")
            await db.rollback()
            await stage("error", error=str(exc))
