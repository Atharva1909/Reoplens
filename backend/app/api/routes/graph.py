"""API routes for graph visualization."""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
import aiosqlite

from app.database import get_db
from app.schemas.graph import GraphDataResponse, GraphNodeResponse, GraphEdgeResponse

router = APIRouter(prefix="/graph", tags=["graph"])
logger = logging.getLogger(__name__)

@router.get("/{repo_id}", response_model=GraphDataResponse)
async def get_repo_graph(
    repo_id: str,
    max_nodes: int = Query(200, ge=10, le=1000),
    db: aiosqlite.Connection = Depends(get_db)
):
    """Get graph data for a repository."""
    
    # Check if repo exists
    cursor = await db.execute("SELECT status FROM repositories WHERE id = ?", (repo_id,))
    if not await cursor.fetchone():
        raise HTTPException(status_code=404, detail="Repository not found")

    # Fetch nodes (entities + files)
    # For a real scalable app we'd filter this heavily; for now we limit to max_nodes
    cursor = await db.execute(
        """SELECT id, name, type, file_path, language, start_line, end_line 
           FROM entities WHERE repo_id = ? LIMIT ?""", 
        (repo_id, max_nodes)
    )
    entity_rows = await cursor.fetchall()
    
    nodes = []
    node_ids = set()
    
    for row in entity_rows:
        node_id = f"entity:{row['id']}"
        node_ids.add(node_id)
        nodes.append(GraphNodeResponse(
            id=node_id,
            name=row["name"],
            type=row["type"],
            file_path=row["file_path"],
            language=row["language"],
            start_line=row["start_line"],
            end_line=row["end_line"]
        ))
        
    # Add files as nodes if they aren't too many
    cursor = await db.execute(
        "SELECT id, relative_path, language FROM files WHERE repo_id = ? LIMIT ?",
        (repo_id, max_nodes)
    )
    file_rows = await cursor.fetchall()
    for row in file_rows:
        node_id = f"file:{row['id']}"
        node_ids.add(node_id)
        nodes.append(GraphNodeResponse(
            id=node_id,
            name=row["relative_path"],
            type="file",
            file_path=row["relative_path"],
            language=row["language"]
        ))

    # Fetch edges (relationships)
    edges = []
    cursor = await db.execute(
        "SELECT source_entity_id, target_entity_id, type, confidence FROM relationships WHERE repo_id = ?", 
        (repo_id,)
    )
    rel_rows = await cursor.fetchall()
    
    for row in rel_rows:
        src = f"entity:{row['source_entity_id']}"
        tgt = f"entity:{row['target_entity_id']}"
        # Also need to map file containment (file -> entity)
        
        # Only include edges where both nodes exist in our limited subset
        if src in node_ids and tgt in node_ids:
            edges.append(GraphEdgeResponse(
                source=src,
                target=tgt,
                type=row["type"],
                confidence=row["confidence"]
            ))
            
    # Add Defines edges (file -> entity) for root entities
    cursor = await db.execute(
        "SELECT id, file_id FROM entities WHERE repo_id = ? AND parent_id IS NULL",
        (repo_id,)
    )
    root_rows = await cursor.fetchall()
    for row in root_rows:
        src = f"file:{row['file_id']}"
        tgt = f"entity:{row['id']}"
        if src in node_ids and tgt in node_ids:
            edges.append(GraphEdgeResponse(
                source=src, target=tgt, type="DEFINES"
            ))

    return GraphDataResponse(
        nodes=nodes,
        edges=edges,
        total_nodes=len(nodes),
        total_edges=len(edges)
    )
