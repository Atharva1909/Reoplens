"""Pydantic schemas for natural language queries."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """Natural language query request."""

    question: str = Field(
        ...,
        min_length=3,
        max_length=6000,
        description="Natural language question about the repository",
    )
    graph_depth: int = Field(
        default=1, ge=0, le=3, description="Graph expansion depth for context"
    )
    max_results: int = Field(
        default=10, ge=1, le=50, description="Max results to retrieve"
    )


class RelevantFileInfo(BaseModel):
    """A file relevant to the query."""

    path: str
    language: Optional[str] = None
    relevance_score: float = 0.0
    matched_entities: list[str] = []


class RelevantEntityInfo(BaseModel):
    """An entity relevant to the query."""

    id: str
    name: str
    type: str
    file_path: Optional[str] = None
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    code_snippet: Optional[str] = None
    language: Optional[str] = None
    relevance_score: float = 0.0
    sources: list[str] = []


class RelationshipInfo(BaseModel):
    """A relationship path relevant to the query."""

    source_name: str
    source_type: str
    target_name: str
    target_type: str
    relationship: str
    source_path: str = ""
    target_path: str = ""
    confidence: float = 1


class RetrievalMetadata(BaseModel):
    """Metadata about the retrieval process for debugging and explainability."""

    retrieval_time_ms: float = 0.0
    generation_time_ms: float = 0.0
    vector_results_count: int = 0
    keyword_results_count: int = 0
    fused_candidates_count: int = 0
    final_results_count: int = 0
    context_chars: int = 0


class QueryResponse(BaseModel):
    """Complete query response with AI answer and evidence."""

    question: str
    answer: str
    ai_generated: bool = False
    relevant_files: list[RelevantFileInfo] = []
    relevant_entities: list[RelevantEntityInfo] = []
    relationships: list[RelationshipInfo] = []
    retrieval_metadata: Optional[RetrievalMetadata] = None
    graph_context: Optional[dict[str, Any]] = None
    llm_available: bool = False
    query_id: Optional[str] = None
