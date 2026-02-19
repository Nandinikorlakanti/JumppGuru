from fastapi import FastAPI, Request, HTTPException
from app.api.routes import router as api_router
from app.api.deep_learning import router as deep_learning_router
from app.api.genai_router import router as genai_router
from app.api.youtube_router import router as youtube_router
from app.api import tts_router
from fastapi.middleware.cors import CORSMiddleware
from app.observability import limiter, rate_limit_exceeded_handler, tracer
from slowapi.errors import RateLimitExceeded
from opentelemetry import trace
from starlette.middleware.base import BaseHTTPMiddleware
import time
import logging

logger = logging.getLogger(__name__)

app = FastAPI(
    title="JumppGuru",
    description="AI + Short Learning Backend for Jumppapp",
    version="1.0"
)

# Add rate limiting middleware
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For dev only, use specific domain in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom middleware for request logging and tracing
class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()

        # Create span for request
        with tracer.start_as_span(f"HTTP {request.method} {request.url.path}") as span:
            span.set_attribute("http.method", request.method)
            span.set_attribute("http.url", str(request.url))
            span.set_attribute("http.scheme", request.url.scheme)
            span.set_attribute("http.host", request.url.host)

            # Add user ID if available
            user_id = request.headers.get("X-User-ID")
            if user_id:
                span.set_attribute("user.id", user_id)

            try:
                response = await call_next(request)
                span.set_attribute("http.status_code", response.status_code)

                # Log request details
                process_time = time.time() - start_time
                logger.info(
                    f"{request.method} {request.url.path} - {response.status_code} - {process_time:.3f}s"
                )

                return response
            except Exception as e:
                span.set_attribute("error", True)
                span.set_attribute("error.message", str(e))
                logger.error(f"Request failed: {request.method} {request.url.path} - {str(e)}")
                raise

app.add_middleware(RequestLoggingMiddleware)

# ✅ Include both routers separately
app.include_router(api_router)
app.include_router(deep_learning_router)
app.include_router(genai_router)
app.include_router(youtube_router)
app.include_router(tts_router.router)

@app.get("/ping")
async def ping():
    return {"message": "pong", "status": "healthy"}

@app.get("/health")
async def health_check():
    """Health check endpoint with system status"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "version": "1.0"
    }

@app.get("/metrics")
async def metrics():
    """Basic metrics endpoint"""
    return {
        "uptime": time.time(),
        "version": "1.0"
    }
