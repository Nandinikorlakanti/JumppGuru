import os
import logging
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.pymongo import PymongoInstrumentor
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.middleware import SlowAPIMiddleware
from slowapi.errors import RateLimitExceeded
from fastapi import Request, HTTPException
from starlette.responses import JSONResponse
import redis
from cachetools import TTLCache
from typing import Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Feature flags
FEATURE_FLAGS = {
    "enable_rag": os.getenv("ENABLE_RAG", "true").lower() == "true",
    "enable_web_search": os.getenv("ENABLE_WEB_SEARCH", "true").lower() == "true",
    "enable_tts": os.getenv("ENABLE_TTS", "true").lower() == "true",
    "enable_youtube": os.getenv("ENABLE_YOUTUBE", "true").lower() == "true",
    "enable_mcqs": os.getenv("ENABLE_MCQS", "true").lower() == "true",
}

def setup_opentelemetry():
    """Setup OpenTelemetry tracing"""
    trace.set_tracer_provider(TracerProvider())
    tracer = trace.get_tracer(__name__)

    # OTLP exporter (can be configured to send to Jaeger, Zipkin, etc.)
    otlp_exporter = OTLPSpanExporter(
        endpoint=os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317"),
        insecure=True,
    )

    span_processor = BatchSpanProcessor(otlp_exporter)
    trace.get_tracer_provider().add_span_processor(span_processor)

    # Instrument FastAPI and PyMongo
    FastAPIInstrumentor.instrument()
    PymongoInstrumentor().instrument()

    logger.info("OpenTelemetry setup completed")
    return tracer

def setup_rate_limiting():
    """Setup rate limiting"""
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")

    # Use Redis for distributed rate limiting if available
    try:
        redis_client = redis.from_url(redis_url)
        redis_client.ping()
        limiter = Limiter(key_func=get_remote_address, storage_uri=redis_url)
        logger.info("Rate limiting configured with Redis")
    except:
        # Fallback to in-memory rate limiting
        limiter = Limiter(key_func=get_remote_address)
        logger.info("Rate limiting configured with in-memory storage")

    return limiter

def setup_caching():
    """Setup caching"""
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")

    try:
        redis_client = redis.from_url(redis_url)
        redis_client.ping()
        logger.info("Redis caching enabled")
        return redis_client
    except:
        # Fallback to in-memory TTL cache
        cache = TTLCache(maxsize=1000, ttl=300)  # 5 minutes TTL
        logger.info("In-memory TTL caching enabled")
        return cache

# Global instances
tracer = setup_opentelemetry()
limiter = setup_rate_limiting()
cache_client = setup_caching()

# Rate limit exceeded handler
def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """Custom rate limit exceeded handler"""
    return JSONResponse(
        status_code=429,
        content={"error": "Rate limit exceeded", "detail": exc.detail}
    )

# Cache decorators
def cache_response(ttl_seconds: int = 300):
    """Decorator to cache function responses"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Create cache key from function name and arguments
            cache_key = f"{func.__name__}:{str(args)}:{str(kwargs)}"

            # Try Redis first
            if hasattr(cache_client, 'get'):
                try:
                    cached_result = cache_client.get(cache_key)
                    if cached_result:
                        logger.info(f"Cache hit for {cache_key}")
                        return cached_result
                except:
                    pass

            # Execute function
            result = await func(*args, **kwargs)

            # Cache result
            try:
                if hasattr(cache_client, 'setex'):
                    cache_client.setex(cache_key, ttl_seconds, result)
                else:
                    # In-memory cache
                    cache_client[cache_key] = result
                logger.info(f"Cached result for {cache_key}")
            except:
                pass

            return result
        return wrapper
    return decorator

# Feature flag checker
def is_feature_enabled(feature_name: str) -> bool:
    """Check if a feature is enabled"""
    return FEATURE_FLAGS.get(feature_name, False)

# Tracing decorator
def trace_function(name: Optional[str] = None):
    """Decorator to add tracing to functions"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            span_name = name or func.__name__
            with tracer.start_as_span(span_name) as span:
                span.set_attribute("function.name", func.__name__)
                try:
                    result = await func(*args, **kwargs)
                    span.set_attribute("result.success", True)
                    return result
                except Exception as e:
                    span.set_attribute("result.success", False)
                    span.set_attribute("error.message", str(e))
                    raise
        return wrapper
    return decorator