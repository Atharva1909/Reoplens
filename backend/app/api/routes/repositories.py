"""Repository management and snapshot browsing."""

import json
import re
import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from app.config import settings
from app.database import get_db
from app.schemas.repository import RepositoryImportRequest
from app.services.analysis import run_analysis, missing_artifacts

router = APIRouter(prefix="/repositories", tags=["repositories"])


@router.post("/import")
async def submit(
    request: RepositoryImportRequest,
    background_tasks: BackgroundTasks,
    force: bool = False,
    db=Depends(get_db),
):
    repo = str(uuid.uuid4())
    source = request.source.strip()
    url = None
    if request.source_type == "github":
        if (
            not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+/?", source)
            or "/." in source
        ):
            raise HTTPException(400, "Expected https://github.com/owner/repository")
        url = source.rstrip("/")
        path = Path(settings.repo_storage_path) / repo
        name = url.split("/")[-1].removesuffix(".git")
    else:
        path = Path(source).resolve()
        if (
            not source
            or not Path(source).is_absolute()
            or not path.is_dir()
            or path == path.parent
        ):
            raise HTTPException(400, "Choose an existing local project directory")
        name = path.name
    await db.execute(
        "INSERT INTO repositories(id,name,url,local_path) VALUES(?,?,?,?)",
        (repo, name, url, str(path)),
    )
    await db.execute(
        "INSERT INTO analysis_runs(id,repo_id) VALUES(?,?)", (uuid.uuid4().hex, repo)
    )
    await db.commit()
    background_tasks.add_task(run_analysis, repo, str(path), url, force)
    return dict(id=repo, name=name, status="pending", local_path=str(path), url=url)


@router.get("")
async def repositories(db=Depends(get_db)):
    return await db.execute_fetchall(
        "SELECT * FROM repositories WHERE status!='cached' ORDER BY rowid DESC"
    )


async def one(db, sql, *args):
    rows = await db.execute_fetchall(sql, args)
    if not rows:
        raise HTTPException(404, "No matching repository or snapshot")
    return dict(rows[0])


@router.get("/{repo}")
async def details(repo: str, db=Depends(get_db)):
    return await one(db, "SELECT * FROM repositories WHERE id=?", repo)


@router.get("/{repo}/status")
async def status(repo: str, db=Depends(get_db)):
    row = await one(
        db,
        "SELECT status,error_message AS error,stats_json FROM analysis_runs WHERE repo_id=? ORDER BY rowid DESC LIMIT 1",
        repo,
    )
    stats = json.loads(row.pop("stats_json") or "{}")
    if row["status"] == "completed":
        missing = await missing_artifacts(db, repo, stats)
        if missing:
            row.update(
                status="rebuild_required",
                error="This older or incomplete analysis is missing "
                + ", ".join(missing)
                + ". Reanalyze to create a new snapshot and keep the original.",
            )
    return dict(repo_id=repo, stats=stats, **row)


@router.get("/{repo}/files")
async def files(repo: str, db=Depends(get_db)):
    return await db.execute_fetchall(
        "SELECT id,relative_path,language,line_count FROM files WHERE repo_id=? ORDER BY relative_path",
        (repo,),
    )


@router.get("/{repo}/files/{fid}")
async def content(repo: str, fid: str, db=Depends(get_db)):
    return await one(
        db,
        "SELECT relative_path,content FROM files JOIN snapshots ON file_id=id WHERE repo_id=? AND id=?",
        repo,
        fid,
    )


@router.get("/{repo}/changes")
async def changes(repo: str, path: str = "", offset: int = 0, db=Depends(get_db)):
    return await db.execute_fetchall(
        "SELECT * FROM changes WHERE repo_id=? AND (?='' OR path=?) ORDER BY rowid LIMIT 100 OFFSET ?",
        (repo, path, path, max(0, offset)),
    )


@router.get("/{repo}/queries")
async def questions(repo: str, db=Depends(get_db)):
    return await db.execute_fetchall(
        "SELECT question,answer,created_at FROM queries WHERE repo_id=? ORDER BY rowid DESC LIMIT 30",
        (repo,),
    )
