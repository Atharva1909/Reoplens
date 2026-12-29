"""API routes for natural language queries."""

import json
import logging
import re
import time
import uuid

import aiosqlite
from fastapi import APIRouter, Depends, HTTPException

from app.config import settings
from app.database import get_db
from app.llm.ollama_provider import OllamaProvider
from app.llm.prompts import REPOLENS_SYSTEM_PROMPT, format_retrieval_context
from app.retrieval.hybrid import HybridRetrieval
from app.retrieval.vector_store import VectorStore
from app.schemas.query import QueryRequest, QueryResponse, RetrievalMetadata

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
    db: aiosqlite.Connection = Depends(get_db),
):
    """Answer a natural language question using RAG-based repository context."""

    # Verify repo exists and is analyzed
    cursor = await db.execute(
        "SELECT status FROM repositories WHERE id = ?", (repo_id,)
    )
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Repository not found")
    if row["status"] != "analyzed":
        raise HTTPException(
            status_code=400, detail="Repository is not fully analyzed yet"
        )

    # 1. Retrieve context (timed)
    logger.info("Retrieving evidence for repository %s", repo_id)
    retrieval_results = await hybrid_retrieval.retrieve(
        db=db,
        repo_id=repo_id,
        query=request.question,
        max_results=request.max_results,
        graph_depth=request.graph_depth,
    )

    retrieval_meta = retrieval_results.get("retrieval_metadata", {})

    # 2. Check LLM availability
    llm_available = await llm_provider.is_available()

    # 3. Format context and generate answer
    t_gen_start = time.perf_counter()

    if not retrieval_results["entities"]:
        answer = "No matching evidence was retrieved. Try a symbol name or a relative file path."
        ai_generated = False
        context_str = ""
    elif llm_available:
        context_str = format_retrieval_context(
            retrieval_results["files"][:4],
            retrieval_results["entities"][:4],
            retrieval_results["relationships"],
            min(settings.max_context_size, 3200),
        )

        prompt = (
            f"User Question: {request.question}\n\nRepository Context:\n{context_str}"
        )
        answer = await llm_provider.generate_response(prompt, REPOLENS_SYSTEM_PROMPT)
        ai_generated = bool(answer.strip()) and not answer.startswith(
            ("Error generating", "AI provider")
        )
        if not ai_generated:
            answer = "Generation failed. Retrieved evidence is available below."
        elif any(
            "### " + tag + " " not in context_str
            for tag in re.findall(r"\[E\d+\]", answer)
        ):
            answer = "The model cited an unknown evidence ID. Review the retrieved evidence below."
            ai_generated = False
    else:
        context_str = ""
        answer = (
            "AI generation is currently unavailable. Please ensure Ollama is running. "
            "Showing raw retrieval results below."
        )
        ai_generated = False

    t_gen_end = time.perf_counter()

    # 4. Build retrieval metadata for explainability
    metadata = RetrievalMetadata(
        retrieval_time_ms=retrieval_meta.get("retrieval_time_ms", 0),
        generation_time_ms=round((t_gen_end - t_gen_start) * 1000, 1),
        vector_results_count=retrieval_meta.get("vector_results_count", 0),
        keyword_results_count=retrieval_meta.get("keyword_results_count", 0),
        fused_candidates_count=retrieval_meta.get("fused_candidates_count", 0),
        final_results_count=retrieval_meta.get("final_results_count", 0),
        context_chars=len(context_str),
    )

    # 5. Map entity scores for response model
    entities_for_response = [
        {**e, "relevance_score": e.get("score", 0.0)}
        for e in retrieval_results["entities"]
    ]

    # 6. Log query
    query_id = str(uuid.uuid4())
    context_json = json.dumps(retrieval_results, default=str)

    await db.execute(
        "INSERT INTO queries (id, repo_id, question, answer, context_json) VALUES (?, ?, ?, ?, ?)",
        (query_id, repo_id, request.question, answer, context_json),
    )
    await db.commit()

    return QueryResponse(
        question=request.question,
        answer=answer,
        ai_generated=ai_generated,
        relevant_files=retrieval_results["files"],
        relevant_entities=entities_for_response,
        relationships=retrieval_results["relationships"],
        retrieval_metadata=metadata,
        llm_available=llm_available,
        query_id=query_id,
    )


@router.post("/{repo_id}/localize")
async def localize(repo_id: str, request: QueryRequest, db=Depends(get_db)):
    from app.services.localization import locate

    if not await db.execute_fetchall(
        "SELECT id FROM repositories WHERE id=? AND status='analyzed'", (repo_id,)
    ):
        raise HTTPException(404, "Analyzed repository required")
    return await locate(db, repo_id, request.question, hybrid_retrieval)
