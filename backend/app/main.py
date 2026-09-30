"""FastAPI application initialization."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.api.routes import repositories, query, graph, entities

# Basic logging setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    logger.info("Initializing RepoLens database at %s", settings.database_url)
    await init_db()
    logger.info("Database initialized successfully.")
    yield
    logger.info("Shutting down RepoLens backend.")

app = FastAPI(
    title="RepoLens API",
    description="AI-Powered Repository Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For local development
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
