import os
import logging
from pymongo import MongoClient
from app.scripts.insert_rag_chunks import get_embedding
from dotenv import load_dotenv
from app.observability import trace_function, cache_response, is_feature_enabled

logger = logging.getLogger(__name__)

load_dotenv()

client = MongoClient(os.getenv("MONGO_URI"))
db = client["demo"]
collection = db["rag_chunks"]

@trace_function("query_rag_chunks")
@cache_response(ttl_seconds=300)  # Cache RAG results for 5 minutes
async def query_rag_chunks(query: str, top_k: int = 10, min_score: float = 0.6):
    """Query RAG chunks with tracing and caching"""
    if not is_feature_enabled("enable_rag"):
        logger.warning("RAG feature is disabled")
        return []

    logger.info(f"Querying RAG for: '{query[:50]}...'")

    embedding = await get_embedding(query)

    pipeline = [
        {
            "$search": {
                "index": "default",  # your vector index name
                "knnBeta": {
                    "vector": embedding,
                    "path": "embedding",
                    "k": top_k
                }
            }
        },
        {
            "$project": {
                "text": 1,
                "subject": 1,
                "score": {"$meta": "searchScore"}
            }
        },
        {
            "$match": {
                "score": {"$gte": min_score}
            }
        }
    ]

    results = list(collection.aggregate(pipeline))
    logger.info(f"RAG query returned {len(results)} results")

    return results
