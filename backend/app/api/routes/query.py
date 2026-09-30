"""API routes for natural language queries."""

import uuid
import json
import logging
from fastapi import APIRouter, Depends, HTTPException
import aiosqlite

from app.database import get_db
from app.schemas.query import QueryRequest, QueryResponse
from app.llm.ollama_provider import OllamaProvider
from app.llm.prompts import REPOLENS_SYSTEM_PROMPT, format_retrieval_context
from app.retrieval.hybrid import HybridRetrieval
from app.retrieval.vector_store import VectorStore

router = APIRouter(prefix="/query", tags=["query"])
logger = logging.getLogger(__name__)

# Global singletons
vector_store = VectorStore()
hybrid_retrieval = HybridRetrieval(vector_store)
llm_provider = OllamaProvider()

@router.post("/{repo_id}", response_model=QueryResponse)
async def query_repository(
    repo_id: str,
    request: QueryRequest,
    db: aiosqlite.Connection = Depends(get_db)
):
    """Answer a natural language question using repository context."""
    
    # Verify repo exists and is analyzed
    cursor = await db.execute("SELECT status FROM repositories WHERE id = ?", (repo_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Repository not found")
    if row["status"] != "analyzed":
        raise HTTPException(status_code=400, detail="Repository is not fully analyzed yet")

    # 1. Retrieve context
    logger.info("Executing hybrid retrieval for query: %s", request.question)
    retrieval_results = await hybrid_retrieval.retrieve(
        db=db,
        repo_id=repo_id,
        query=request.question,
        max_results=request.max_results,
        graph_depth=request.graph_depth
    )
    
    # 2. Check LLM availability
    llm_available = await llm_provider.is_available()
    
    # 3. Generate answer
    if llm_available:
        context_str = format_retrieval_context(
            retrieval_results["files"],
            retrieval_results["entities"],
            retrieval_results["relationships"]
        )
        
        prompt = f"User Question: {request.question}\n\nRepository Context:\n{context_str}"
        answer = await llm_provider.generate_response(prompt, REPOLENS_SYSTEM_PROMPT)
        ai_generated = True
    else:
        answer = "AI generation is currently unavailable. Please ensure Ollama is running. Showing raw retrieval results below."
        ai_generated = False
        
    # 4. Log query
    query_id = str(uuid.uuid4())
    context_json = json.dumps(retrieval_results)
    
    await db.execute(
        "INSERT INTO queries (id, repo_id, question, answer, context_json) VALUES (?, ?, ?, ?, ?)",
        (query_id, repo_id, request.question, answer, context_json)
    )
    await db.commit()
    
    return QueryResponse(
        question=request.question,
        answer=answer,
        ai_generated=ai_generated,
        relevant_files=retrieval_results["files"],
        relevant_entities=retrieval_results["entities"],
        relationships=retrieval_results["relationships"],
        llm_available=llm_available,
        query_id=query_id
    )
