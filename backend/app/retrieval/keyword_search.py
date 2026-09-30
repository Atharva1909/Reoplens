"""Keyword and SQLite FTS based search."""

import aiosqlite
import logging

logger = logging.getLogger(__name__)

class KeywordSearch:
    """Basic SQL-based lexical search."""
    
    @staticmethod
    async def search_entities(db: aiosqlite.Connection, repo_id: str, query: str, limit: int = 10) -> list[dict]:
        """Search entities by name or type."""
        # Simple LIKE query for fallback
        # In a production system, this would be SQLite FTS5
        search_term = f"%{query}%"
        
        try:
            cursor = await db.execute(
                """
                SELECT id, name, type, file_path, start_line, end_line, language, code_snippet
                FROM entities 
                WHERE repo_id = ? AND (name LIKE ? OR type = ?)
                LIMIT ?
                """,
                (repo_id, search_term, query.lower(), limit)
            )
            rows = await cursor.fetchall()
            
            results = []
            for row in rows:
                results.append({
                    "id": row["id"],
                    "name": row["name"],
                    "type": row["type"],
                    "file_path": row["file_path"],
                    "start_line": row["start_line"],
                    "end_line": row["end_line"],
                    "language": row["language"],
                    "code_snippet": row["code_snippet"],
                    "score": 0.5  # Fixed base score for keyword matches
                })
            return results
        except Exception as e:
            logger.error("Keyword search failed: %s", e)
            return []
