import uuid
from unittest.mock import AsyncMock

import fakeredis.aioredis
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.config import Settings, get_settings
from app.dependencies import UserContext, get_current_user
from app.exception_handlers import register_exception_handlers
from app.middleware.rate_limit import (
    TokenBucketRateLimiter,
    build_rate_limit_identifier,
    get_client_ip,
    get_rate_limiter,
    rate_limit_check,
)
from app.middleware.rate_limit_headers import RateLimitHeaderMiddleware
from app.services.redis_client import RedisClient


@pytest.fixture
def fake_redis() -> Redis:
    return fakeredis.aioredis.FakeRedis(decode_responses=True)


@pytest.fixture
def redis_client(fake_redis: Redis) -> RedisClient:
    client = RedisClient.__new__(RedisClient)
    client._redis_url = "redis://fake"
    client._client = fake_redis
    return client


@pytest.fixture
def limiter(redis_client: RedisClient, monkeypatch: pytest.MonkeyPatch) -> TokenBucketRateLimiter:
    counters: dict[str, int] = {}

    async def fake_eval(
        _script: str, _numkeys: int, key: str, limit: str, window: str
    ) -> list[int]:
        max_requests = int(limit)
        window_seconds = int(window)
        count = counters.get(key, 0) + 1
        counters[key] = count
        ttl = window_seconds
        if count > max_requests:
            return [0, count, ttl]
        return [1, max_requests - count, ttl]

    monkeypatch.setattr(redis_client.client, "eval", fake_eval)
    return TokenBucketRateLimiter(
        redis_client,
        limit=5,
        window_seconds=60,
    )


@pytest.fixture
def user_a() -> UserContext:
    return UserContext(
        user_id=uuid.UUID("11111111-1111-1111-1111-111111111111"),
        clerk_id="user-a",
        email="a@dev.local",
    )


@pytest.fixture
def user_b() -> UserContext:
    return UserContext(
        user_id=uuid.UUID("22222222-2222-2222-2222-222222222222"),
        clerk_id="user-b",
        email="b@dev.local",
    )


@pytest.mark.asyncio
async def test_five_requests_pass_sixth_returns_blocked(
    limiter: TokenBucketRateLimiter,
) -> None:
    identifier = "user:test-user"

    for _ in range(5):
        result = await limiter.check(identifier)
        assert result.allowed is True

    blocked = await limiter.check(identifier)
    assert blocked.allowed is False
    assert blocked.remaining == 0
    assert blocked.retry_after_seconds > 0


@pytest.mark.asyncio
async def test_rate_limit_headers_present(limiter: TokenBucketRateLimiter) -> None:
    result = await limiter.check("user:headers-test")

    assert result.headers["X-RateLimit-Limit"] == "5"
    assert result.headers["X-RateLimit-Remaining"] == "4"
    assert int(result.headers["X-RateLimit-Reset"]) > 0


@pytest.mark.asyncio
async def test_separate_buckets_per_user_id(
    limiter: TokenBucketRateLimiter,
    user_a: UserContext,
    user_b: UserContext,
) -> None:
    id_a = build_rate_limit_identifier(
        request=_fake_request("127.0.0.1"),
        user=user_a,
        trust_proxy=False,
    )
    id_b = build_rate_limit_identifier(
        request=_fake_request("127.0.0.1"),
        user=user_b,
        trust_proxy=False,
    )

    for _ in range(5):
        assert (await limiter.check(id_a)).allowed is True

    blocked_a = await limiter.check(id_a)
    allowed_b = await limiter.check(id_b)

    assert blocked_a.allowed is False
    assert allowed_b.allowed is True


@pytest.mark.asyncio
async def test_fail_open_when_redis_unavailable(
    limiter: TokenBucketRateLimiter,
    redis_client: RedisClient,
) -> None:
    redis_client.client.eval = AsyncMock(side_effect=RedisError("down"))  # type: ignore[method-assign]

    result = await limiter.check("user:fail-open")

    assert result.allowed is True
    assert result.remaining == 5


def test_get_client_ip_ipv6_without_trust_proxy() -> None:
    request = _fake_request("::1")
    assert get_client_ip(request, trust_proxy=False) == "::1"


def test_get_client_ip_ignores_forwarded_without_trust_proxy() -> None:
    request = _fake_request("127.0.0.1")
    request.headers["X-Forwarded-For"] = "203.0.113.10, 10.0.0.1"
    assert get_client_ip(request, trust_proxy=False) == "127.0.0.1"


def test_get_client_ip_uses_forwarded_when_trust_proxy() -> None:
    request = _fake_request("127.0.0.1")
    request.headers["X-Forwarded-For"] = "203.0.113.10, 10.0.0.1"
    assert get_client_ip(request, trust_proxy=True) == "203.0.113.10"


def test_rate_limit_dependency_returns_429_with_headers(
    limiter: TokenBucketRateLimiter,
    user_a: UserContext,
) -> None:
    app = _build_test_app(limiter, user_a)
    client = TestClient(app)

    for _ in range(5):
        response = client.get("/limited")
        assert response.status_code == 200
        assert response.headers["X-RateLimit-Limit"] == "5"

    response = client.get("/limited")
    assert response.status_code == 429
    body = response.json()
    assert body["error"] == "rate_limit_exceeded"
    assert body["retry_after_seconds"] > 0
    assert response.headers["X-RateLimit-Remaining"] == "0"
    assert response.headers["X-RateLimit-Reset"]


def _build_test_app(limiter: TokenBucketRateLimiter, user: UserContext) -> FastAPI:
    app = FastAPI()
    app.add_middleware(RateLimitHeaderMiddleware)
    register_exception_handlers(app)

    async def override_user() -> UserContext:
        return user

    app.dependency_overrides[get_current_user] = override_user
    app.dependency_overrides[get_rate_limiter] = lambda: limiter
    app.dependency_overrides[get_settings] = _get_test_settings

    @app.get("/limited")
    async def limited_route(_: None = Depends(rate_limit_check)) -> dict[str, str]:
        return {"ok": "true"}

    return app


def _get_test_settings() -> Settings:
    return Settings.model_construct(
        rate_limit_requests=5,
        rate_limit_window_seconds=60,
        trust_proxy=False,
    )


def _fake_request(host: str):
    class FakeClient:
        def __init__(self, host: str) -> None:
            self.host = host

    class FakeRequest:
        def __init__(self, host: str) -> None:
            self.client = FakeClient(host)
            self.headers: dict[str, str] = {}

    return FakeRequest(host)
