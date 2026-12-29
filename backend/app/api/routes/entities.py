"""API routes for entities."""

import logging
from typing import List, Optional

import aiosqlite
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_db
from app.schemas.entity import EntityDetailResponse, EntityResponse

router = APIRouter(prefix="/entities", tags=["entities"])
logger = logging.getLogger(__name__)


@router.get("/{repo_id}", response_model=List[EntityResponse])
async def list_entities(
    repo_id: str,
    type: Optional[str] = None,
    file_id: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
    db: aiosqlite.Connection = Depends(get_db),
):
    """List code entities for a repository with optional filtering."""
    query = "SELECT * FROM entities WHERE repo_id = ?"
    params = [repo_id]

    if type:
        query += " AND type = ?"
        params.append(type)

    if file_id:
        query += " AND file_id = ?"
        params.append(file_id)
    if search:
        query += " AND name LIKE ?"
        params.append(f"%{search}%")

    query += " LIMIT ?"
    params.append(limit)

    cursor = await db.execute(query, params)
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]


@router.get("/{repo_id}/{entity_id}", response_model=EntityDetailResponse)
async def get_entity_detail(
    repo_id: str, entity_id: str, db: aiosqlite.Connection = Depends(get_db)
):
    """Get detailed information about a specific code entity including relationships."""

    # 1. Get main entity
    cursor = await db.execute(
        "SELECT * FROM entities WHERE repo_id = ? AND id = ?", (repo_id, entity_id)
    )
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Entity not found")

    entity = dict(row)

    # 2. Get parent if exists
    parent = None
    if entity.get("parent_id"):
        cursor = await db.execute(
            "SELECT * FROM entities WHERE repo_id = ? AND id = ?",
            (repo_id, entity["parent_id"]),
        )
        parent_row = await cursor.fetchone()
        if parent_row:
            parent = dict(parent_row)

    # 3. Get children (e.g. methods of a class)
    cursor = await db.execute(
        "SELECT * FROM entities WHERE repo_id = ? AND parent_id = ?",
        (repo_id, entity_id),
    )
    children_rows = await cursor.fetchall()
    children = [dict(r) for r in children_rows]

    # 4. Get callers (who calls this entity)
    cursor = await db.execute(
        """SELECT e.* FROM entities e 
           JOIN relationships r ON e.id = r.source_entity_id 
           WHERE e.repo_id=r.repo_id AND r.repo_id = ? AND r.target_entity_id = ? AND r.type = 'CALLS'""",
        (repo_id, entity_id),
    )
    callers = [dict(r) for r in await cursor.fetchall()]

    # 5. Get callees (who this entity calls)
    cursor = await db.execute(
        """SELECT e.* FROM entities e 
           JOIN relationships r ON e.id = r.target_entity_id 
           WHERE e.repo_id=r.repo_id AND r.repo_id = ? AND r.source_entity_id = ? AND r.type = 'CALLS'""",
        (repo_id, entity_id),
    )
    callees = [dict(r) for r in await cursor.fetchall()]

    # 6. Related files
    related_files = []
    if entity.get("file_path"):
        related_files.append(entity["file_path"])

    return EntityDetailResponse(
        entity=entity,
        parent=parent,
        children=children,
        callers=callers,
        callees=callees,
        related_files=related_files,
    )
