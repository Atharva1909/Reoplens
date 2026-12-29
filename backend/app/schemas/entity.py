"""Pydantic schemas for code entities."""

from typing import Optional

from pydantic import BaseModel


class EntityResponse(BaseModel):
    """Code entity response."""

    id: str
    repo_id: str
    file_id: Optional[str] = None
    name: str
    type: str
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    code_snippet: Optional[str] = None
    parent_id: Optional[str] = None
    language: Optional[str] = None
    file_path: Optional[str] = None


class EntityDetailResponse(BaseModel):
    """Detailed entity information with relationships."""

    entity: EntityResponse
    callers: list[EntityResponse] = []
    callees: list[EntityResponse] = []
    parent: Optional[EntityResponse] = None
    children: list[EntityResponse] = []
    related_files: list[str] = []
