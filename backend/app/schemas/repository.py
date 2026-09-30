"""Pydantic schemas for repository operations."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class RepositoryImportRequest(BaseModel):
    """Request to import a repository."""
    source: str = Field(..., description="Local path or GitHub URL")
    source_type: str = Field(..., pattern="^(local|github)$", description="'local' or 'github'")


class RepositoryResponse(BaseModel):
    """Repository information response."""
    id: str
    name: str
    url: Optional[str] = None
    local_path: str
    status: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class FileResponse(BaseModel):
    """File information response."""
    id: str
    repo_id: str
    path: str
    relative_path: str
    language: Optional[str] = None
    size: int = 0
    line_count: int = 0


class RepositoryStatsResponse(BaseModel):
    """Repository statistics."""
    total_files: int = 0
    supported_files: int = 0
    total_entities: int = 0
    total_relationships: int = 0
    classes: int = 0
    functions: int = 0
    methods: int = 0
    imports: int = 0
    variables: int = 0
    languages: dict[str, int] = {}
    parser_errors: int = 0


class AnalysisStage(BaseModel):
    """A single analysis pipeline stage."""
    name: str
    status: str = "pending"  # pending, running, completed, error
    message: Optional[str] = None


class AnalysisStatusResponse(BaseModel):
    """Analysis pipeline status."""
    repo_id: str
    status: str
    stages: list[AnalysisStage] = []
    stats: Optional[RepositoryStatsResponse] = None
    error: Optional[str] = None
