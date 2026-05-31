from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.middleware.rate_limit import (
    RATE_LIMIT_HEADER_LIMIT,
    RATE_LIMIT_HEADER_REMAINING,
    RATE_LIMIT_HEADER_RESET,
)


class RateLimitHeaderMiddleware(BaseHTTPMiddleware):
    """Attach rate-limit headers from request.state onto successful responses."""

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        response = await call_next(request)
        headers = getattr(request.state, "rate_limit_headers", None)
        if headers:
            response.headers[RATE_LIMIT_HEADER_LIMIT] = headers[RATE_LIMIT_HEADER_LIMIT]
            response.headers[RATE_LIMIT_HEADER_REMAINING] = headers[RATE_LIMIT_HEADER_REMAINING]
            response.headers[RATE_LIMIT_HEADER_RESET] = headers[RATE_LIMIT_HEADER_RESET]
        return response
