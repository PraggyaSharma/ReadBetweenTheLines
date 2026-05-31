from fastapi import HTTPException, status

from app.config import require_embedding_api_key, require_llm_api_key
from app.logging_config import get_request_id
from app.schemas.common import ErrorResponse


def _config_message(exc: ValueError) -> str:
    message = str(exc)
    if "OPENROUTER_API_KEY" in message:
        return (
            "OPENROUTER_API_KEY is not configured. "
            "Add your key to .env in the project root and restart the backend."
        )
    if "GEMINI_API_KEY" in message and "embeddings" in message:
        return (
            "GEMINI_API_KEY is not configured for embeddings. "
            "Set EMBEDDING_PROVIDER=openrouter or add GEMINI_API_KEY to .env."
        )
    return (
        "GEMINI_API_KEY is not configured. "
        "Add your key to .env in the project root and restart the backend."
    )


def llm_unavailable_http_exception(exc: ValueError) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=ErrorResponse(
            error="service_unavailable",
            message=_config_message(exc),
            request_id=get_request_id(),
        ).model_dump(),
    )


def ensure_llm_configured() -> None:
    try:
        require_llm_api_key()
    except ValueError as exc:
        raise llm_unavailable_http_exception(exc) from exc


def ensure_embedding_configured() -> None:
    try:
        require_embedding_api_key()
    except ValueError as exc:
        raise llm_unavailable_http_exception(exc) from exc


# Backward-compatible aliases
gemini_unavailable_http_exception = llm_unavailable_http_exception
ensure_gemini_configured = ensure_llm_configured
