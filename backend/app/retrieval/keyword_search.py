"""Keyword search with FTS5 full-text indexing and LIKE fallback."""

import logging

import aiosqlite

logger = logging.getLogger(__name__)


class KeywordSearch:
    """SQL-based lexical search with FTS5 support and LIKE fallback."""

    @staticmethod
    def _sanitize_fts_query(query: str) -> str:
        """Sanitize a query string for FTS5 MATCH.

        Wraps each token in double quotes to escape special FTS5
        operators, then joins them with OR for broad matching.
        """
        # Remove characters that break FTS5 syntax
        cleaned = (
            query.replace('"', "").replace("'", "").replace("(", "").replace(")", "")
        )
        tokens = cleaned.split()
        if not tokens:
            return ""
        # Each token wrapped in quotes; OR gives broad recall
        return " OR ".join(f'"{t}"' for t in tokens if len(t) >= 2)

    @staticmethod
    async def search_entities(
        db: aiosqlite.Connection,
        repo_id: str,
        query: str,
        limit: int = 10,
    ) -> list[dict]:
        """Search entities using FTS5 full-text index, with LIKE fallback."""

        # Try FTS5 first
        results = await KeywordSearch._search_fts5(db, repo_id, query, limit)
        if results is not None:
            return results

        # Fallback to LIKE
        return await KeywordSearch._search_like(db, repo_id, query, limit)

    @staticmethod
    async def _search_fts5(
        db: aiosqlite.Connection,
        repo_id: str,
        query: str,
        limit: int,
    ) -> list[dict] | None:
        """Attempt FTS5 search. Returns None if FTS5 is not available."""
        fts_query = KeywordSearch._sanitize_fts_query(query)
        if not fts_query:
            return None

        try:
            cursor = await db.execute(
                """
                SELECT e.id, e.name, e.type, e.file_path, e.start_line, e.end_line,
                       e.language, e.code_snippet, bm25(entities_fts) AS rank
                FROM entities_fts fts
                JOIN entities e ON fts.entity_id = e.id AND fts.repo_id = e.repo_id
                WHERE entities_fts MATCH ? AND fts.repo_id = ?
                ORDER BY rank
                LIMIT ?
                """,
                (fts_query, repo_id, limit),
            )
            rows = await cursor.fetchall()
        except Exception:
            # FTS5 table doesn't exist or query failed
            return None

        results = []
        for row in rows:
            # bm25() returns negative values; lower (more negative) is better
            bm25_score = abs(row["rank"])
            normalized_score = bm25_score / (1.0 + bm25_score)

            results.append(
                {
                    "id": row["id"],
                    "name": row["name"],
                    "type": row["type"],
                    "file_path": row["file_path"],
                    "start_line": row["start_line"],
                    "end_line": row["end_line"],
                    "language": row["language"],
                    "code_snippet": row["code_snippet"],
                    "score": normalized_score,
                }
            )
        return results

    @staticmethod
    async def _search_like(
        db: aiosqlite.Connection,
        repo_id: str,
        query: str,
        limit: int,
    ) -> list[dict]:
        """Fallback LIKE-based search when FTS5 is unavailable."""
        search_term = f"%{query}%"

        try:
            cursor = await db.execute(
                """
                SELECT id, name, type, file_path, start_line, end_line,
                       language, code_snippet
                FROM entities
                WHERE repo_id = ?
                  AND (name LIKE ? OR code_snippet LIKE ? OR file_path LIKE ?)
                LIMIT ?
                """,
                (repo_id, search_term, search_term, search_term, limit),
            )
            rows = await cursor.fetchall()

            results = []
            for row in rows:
                results.append(
                    {
                        "id": row["id"],
                        "name": row["name"],
                        "type": row["type"],
                        "file_path": row["file_path"],
                        "start_line": row["start_line"],
                        "end_line": row["end_line"],
                        "language": row["language"],
                        "code_snippet": row["code_snippet"],
                        "score": 0.5,  # Fixed base score for unranked LIKE matches
                    }
                )
            return results
        except Exception as e:
            logger.error("Keyword search failed: %s", e)
            return []
