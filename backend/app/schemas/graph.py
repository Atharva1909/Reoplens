"""Pydantic schemas for graph operations."""

from typing import Any, Optional

from pydantic import BaseModel


class GraphNodeResponse(BaseModel):
    """A node in the repository code graph."""

    id: str
    name: str
    type: str
    file_path: Optional[str] = None
    language: Optional[str] = None
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    code_snippet: Optional[str] = None
    metadata: dict[str, Any] = {}


class GraphEdgeResponse(BaseModel):
    """An edge in the repository code graph."""

    source: str
    target: str
    type: str
    confidence: float = 1.0


class GraphDataResponse(BaseModel):
    """Complete graph data for visualization."""

    nodes: list[GraphNodeResponse] = []
    edges: list[GraphEdgeResponse] = []
    total_nodes: int = 0
    total_edges: int = 0


class GraphFilterRequest(BaseModel):
    """Filters for graph queries."""

    node_types: Optional[list[str]] = None
    edge_types: Optional[list[str]] = None
    search: Optional[str] = None
    center_entity_id: Optional[str] = None
    depth: int = 1
    max_nodes: int = 200
