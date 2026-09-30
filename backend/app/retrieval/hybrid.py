"""Hybrid retrieval engine combining keyword, vector, and graph search."""

import aiosqlite
import logging

from app.retrieval.vector_store import VectorStore
from app.retrieval.keyword_search import KeywordSearch
from app.graph.builder import GraphQueryEngine, CodeGraphBuilder

logger = logging.getLogger(__name__)

class HybridRetrieval:
    """Combines different retrieval strategies for optimal context assembly."""
    
    def __init__(self, vector_store: VectorStore):
        self.vector_store = vector_store
        
    async def retrieve(
        self, 
        db: aiosqlite.Connection, 
        repo_id: str, 
        query: str, 
        max_results: int = 10,
        graph_depth: int = 1
    ) -> dict:
        """Execute hybrid search and expand context via graph."""
        
        candidates = {}  # id -> entity dict
        
        # 1. Vector Search
        if self.vector_store.available:
            vec_results = self.vector_store.search(repo_id, query, n_results=max_results)
            for res in vec_results:
                eid = res["id"]
                candidates[eid] = {
                    "id": eid,
                    "name": res["metadata"].get("name", ""),
                    "type": res["metadata"].get("type", ""),
                    "file_path": res["metadata"].get("file_path", ""),
                    "start_line": res["metadata"].get("start_line"),
                    "language": res["metadata"].get("language", ""),
                    "code_snippet": res["code_snippet"],
                    "score": res["score"] * 0.7  # Vector weight
                }
                
        # 2. Keyword Search
        kw_results = await KeywordSearch.search_entities(db, repo_id, query, limit=max_results)
        for res in kw_results:
            eid = res["id"]
            if eid in candidates:
                candidates[eid]["score"] += res["score"] * 0.3  # Combine scores
            else:
                res["score"] *= 0.8  # Pure keyword is slightly lower weighted
                candidates[eid] = res
                
        # Sort and take top N
        sorted_candidates = sorted(candidates.values(), key=lambda x: x["score"], reverse=True)[:max_results]
        
        # 3. Graph Expansion
        relationships = []
        if sorted_candidates and graph_depth > 0:
            # Reconstruct graph from DB
            cursor = await db.execute("SELECT source_entity_id, target_entity_id, type FROM relationships WHERE repo_id = ?", (repo_id,))
            edges = await cursor.fetchall()
            
            # Simple manual lookup since we only need 1-hop for the top entities
            # In a full deployment, we'd load into NetworkX, but this is faster for just looking up direct edges
            candidate_ids = {c["id"] for c in sorted_candidates}
            
            for edge in edges:
                src, tgt, rel_type = edge["source_entity_id"], edge["target_entity_id"], edge["type"]
                
                # Strip prefix for matching
                src_clean = src.replace("entity:", "")
                tgt_clean = tgt.replace("entity:", "")
                
                if src_clean in candidate_ids or tgt_clean in candidate_ids:
                    # Fetch names for the relationship display
                    src_cur = await db.execute("SELECT name, type FROM entities WHERE id = ?", (src_clean,))
                    src_row = await src_cur.fetchone()
                    tgt_cur = await db.execute("SELECT name, type FROM entities WHERE id = ?", (tgt_clean,))
                    tgt_row = await tgt_cur.fetchone()
                    
                    if src_row and tgt_row:
                        relationships.append({
                            "source_name": src_row["name"],
                            "source_type": src_row["type"],
                            "target_name": tgt_row["name"],
                            "target_type": tgt_row["type"],
                            "relationship": rel_type
                        })
                        
        # 4. Group by file
        files = {}
        for c in sorted_candidates:
            fp = c.get("file_path")
            if fp:
                if fp not in files:
                    files[fp] = {
                        "path": fp,
                        "language": c.get("language"),
                        "relevance_score": c["score"],
                        "matched_entities": [c["name"]]
                    }
                else:
                    files[fp]["relevance_score"] = max(files[fp]["relevance_score"], c["score"])
                    if c["name"] not in files[fp]["matched_entities"]:
                        files[fp]["matched_entities"].append(c["name"])

        return {
            "files": list(files.values()),
            "entities": sorted_candidates,
            "relationships": relationships
        }
