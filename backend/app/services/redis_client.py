import logging
from functools import lru_cache

import redis.asyncio as redis

from app.config import get_settings

logger = logging.getLogger(__name__)


class RedisClient:
    """Shared async Redis connection pool."""

    def __init__(self, redis_url: str) -> None:
        self._redis_url = redis_url
        self._client: redis.Redis | None = None

    @property
    def client(self) -> redis.Redis:
        if self._client is None:
            self._client = redis.from_url(
                self._redis_url,
                decode_responses=True,
            )
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None


@lru_cache
def get_redis_client() -> RedisClient:
    settings = get_settings()
    return RedisClient(settings.redis_url)


async def ping_redis() -> bool:
    client = get_redis_client()
    try:
        return (await client.client.ping()) is True
    except redis.RedisError as exc:
        logger.warning("redis_ping_failed error=%s", exc)
        return False
