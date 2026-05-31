import logging
import time
from dataclasses import dataclass
from functools import lru_cache

import redis.asyncio as redis
from fastapi import Depends, HTTPException, Request, status

from app.config import Settings, get_settings
from app.dependencies import UserContext, get_current_user
from app.logging_config import get_request_id
from app.services.redis_client import RedisClient, get_redis_client

logger = logging.getLogger(__name__)

RATE_LIMIT_HEADER_LIMIT = "X-RateLimit-Limit"
RATE_LIMIT_HEADER_REMAINING = "X-RateLimit-Remaining"
RATE_LIMIT_HEADER_RESET = "X-RateLimit-Reset"

# Atomic fixed-window counter: INCR + EXPIRE on first hit.
RATE_LIMIT_LUA = """
local current = redis.call('INCR', KEYS[1])
if current == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[2])
end
local ttl = redis.call('TTL', KEYS[1])
local limit = tonumber(ARGV[1])
if current > limit then
    return {0, current, ttl}
end
return {1, limit - current, ttl}
"""


@dataclass(frozen=True, slots=True)
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    reset_at: int
    retry_after_seconds: int

    @property
    def headers(self) -> dict[str, str]:
        return {
            RATE_LIMIT_HEADER_LIMIT: str(self.limit),
            RATE_LIMIT_HEADER_REMAINING: str(max(self.remaining, 0)),
            RATE_LIMIT_HEADER_RESET: str(self.reset_at),
        }


class TokenBucketRateLimiter:
    """
    Distributed rate limiter backed by Redis.

    Uses a fixed-window counter (INCR + EXPIRE) for atomicity via Lua.
    Fails open when Redis is unavailable — requests are allowed but a warning is logged.
    """

    def __init__(
        self,
        redis_client: RedisClient,
        *,
        limit: int,
        window_seconds: int,
    ) -> None:
        self._redis_client = redis_client
        self._limit = limit
        self._window_seconds = window_seconds

    async def check(self, identifier: str) -> RateLimitResult:
        key = f"rate:{identifier}"
        now = int(time.time())

        try:
            raw = await self._redis_client.client.eval(
                RATE_LIMIT_LUA,
                1,
                key,
                self._limit,
                self._window_seconds,
            )
            allowed = bool(int(raw[0]))
            second = int(raw[1])
            ttl = int(raw[2])

            if ttl < 0:
                ttl = self._window_seconds

            reset_at = now + ttl
            if allowed:
                remaining = second
                retry_after = 0
            else:
                remaining = 0
                retry_after = ttl

            return RateLimitResult(
                allowed=allowed,
                limit=self._limit,
                remaining=remaining,
                reset_at=reset_at,
                retry_after_seconds=retry_after,
            )
        except redis.RedisError as exc:
            logger.warning(
                "rate_limit_redis_unavailable fail_open=true identifier=%s error=%s",
                identifier,
                exc,
            )
            return RateLimitResult(
                allowed=True,
                limit=self._limit,
                remaining=self._limit,
                reset_at=now + self._window_seconds,
                retry_after_seconds=0,
            )


def get_client_ip(request: Request, *, trust_proxy: bool) -> str:
    if trust_proxy:
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()
            if client_ip:
                return client_ip

    if request.client and request.client.host:
        return request.client.host

    return "unknown"


def build_rate_limit_identifier(
    request: Request,
    user: UserContext | None,
    *,
    trust_proxy: bool,
) -> str:
    if user is not None:
        return f"user:{user.user_id}"
    client_ip = get_client_ip(request, trust_proxy=trust_proxy)
    return f"ip:{client_ip}"


@lru_cache
def get_rate_limiter() -> TokenBucketRateLimiter:
    settings = get_settings()
    return TokenBucketRateLimiter(
        get_redis_client(),
        limit=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )


def _store_rate_limit_headers(request: Request, result: RateLimitResult) -> None:
    request.state.rate_limit_headers = result.headers


async def rate_limit_check(
    request: Request,
    user: UserContext = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    limiter: TokenBucketRateLimiter = Depends(get_rate_limiter),
) -> None:
    identifier = build_rate_limit_identifier(
        request,
        user,
        trust_proxy=settings.trust_proxy,
    )
    result = await limiter.check(identifier)
    _store_rate_limit_headers(request, result)

    if result.allowed:
        return

    headers = {
        **result.headers,
        "Retry-After": str(result.retry_after_seconds),
    }
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail={
            "error": "rate_limit_exceeded",
            "message": "Too many requests. Try again shortly.",
            "retry_after_seconds": result.retry_after_seconds,
            "request_id": get_request_id(),
        },
        headers=headers,
    )
