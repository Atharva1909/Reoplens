"""FastAPI application initialization."""

import logging
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import entities, graph, query, repositories
from app.config import settings
from app.database import init_db

# Basic logging setup
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    logger.info("Initializing RepoLens database at %s", settings.database_url)
    await init_db()
    import aiosqlite

    async with aiosqlite.connect(settings.database_url) as db:
        await db.execute("""UPDATE analysis_runs SET status='error',error_message='Interrupted. Restart analysis.'
            WHERE status NOT IN ('completed','error','cached')""")
        await db.execute("""UPDATE repositories SET status='error'
            WHERE status NOT IN ('analyzed','error','cached')""")
        await db.commit()
    logger.info("Database initialized successfully.")
    yield
    logger.info("Shutting down RepoLens backend.")


app = FastAPI(
    title="RepoLens API",
    description="AI-Powered Repository Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],  # For local development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(repositories.router, prefix="/api")
app.include_router(query.router, prefix="/api")
app.include_router(graph.router, prefix="/api")
app.include_router(entities.router, prefix="/api")


@app.get("/api/health")
async def health_check():
    """Basic health check endpoint."""
    return {"status": "ok", "version": "1.0.0"}


# Serve the compiled browser client when present. API routes take precedence.

ui = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if (ui / "index.html").is_file():
    app.mount("/", StaticFiles(directory=ui, html=True), name="frontend")
