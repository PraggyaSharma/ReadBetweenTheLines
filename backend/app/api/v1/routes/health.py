import logging

from fastapi import APIRouter, Response, status

from app.db.session import verify_db_connection
from app.schemas.common import HealthCheckResponse
from app.services.redis_client import ping_redis

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health", response_model=HealthCheckResponse)
async def health_check(response: Response) -> HealthCheckResponse:
    checks: dict[str, str] = {}
    overall = "ok"

    try:
        await verify_db_connection()
        checks["postgres"] = "ok"
    except Exception:
        logger.exception("Postgres health check failed")
        checks["postgres"] = "error"
        overall = "degraded"

    try:
        if await ping_redis():
            checks["redis"] = "ok"
        else:
            checks["redis"] = "error"
            overall = "degraded"
    except Exception:
        logger.exception("Redis health check failed")
        checks["redis"] = "error"
        overall = "degraded"

    if overall != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return HealthCheckResponse(
        status=overall,
        service="read-between-the-lines-api",
        checks=checks,
    )
