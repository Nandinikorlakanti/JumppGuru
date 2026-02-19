from fastapi import APIRouter, HTTPException
from app.models.schema import QueryRequest, QueryResponse, GenerateMCQRequest, GenerateMCQResponse, MCQItem
from app.services.orchestrator import handle_user_query
from app.services.mcq_generator import generate_mcqs_for_user
from app.observability import limiter, cache_response, trace_function, is_feature_enabled
from slowapi import Limiter
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/query", response_model=QueryResponse)
@limiter.limit("10/minute")  # Rate limit: 10 queries per minute per IP
@trace_function("query_endpoint")
async def query_user_input(payload: QueryRequest):
    """Handle user queries with rate limiting and tracing"""
    if not is_feature_enabled("enable_rag"):
        raise HTTPException(status_code=503, detail="RAG feature is disabled")

    logger.info(f"Processing query for user {payload.user_id}")
    return await handle_user_query(payload)

@router.post("/generate_mcqs", response_model=GenerateMCQResponse)
@limiter.limit("5/minute")  # Rate limit: 5 MCQ generations per minute per IP
@trace_function("generate_mcqs_endpoint")
@cache_response(ttl_seconds=600)  # Cache MCQ results for 10 minutes
async def generate_mcqs_endpoint(payload: GenerateMCQRequest):
    """Generate MCQs with rate limiting, caching, and tracing"""
    if not is_feature_enabled("enable_mcqs"):
        raise HTTPException(status_code=503, detail="MCQ generation is disabled")

    user_id = payload.user_id
    num_q = payload.num_questions or 8
    difficulty = payload.difficulty or "medium"
    chat_id = payload.chat_id or None

    logger.info(f"Generating {num_q} MCQs for user {user_id}")
    mcqs = await generate_mcqs_for_user(user_id, num_q, difficulty, chat_id)

    if not mcqs:
        raise HTTPException(status_code=500, detail="Failed to generate MCQs")

    return {"user_id": user_id, "mcqs": mcqs, "source": "generated"}