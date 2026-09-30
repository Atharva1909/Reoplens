"""Vector store integration using ChromaDB."""

import os
import logging
from typing import Optional, Any
import chromadb
from chromadb.utils import embedding_functions

from app.config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    """Manages document embeddings and semantic search using ChromaDB."""

    def __init__(self):
        # Ensure directory exists
        os.makedirs(settings.vector_db_path, exist_ok=True)
        
        try:
            self.client = chromadb.PersistentClient(path=settings.vector_db_path)
            
            # Local ONNX embedding function (no API key required)
            self.embedding_fn = embedding_functions.DefaultEmbeddingFunction()
            
            logger.info("ChromaDB initialized at %s", settings.vector_db_path)
            self.available = True
        except Exception as e:
            logger.error("Failed to initialize ChromaDB: %s", e)
            self.client = None
            self.available = False

    def get_collection(self, repo_id: str):
        """Get or create a collection for a specific repository."""
        if not self.available:
            return None
        return self.client.get_or_create_collection(
            name=f"repo_{repo_id.replace('-', '_')}",
            embedding_function=self.embedding_fn,
            metadata={"hnsw:space": "cosine"}
        )

    def index_entities(self, repo_id: str, entities: list[dict[str, Any]]) -> bool:
        """Index code entities into the vector store."""
        if not self.available or not entities:
            return False

        collection = self.get_collection(repo_id)
        if not collection:
            return False

        ids = []
        documents = []
        metadatas = []

        for entity in entities:
            if not entity.get("code_snippet"):
                continue
                
            ids.append(entity["id"])
            documents.append(entity["code_snippet"])
            
            # Clean up metadata (Chroma only accepts string, int, float, bool)
            meta = {
                "name": entity.get("name", ""),
                "type": entity.get("type", ""),
                "file_path": entity.get("file_path", ""),
                "language": entity.get("language", ""),
            }
            if entity.get("start_line") is not None:
                meta["start_line"] = entity["start_line"]
                
            metadatas.append(meta)

        # Batch upsert (Chroma handles batching internally, but we can do chunks if needed)
        try:
            batch_size = 500
            for i in range(0, len(ids), batch_size):
                collection.upsert(
                    ids=ids[i:i+batch_size],
                    documents=documents[i:i+batch_size],
                    metadatas=metadatas[i:i+batch_size]
                )
            logger.info("Indexed %d entities for repo %s", len(ids), repo_id)
            return True
        except Exception as e:
            logger.error("Failed to index entities for %s: %s", repo_id, e)
            return False

    def search(self, repo_id: str, query: str, n_results: int = 10, filter_dict: Optional[dict] = None) -> list[dict]:
        """Perform semantic search for a query."""
        if not self.available:
            return []

        collection = self.get_collection(repo_id)
        if not collection:
            return []

        try:
            results = collection.query(
                query_texts=[query],
                n_results=n_results,
                where=filter_dict
            )

            # Format results
            formatted_results = []
            if results and results["ids"] and len(results["ids"]) > 0:
                for i in range(len(results["ids"][0])):
                    doc_id = results["ids"][0][i]
                    doc = results["documents"][0][i] if results["documents"] else ""
                    meta = results["metadatas"][0][i] if results["metadatas"] else {}
                    dist = results["distances"][0][i] if results["distances"] else 0.0
                    
                    # Convert distance to a similarity score (0-1)
                    # For cosine distance, similarity is 1 - distance
                    score = max(0.0, 1.0 - dist)
                    
                    formatted_results.append({
                        "id": doc_id,
                        "code_snippet": doc,
                        "metadata": meta,
                        "score": score
                    })
                    
            return formatted_results
        except Exception as e:
            logger.error("Vector search failed for %s: %s", repo_id, e)
            return []
