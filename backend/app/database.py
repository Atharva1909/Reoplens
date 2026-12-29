"""SQLite database setup with aiosqlite."""

import aiosqlite

from app.config import settings

CREATE_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS repositories (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    url TEXT,
    local_path TEXT NOT NULL,
    status TEXT DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS snapshots (file_id TEXT PRIMARY KEY, content TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS versions (repo_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS changes (
    repo_id TEXT, revision TEXT, author TEXT, date TEXT, subject TEXT, path TEXT
);
CREATE INDEX IF NOT EXISTS changes_repo_path ON changes(repo_id,path);
CREATE TABLE IF NOT EXISTS files (
    id TEXT PRIMARY KEY,
    repo_id TEXT NOT NULL,
    path TEXT NOT NULL,
    relative_path TEXT NOT NULL,
    language TEXT,
    size INTEGER DEFAULT 0,
    line_count INTEGER DEFAULT 0,
    FOREIGN KEY (repo_id) REFERENCES repositories(id)
);

CREATE TABLE IF NOT EXISTS entities (
    id TEXT PRIMARY KEY,
    repo_id TEXT NOT NULL,
    file_id TEXT,
    name TEXT NOT NULL,
    type TEXT NOT NULL,
    start_line INTEGER,
    end_line INTEGER,
    code_snippet TEXT,
    parent_id TEXT,
    language TEXT,
    file_path TEXT,
    docstring TEXT,
    parameters TEXT,
    return_type TEXT,
    FOREIGN KEY (repo_id) REFERENCES repositories(id),
    FOREIGN KEY (file_id) REFERENCES files(id)
);

CREATE TABLE IF NOT EXISTS relationships (
    id TEXT PRIMARY KEY,
    repo_id TEXT NOT NULL,
    source_entity_id TEXT NOT NULL,
    target_entity_id TEXT NOT NULL,
    type TEXT NOT NULL,
    confidence REAL DEFAULT 1.0,
    FOREIGN KEY (repo_id) REFERENCES repositories(id)
);

CREATE TABLE IF NOT EXISTS analysis_runs (
    id TEXT PRIMARY KEY,
    repo_id TEXT NOT NULL,
    status TEXT DEFAULT 'pending',
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    stats_json TEXT,
    error_message TEXT,
    FOREIGN KEY (repo_id) REFERENCES repositories(id)
);

CREATE TABLE IF NOT EXISTS queries (
    id TEXT PRIMARY KEY,
    repo_id TEXT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT,
    context_json TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (repo_id) REFERENCES repositories(id)
);

CREATE INDEX IF NOT EXISTS idx_files_repo ON files(repo_id);
CREATE INDEX IF NOT EXISTS idx_entities_repo ON entities(repo_id);
CREATE INDEX IF NOT EXISTS idx_entities_file ON entities(file_id);
CREATE INDEX IF NOT EXISTS idx_entities_name ON entities(name);
CREATE INDEX IF NOT EXISTS idx_entities_type ON entities(type);
CREATE INDEX IF NOT EXISTS idx_relationships_repo ON relationships(repo_id);
CREATE INDEX IF NOT EXISTS idx_relationships_source ON relationships(source_entity_id);
CREATE INDEX IF NOT EXISTS idx_relationships_target ON relationships(target_entity_id);
CREATE INDEX IF NOT EXISTS idx_queries_repo ON queries(repo_id);
"""

FTS5_TABLE_SQL = """
CREATE VIRTUAL TABLE IF NOT EXISTS entities_fts USING fts5(
    entity_id UNINDEXED,
    repo_id UNINDEXED,
    name,
    code_snippet,
    file_path,
    docstring,
    tokenize='porter unicode61'
);
"""


async def init_db():
    """Initialize database and create tables."""
    async with aiosqlite.connect(settings.database_url) as db:
        await db.execute("PRAGMA journal_mode=WAL;")
        await db.execute("PRAGMA busy_timeout=5000;")
        await db.execute("PRAGMA foreign_keys=ON;")
        await db.executescript(CREATE_TABLES_SQL)
        await db.commit()

        # Migrate existing databases: add new columns if missing
        for col, col_type in [
            ("docstring", "TEXT"),
            ("parameters", "TEXT"),
            ("return_type", "TEXT"),
        ]:
            try:
                await db.execute(f"ALTER TABLE entities ADD COLUMN {col} {col_type}")
                await db.commit()
            except aiosqlite.OperationalError as exc:
                if "duplicate column" not in str(exc):
                    raise

        # Create FTS5 virtual table (separate step; may fail on minimal SQLite builds)
        try:
            await db.executescript(FTS5_TABLE_SQL)
            await db.execute("""INSERT INTO entities_fts
                SELECT id,repo_id,name,code_snippet,file_path,docstring FROM entities
                WHERE repo_id NOT IN (SELECT DISTINCT repo_id FROM entities_fts)""")
            await db.commit()
        except Exception as e:
            import logging

            logging.getLogger(__name__).warning("FTS5 not available: %s", e)


async def get_db():
    """Provide a request-scoped database connection."""
    async with aiosqlite.connect(settings.database_url) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA foreign_keys=ON;")
        yield db
