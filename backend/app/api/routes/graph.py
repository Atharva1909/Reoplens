import asyncio
from uuid import UUID

from app.database import get_db
from fastapi import Depends, APIRouter, HTTPException, Query

from app.graph.store import location, view

router = APIRouter(prefix="/graph", tags=["graph"])


@router.get("/{repo_id}")
async def graph(
    repo_id: UUID,
    db=Depends(get_db),
    center: str = "",
    depth: int = Query(3, ge=1, le=5),
    limit: int = Query(120, ge=2, le=500),
):
    repo = str(repo_id)
    if (
        not await db.execute_fetchall(
            "SELECT id FROM repositories WHERE id=? AND status=?", (repo, "analyzed")
        )
        or not location(repo).exists()
    ):
        raise HTTPException(404, "Graph unavailable. Reimport older repositories.")
    return await asyncio.to_thread(view, repo, center, depth, limit)


@router.get("/{repo_id}/dependencies")
async def dependencies(repo_id: UUID, db=Depends(get_db)):
    from app.graph.dependencies import project

    key = (str(repo_id),)
    files = await db.execute_fetchall(
        """SELECT f.id,relative_path,s.content FROM files f 
        JOIN snapshots s ON s.file_id=f.id JOIN repositories r ON r.id=f.repo_id
        WHERE f.repo_id=? AND r.status='analyzed' ORDER BY relative_path""",
        key,
    )
    if not files:
        raise HTTPException(404, "Reanalyze this repository to browse dependencies.")
    symbols = await db.execute_fetchall(
        """SELECT id,parent_id,name,type,file_path,start_line
        FROM entities WHERE repo_id=? AND type IN ('function','method','class','interface','record','enum')
        ORDER BY file_path,start_line""",
        key,
    )
    relations = await db.execute_fetchall(
        """SELECT r.*,e.start_line AS line FROM relationships r
        JOIN entities e ON e.id=r.source_entity_id AND e.repo_id=r.repo_id
        WHERE r.repo_id=? AND r.type IN ('IMPORTS','CALLS','INHERITS','REFERENCES')""",
        key,
    )
    return await asyncio.to_thread(project, files, symbols, relations)
