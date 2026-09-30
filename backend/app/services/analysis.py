"""Analysis pipeline orchestrator."""

import json
import logging
import uuid
import datetime
from typing import Any
import aiosqlite

from app.config import settings
from app.services.scanner import RepositoryScanner
from app.parser.manager import ParserManager
from app.graph.builder import CodeGraphBuilder
from app.retrieval.vector_store import VectorStore

logger = logging.getLogger(__name__)


class AnalysisPipeline:
    """Orchestrates the entire repository analysis process."""

    def __init__(self):
        self.scanner = RepositoryScanner()
        self.parser_manager = ParserManager()
        self.vector_store = VectorStore()

    async def run_analysis(self, db: aiosqlite.Connection, repo_id: str, repo_path: str):
        """Run the complete analysis pipeline."""
        
        # 1. Update status
        await db.execute("UPDATE analysis_runs SET status = 'scanning' WHERE repo_id = ?", (repo_id,))
        await db.commit()

        try:
            # Stage 1: Scanning
            logger.info("Starting scan for %s", repo_path)
            scan_result = self.scanner.scan(repo_path)
            
            # Save files to DB
            for f in scan_result.files:
                file_id = str(uuid.uuid4())
                await db.execute(
                    """INSERT INTO files (id, repo_id, path, relative_path, language, size, line_count)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (file_id, repo_id, f.path, f.relative_path, f.language, f.size, f.line_count)
                )
            await db.commit()
            
            # Update status
            await db.execute("UPDATE analysis_runs SET status = 'parsing' WHERE repo_id = ?", (repo_id,))
            await db.commit()

            # Stage 2 & 3: Parsing and Entity Extraction
            logger.info("Starting parsing for %s", repo_path)
            
            cursor = await db.execute("SELECT id, relative_path FROM files WHERE repo_id = ?", (repo_id,))
            files = await cursor.fetchall()
            
            all_entities = []
            graph_builder = CodeGraphBuilder(repo_id)
            
            for f in files:
                file_id, rel_path = f["id"], f["relative_path"]
                
                # Add file to graph
                graph_builder.add_file_node(file_id, rel_path, "unknown")
                
                parse_result = self.parser_manager.parse_file(rel_path, repo_path)
                if parse_result.success:
                    # Update file language
                    await db.execute("UPDATE files SET language = ? WHERE id = ?", (parse_result.language, file_id))
                    
                    # Save entities
                    for ent in parse_result.entities:
                        # Only store reasonably sized snippets in DB
                        snippet = ent.code_snippet
                        if len(snippet) > 5000:
                            snippet = snippet[:5000] + "... [truncated]"
                            
                        await db.execute(
                            """INSERT INTO entities (id, repo_id, file_id, name, type, start_line, end_line, code_snippet, parent_id, language, file_path)
                               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                            (ent.id, repo_id, file_id, ent.name, ent.type, ent.start_line, ent.end_line, snippet, ent.parent_id, parse_result.language, rel_path)
                        )
                        all_entities.append(ent)
                        
                    # Add to graph builder
                    graph_builder.add_entity_nodes(parse_result.entities, file_id, rel_path)
                    
                    # Handle references (calls, imports)
                    resolved_edges = graph_builder.resolve_and_add_references(parse_result.references)
                    for edge in resolved_edges:
                        await db.execute(
                            """INSERT INTO relationships (id, repo_id, source_entity_id, target_entity_id, type, confidence)
                               VALUES (?, ?, ?, ?, ?, ?)""",
                            (str(uuid.uuid4()), repo_id, edge["source_id"], edge["target_id"], edge["type"], edge["confidence"])
                        )
                        
            await db.commit()

            # Stage 4: Indexing
            await db.execute("UPDATE analysis_runs SET status = 'indexing' WHERE repo_id = ?", (repo_id,))
            await db.commit()
            
            # Format entities for vector store
            indexable_entities = []
            for ent in all_entities:
                indexable_entities.append({
                    "id": ent.id,
                    "name": ent.name,
                    "type": ent.type,
                    "file_path": getattr(ent, "file_path", ""),
                    "language": getattr(ent, "language", ""),
                    "start_line": ent.start_line,
                    "code_snippet": ent.code_snippet
                })
                
            self.vector_store.index_entities(repo_id, indexable_entities)
            
            # Calculate final stats
            cursor = await db.execute("SELECT COUNT(*) FROM files WHERE repo_id = ?", (repo_id,))
            files_count = (await cursor.fetchone())[0]
            
            cursor = await db.execute("SELECT COUNT(*) FROM entities WHERE repo_id = ?", (repo_id,))
            entities_count = (await cursor.fetchone())[0]
            
            cursor = await db.execute("SELECT COUNT(*) FROM relationships WHERE repo_id = ?", (repo_id,))
            rels_count = (await cursor.fetchone())[0]
            
            # Entity types breakdown
            cursor = await db.execute("SELECT type, COUNT(*) FROM entities WHERE repo_id = ? GROUP BY type", (repo_id,))
            type_counts = dict(await cursor.fetchall())
            
            stats = {
                "total_files": scan_result.total_files_found,
                "supported_files": files_count,
                "total_entities": entities_count,
                "total_relationships": rels_count,
                "classes": type_counts.get("class", 0),
                "functions": type_counts.get("function", 0),
                "methods": type_counts.get("method", 0),
                "imports": type_counts.get("import", 0),
                "variables": type_counts.get("variable", 0),
                "languages": scan_result.language_distribution,
                "parser_errors": len([r for r in scan_result.scan_errors])
            }
            
            # Stage 5: Complete
            now = datetime.datetime.utcnow().isoformat()
            await db.execute(
                "UPDATE analysis_runs SET status = 'completed', completed_at = ?, stats_json = ? WHERE repo_id = ?",
                (now, json.dumps(stats), repo_id)
            )
            await db.execute("UPDATE repositories SET status = 'analyzed', updated_at = ? WHERE id = ?", (now, repo_id))
            await db.commit()
            
            logger.info("Analysis completed for repo %s", repo_id)
            
        except Exception as e:
            logger.error("Analysis failed for repo %s: %s", repo_id, e, exc_info=True)
            await db.execute(
                "UPDATE analysis_runs SET status = 'error', error_message = ? WHERE repo_id = ?",
                (str(e), repo_id)
            )
            await db.execute("UPDATE repositories SET status = 'error' WHERE id = ?", (repo_id,))
            await db.commit()
