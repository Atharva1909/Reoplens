"""API routes for repository management."""

import os
import uuid
import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
import aiosqlite

from app.database import get_db
from app.config import settings
from app.schemas.repository import RepositoryImportRequest, RepositoryResponse, AnalysisStatusResponse
from app.services.analysis import AnalysisPipeline
from app.utils.git import clone_repository

router = APIRouter(prefix="/repositories", tags=["repositories"])
logger = logging.getLogger(__name__)

# Single global instance for background tasks
analysis_pipeline = AnalysisPipeline()


@router.post("/import", response_model=RepositoryResponse)
async def import_repository(
    request: RepositoryImportRequest,
    background_tasks: BackgroundTasks,
    db: aiosqlite.Connection = Depends(get_db)
):
    """Import a repository from a local path or GitHub URL."""
    repo_id = str(uuid.uuid4())
    
    # Handle GitHub URL or Local path
    if request.source_type == "github":
        local_path = os.path.join(settings.repo_storage_path, repo_id)
        try:
            # Note: in a real implementation we would do this async, but for simplicity:
            clone_repository(request.source, local_path)
            name = request.source.split("/")[-1].replace(".git", "")
            url = request.source
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to clone repository: {e}")
    else:
        # Local path
        local_path = os.path.abspath(request.source)
        if not os.path.exists(local_path):
            raise HTTPException(status_code=400, detail=f"Local path does not exist: {local_path}")
        name = os.path.basename(local_path)
        url = None

    # Save to database
    await db.execute(
        "INSERT INTO repositories (id, name, url, local_path, status) VALUES (?, ?, ?, ?, 'pending')",
        (repo_id, name, url, local_path)
    )
    
    # Create analysis run record
    await db.execute(
        "INSERT INTO analysis_runs (id, repo_id, status) VALUES (?, ?, 'pending')",
        (str(uuid.uuid4()), repo_id)
    )
    await db.commit()
    
    # Start analysis in background
    background_tasks.add_task(analysis_pipeline.run_analysis, db, repo_id, local_path)
    
    return RepositoryResponse(
        id=repo_id,
        name=name,
        url=url,
        local_path=local_path,
        status="pending"
    )

@router.get("", response_model=List[RepositoryResponse])
async def list_repositories(db: aiosqlite.Connection = Depends(get_db)):
    """List all imported repositories."""
    cursor = await db.execute("SELECT * FROM repositories ORDER BY created_at DESC")
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]

@router.get("/{repo_id}", response_model=RepositoryResponse)
async def get_repository(repo_id: str, db: aiosqlite.Connection = Depends(get_db)):
    """Get repository details."""
    cursor = await db.execute("SELECT * FROM repositories WHERE id = ?", (repo_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Repository not found")
    return dict(row)

@router.get("/{repo_id}/status")
async def get_analysis_status(repo_id: str, db: aiosqlite.Connection = Depends(get_db)):
    """Get current status of repository analysis."""
    cursor = await db.execute("SELECT * FROM analysis_runs WHERE repo_id = ? ORDER BY started_at DESC LIMIT 1", (repo_id,))
    row = await cursor.fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail="Analysis not found")
        
    return {
        "repo_id": repo_id,
        "status": row["status"],
        "error": row["error_message"]
    }
