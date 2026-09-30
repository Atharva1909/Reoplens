"""Graph construction and querying using NetworkX."""

import json
import logging
import networkx as nx
from typing import Any, Optional

from app.schemas.entity import EntityResponse
from app.schemas.graph import GraphDataResponse, GraphNodeResponse, GraphEdgeResponse
from app.parser.base import CodeEntity, CodeReference

logger = logging.getLogger(__name__)


class CodeGraphBuilder:
    """Builds and serializes repository-level code graphs."""

    def __init__(self, repo_id: str):
        self.repo_id = repo_id
        self.G = nx.DiGraph(repo_id=repo_id)
        # Store entity mapping to resolve references quickly
        self._entity_by_name_cache: dict[str, list[str]] = {}

    def add_file_node(self, file_id: str, path: str, language: str) -> None:
        """Add a file node to the graph."""
        node_id = f"file:{file_id}"
        self.G.add_node(
            node_id, 
            type="file", 
            name=path,
            file_path=path,
            language=language
        )
        self._entity_by_name_cache.setdefault(path, []).append(node_id)
        
        # Add directory hierarchy
        parts = path.split("/")
        current_dir = ""
        for i, part in enumerate(parts[:-1]):
            parent_dir = current_dir
            current_dir = f"{current_dir}/{part}" if current_dir else part
            dir_node_id = f"dir:{current_dir}"
            
            if not self.G.has_node(dir_node_id):
                self.G.add_node(dir_node_id, type="directory", name=part, file_path=current_dir)
            
            if parent_dir:
                self.G.add_edge(f"dir:{parent_dir}", dir_node_id, type="CONTAINS")
                
        if len(parts) > 1:
            self.G.add_edge(f"dir:{current_dir}", node_id, type="CONTAINS")

    def add_entity_nodes(self, entities: list[CodeEntity], file_id: str, file_path: str) -> None:
        """Add extracted code entities to the graph."""
        file_node_id = f"file:{file_id}"
        
        for entity in entities:
            node_id = f"entity:{entity.id}"
            self.G.add_node(
                node_id,
                type=entity.type,
                name=entity.name,
                file_path=file_path,
                language=entity.language,
                start_line=entity.start_line,
                end_line=entity.end_line,
                code_snippet=entity.code_snippet
            )
            
            # Map name for reference resolution (e.g. call target resolution)
            self._entity_by_name_cache.setdefault(entity.name, []).append(node_id)
            
            # Add containment edge
            if entity.parent_id:
                parent_node_id = f"entity:{entity.parent_id}"
                self.G.add_edge(parent_node_id, node_id, type="CONTAINS")
            else:
                self.G.add_edge(file_node_id, node_id, type="DEFINES")

    def resolve_and_add_references(self, references: list[CodeReference]) -> list[dict]:
        """Resolve references to actual node IDs and add edges."""
        resolved_edges = []
        for ref in references:
            source_id = f"entity:{ref.source_entity_id}"
            
            # Simple heuristic resolution based on exact name match
            target_ids = self._entity_by_name_cache.get(ref.target_name, [])
            
            if not target_ids:
                # Add an external/unresolved node
                target_id = f"external:{ref.target_name}"
                if not self.G.has_node(target_id):
                    self.G.add_node(target_id, type="external", name=ref.target_name)
            elif len(target_ids) == 1:
                target_id = target_ids[0]
            else:
                # Ambiguous resolution, pick the first for now (could be improved with scope analysis)
                target_id = target_ids[0]
                
            edge_type = ref.type.upper() # CALLS, IMPORTS, INHERITS
            self.G.add_edge(source_id, target_id, type=edge_type, confidence=ref.confidence)
            resolved_edges.append({
                "source_id": source_id.replace("entity:", ""),
                "target_id": target_id.replace("entity:", "").replace("external:", ""),
                "type": edge_type,
                "confidence": ref.confidence
            })
            
        return resolved_edges

    def get_graph_data(self) -> dict:
        """Export the graph as a dict for storage."""
        return nx.node_link_data(self.G)

    @classmethod
    def load_graph_data(cls, data: dict) -> nx.DiGraph:
        """Load a graph from serialized dict."""
        return nx.node_link_graph(data)


class GraphQueryEngine:
    """Querying mechanisms for the NetworkX repository graph."""
    
    def __init__(self, G: nx.DiGraph):
        self.G = G

    def get_ego_graph(self, center_node_id: str, radius: int = 1) -> nx.DiGraph:
        """Extract a k-hop neighborhood around a node (undirected traversal)."""
        if not self.G.has_node(center_node_id):
            return nx.DiGraph()
        return nx.ego_graph(self.G, center_node_id, radius=radius, undirected=True)
        
    def to_response_model(self, G_sub: nx.DiGraph, max_nodes: int = 200) -> GraphDataResponse:
        """Convert a NetworkX graph to the Pydantic response format."""
        nodes = []
        edges = []
        
        # Limit nodes if graph is too large
        nodes_to_process = list(G_sub.nodes(data=True))[:max_nodes]
        included_node_ids = {n for n, _ in nodes_to_process}
        
        for node_id, data in nodes_to_process:
            nodes.append(GraphNodeResponse(
                id=node_id,
                name=data.get("name", str(node_id)),
                type=data.get("type", "unknown"),
                file_path=data.get("file_path"),
                language=data.get("language"),
                start_line=data.get("start_line"),
                end_line=data.get("end_line"),
            ))
            
        for u, v, data in G_sub.edges(data=True):
            if u in included_node_ids and v in included_node_ids:
                edges.append(GraphEdgeResponse(
                    source=u,
                    target=v,
                    type=data.get("type", "RELATED"),
                    confidence=data.get("confidence", 1.0)
                ))
                
        return GraphDataResponse(
            nodes=nodes,
            edges=edges,
            total_nodes=len(nodes),
            total_edges=len(edges)
        )
