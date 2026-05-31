import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import router as v1_router
from app.config import get_settings, require_embedding_api_key, require_llm_api_key
from app.db.session import engine, verify_db_connection
from app.exception_handlers import register_exception_handlers
from app.logging_config import configure_logging
from app.middleware.cors import add_cors_middleware
from app.middleware.rate_limit_headers import RateLimitHeaderMiddleware
from app.middleware.request_id import RequestIdMiddleware

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    if not settings.rag_enabled:
        logger.info(
            "RAG is disabled — embedding retrieval and ingest are skipped "
            "(set RAG_ENABLED=true in .env to re-enable relationship context)"
        )
    try:
        llm_provider, _ = require_llm_api_key(settings)
        logger.info("LLM provider configured: %s", llm_provider)
    except ValueError:
        logger.warning(
            "LLM API key is not set — translate will return 503 until you configure "
            "OPENROUTER_API_KEY or GEMINI_API_KEY in .env and restart the backend"
        )
    if settings.rag_enabled:
        try:
            embedding_provider, _ = require_embedding_api_key(settings)
            logger.info("Embedding provider configured: %s", embedding_provider)
        except ValueError:
            logger.warning(
                "Embedding API key is not set — profile RAG and retrieval may fail until "
                "you configure GEMINI_API_KEY or OPENROUTER_API_KEY in .env"
            )
    try:
        await verify_db_connection()
        logger.info("Database connection verified")
    except Exception:
        logger.exception(
            "Database connection failed — check DATABASE_URL and that Postgres is running"
        )
        raise
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    application = FastAPI(
        title="Read Between the Lines API",
        description="Decode what they meant — not who they are.",
        version="0.2.0",
        lifespan=lifespan,
        openapi_tags=[
            {"name": "health", "description": "Service health and dependency checks"},
            {"name": "translate", "description": "Message translation pipeline (Part 7)"},
            {"name": "profile", "description": "User profile and relationship context"},
        ],
    )

    application.add_middleware(RateLimitHeaderMiddleware)
    application.add_middleware(RequestIdMiddleware)
    add_cors_middleware(application, settings)
    register_exception_handlers(application)

    application.include_router(v1_router, prefix="/api/v1")

    @application.get("/health", tags=["health"])
    async def health_liveness() -> dict[str, str]:
        return {"status": "ok", "service": "read-between-the-lines-api"}

    return application


app = create_app()
