"""Hybrid retrieval engine combining keyword, vector, and graph search with RRF scoring."""

import logging
import time
from typing import Any

import aiosqlite

from app.retrieval.keyword_search import KeywordSearch
from app.retrieval.vector_store import VectorStore

logger = logging.getLogger(__name__)


class HybridRetrieval:
    """Combines vector search, keyword search, and graph expansion
    using Reciprocal Rank Fusion (RRF) for optimal context assembly."""

    def __init__(self, vector_store: VectorStore):
        self.vector_store = vector_store

    async def retrieve(
        self,
        db: aiosqlite.Connection,
        repo_id: str,
        query: str,
        max_results: int = 10,
        graph_depth: int = 1,
    ) -> dict[str, Any]:
        """Execute hybrid retrieval and return ranked context with metadata."""

        t_start = time.perf_counter()

        import asyncio

        vec_results = []
        if self.vector_store.available:
            vec_results = await asyncio.to_thread(
                self.vector_store.search, repo_id, query, max_results * 2
            )
        kw_results = await KeywordSearch.search_entities(
            db, repo_id, query, limit=max_results * 2
        )
        candidates = self._rrf_merge(vec_results, kw_results, k=60)
        for rank, hit in enumerate(vec_results):
            if hit["id"].startswith("file_summary:"):
                rows = await db.execute_fetchall(
                    """SELECT id FROM entities WHERE repo_id=? AND file_id=?
                    ORDER BY type='import',start_line LIMIT 3""",
                    (repo_id, hit["id"].split(":", 1)[1]),
                )
                for row in rows:
                    self.boost(candidates, row["id"], "summary", 0.35 / (61 + rank))
        for hit in kw_results:
            if hit["type"] != "import" and hit["name"].casefold() in query.casefold():
                self.boost(candidates, hit["id"], "symbol", 0.03)
        seeds = sorted(candidates, key=lambda key: -candidates[key]["score"])[
            :max_results
        ]
        relationships = await self.expand(db, repo_id, seeds, graph_depth, candidates)
        ranked = sorted(candidates.values(), key=lambda c: -c["score"])[:max_results]
        enriched = []
        if ranked:
            marks = ",".join("?" for _ in ranked)
            rows = await db.execute_fetchall(
                f"SELECT * FROM entities WHERE repo_id=? AND id IN ({marks})",
                [repo_id] + [c["id"] for c in ranked],
            )
            indexed = {r["id"]: dict(r) for r in rows}
            enriched = [{**c, **indexed[c["id"]]} for c in ranked if c["id"] in indexed]
        files = self._group_by_file(enriched)

        t_end = time.perf_counter()

        return {
            "files": files,
            "entities": enriched,
            "relationships": relationships,
            "retrieval_metadata": {
                "retrieval_time_ms": round((t_end - t_start) * 1000, 1),
                "vector_results_count": len(vec_results),
                "keyword_results_count": len(kw_results),
                "fused_candidates_count": len(candidates),
                "final_results_count": len(enriched),
            },
        }

    def _rrf_merge(
        self,
        vec_results: list[dict],
        kw_results: list[dict],
        k: int = 60,
    ) -> dict[str, dict]:
        """Merge results from multiple retrievers using Reciprocal Rank Fusion.

        RRF score = Σ 1/(k + rank_i) for each retriever where the document appears.
        This is more robust than weighted score combination because it is
        invariant to the scale of individual retriever scores.
        """
        candidates: dict[str, dict] = {}

        # Vector results (ranked by semantic similarity)
        for rank, res in enumerate(vec_results):
            eid = res["id"]
            # Skip file summaries from candidate entities
            if eid.startswith("file_summary:"):
                continue
            rrf_score = 1.0 / (k + rank + 1)
            if eid not in candidates:
                candidates[eid] = {
                    "id": eid,
                    "name": res["metadata"].get("name", ""),
                    "type": res["metadata"].get("type", ""),
                    "file_path": res["metadata"].get("file_path", ""),
                    "start_line": res["metadata"].get("start_line"),
                    "language": res["metadata"].get("language", ""),
                    "code_snippet": res.get("code_snippet", ""),
                    "score": rrf_score,
                    "sources": ["vector"],
                }
            else:
                candidates[eid]["score"] += rrf_score
                if "vector" not in candidates[eid]["sources"]:
                    candidates[eid]["sources"].append("vector")

        # Keyword results (ranked by BM25 or LIKE relevance)
        for rank, res in enumerate(kw_results):
            eid = res["id"]
            rrf_score = 1.0 / (k + rank + 1)
            if eid not in candidates:
                candidates[eid] = {
                    "id": eid,
                    "name": res.get("name", ""),
                    "type": res.get("type", ""),
                    "file_path": res.get("file_path", ""),
                    "start_line": res.get("start_line"),
                    "language": res.get("language", ""),
                    "code_snippet": res.get("code_snippet", ""),
                    "score": rrf_score,
                    "sources": ["keyword"],
                }
            else:
                candidates[eid]["score"] += rrf_score
                if "keyword" not in candidates[eid]["sources"]:
                    candidates[eid]["sources"].append("keyword")

        return candidates

    @staticmethod
    def boost(candidates, uid, source, score):
        c = candidates.setdefault(uid, dict(id=uid, score=0.0, sources=[]))
        if source not in c["sources"]:
            c["sources"].append(source)
            c["score"] += score

    async def expand(self, db, repo, frontier, depth, candidates):
        seen, links = set(), {}
        for hop in range(depth):
            if not frontier:
                break
            seen.update(frontier)
            marks = ",".join("?" for _ in frontier)
            rows = await db.execute_fetchall(
                f"""
                SELECT a.id AS src,b.id AS dst,a.name AS source_name,b.name AS target_name,
                       a.type AS source_type,b.type AS target_type,r.type AS relationship,r.confidence,
                       a.file_path AS source_path,b.file_path AS target_path
                FROM relationships r JOIN entities a ON r.source_entity_id=a.id AND a.repo_id=r.repo_id
                JOIN entities b ON r.target_entity_id=b.id AND b.repo_id=r.repo_id
                WHERE r.repo_id=? AND (a.id IN ({marks}) OR b.id IN ({marks}))
                ORDER BY r.confidence DESC,r.type LIMIT 100""",
                [repo, *frontier, *frontier],
            )
            next_ids = set()
            for row in rows:
                links[row["src"], row["dst"], row["relationship"]] = dict(row)
                for uid in (row["src"], row["dst"]):
                    if uid not in seen:
                        next_ids.add(uid)
                        self.boost(
                            candidates,
                            uid,
                            "graph",
                            0.012 * row["confidence"] / (1 + hop),
                        )
            frontier = sorted(next_ids)[:50]
        return list(links.values())

    def _group_by_file(self, entities: list[dict]) -> list[dict]:
        """Group retrieved entities by their source file."""
        files: dict[str, dict] = {}
        for e in entities:
            fp = e.get("file_path")
            if not fp:
                continue
            if fp not in files:
                files[fp] = {
                    "path": fp,
                    "language": e.get("language"),
                    "relevance_score": e["score"],
                    "matched_entities": [e["name"]],
                }
            else:
                files[fp]["relevance_score"] = max(
                    files[fp]["relevance_score"], e["score"]
                )
                if e["name"] not in files[fp]["matched_entities"]:
                    files[fp]["matched_entities"].append(e["name"])

        return sorted(files.values(), key=lambda f: f["relevance_score"], reverse=True)
