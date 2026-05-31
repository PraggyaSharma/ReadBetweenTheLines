import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.logging_config import get_request_id
from app.schemas.common import ErrorResponse

logger = logging.getLogger(__name__)


def _error_content(
    *,
    error: str,
    message: str,
    details: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    return ErrorResponse(
        error=error,
        message=message,
        request_id=get_request_id(),
        details=details,
    ).model_dump(exclude_none=True)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def http_exception_handler(
        request: Request,
        exc: HTTPException,
    ) -> JSONResponse:
        if isinstance(exc.detail, dict) and "error" in exc.detail and "message" in exc.detail:
            content = {
                **exc.detail,
                "request_id": exc.detail.get("request_id") or get_request_id(),
            }
        elif isinstance(exc.detail, str):
            content = _error_content(
                error="http_error",
                message=exc.detail,
            )
        else:
            content = _error_content(
                error="http_error",
                message="Request failed",
                details=[{"detail": exc.detail}],
            )

        return JSONResponse(
            status_code=exc.status_code,
            content=content,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_error_content(
                error="validation_error",
                message="Request validation failed",
                details=list(exc.errors()),
            ),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        logger.exception("Unhandled exception")
        return JSONResponse(
            status_code=500,
            content=_error_content(
                error="internal_server_error",
                message="An unexpected error occurred",
            ),
        )
