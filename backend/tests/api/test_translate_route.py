import uuid
from unittest.mock import MagicMock

import fakeredis.aioredis
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.routes.profile import get_embedder, get_vector_store
from app.api.v1.routes.translate import (
    get_classifier,
    get_retriever,
    get_translator,
)
from app.api.v1.routes.translate import (
    router as translate_router,
)
from app.config import Settings, get_settings
from app.dependencies import UserContext, get_current_user
from app.exception_handlers import register_exception_handlers
from app.middleware.rate_limit import TokenBucketRateLimiter, get_rate_limiter
from app.middleware.rate_limit_headers import RateLimitHeaderMiddleware
from app.schemas.common import Mode, TranslateEventType
from app.schemas.telemetry import ClassificationTelemetry, PrimaryEmotion, UnderlyingNeed
from app.services.translate_pipeline import SSEMessage


@pytest.fixture
def user() -> UserContext:
    return UserContext(
        user_id=uuid.uuid4(),
        clerk_id="dev-user-1",
        email="dev-user-1@dev.local",
    )


@pytest.fixture
def redis_client():
    return fakeredis.aioredis.FakeRedis(decode_responses=True)


@pytest.fixture
def limiter(redis_client, monkeypatch: pytest.MonkeyPatch) -> TokenBucketRateLimiter:
    from app.services.redis_client import RedisClient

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

    client = RedisClient.__new__(RedisClient)
    client._client = redis_client
    monkeypatch.setattr(client.client, "eval", fake_eval)
    return TokenBucketRateLimiter(client, limit=5, window_seconds=60)


@pytest.fixture
def test_app(user: UserContext, limiter: TokenBucketRateLimiter, monkeypatch: pytest.MonkeyPatch):
    app = FastAPI()
    app.add_middleware(RateLimitHeaderMiddleware)
    register_exception_handlers(app)

    async def override_user() -> UserContext:
        return user

    async def fake_pipeline(**_kwargs):
        yield SSEMessage(
            event=TranslateEventType.TELEMETRY.value,
            data=_telemetry().model_dump(mode="json"),
        )
        yield SSEMessage(event=TranslateEventType.DONE.value, data={"translation_id": "abc"})

    app.dependency_overrides[get_current_user] = override_user
    app.dependency_overrides[get_rate_limiter] = lambda: limiter
    app.dependency_overrides[get_settings] = _get_test_settings
    app.dependency_overrides[get_classifier] = lambda: MagicMock()
    app.dependency_overrides[get_retriever] = lambda: MagicMock()
    app.dependency_overrides[get_translator] = lambda: MagicMock()
    app.dependency_overrides[get_embedder] = lambda: MagicMock()
    app.dependency_overrides[get_vector_store] = lambda: MagicMock()
    monkeypatch.setattr(
        "app.api.v1.routes.translate.run_translate_pipeline",
        fake_pipeline,
    )

    app.include_router(translate_router, prefix="/api/v1")
    return app


def test_translate_route_streams_sse(test_app: FastAPI) -> None:
    client = TestClient(test_app)
    response = client.post(
        "/api/v1/translate",
        json={"input_text": "It's fine, go ahead", "mode": Mode.SUBTEXT_LENS.value},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: telemetry" in response.text
    assert "event: done" in response.text


def test_translate_route_returns_429_when_rate_limited(test_app: FastAPI) -> None:
    client = TestClient(test_app)

    for _ in range(5):
        assert client.post(
            "/api/v1/translate",
            json={"input_text": "hello", "mode": Mode.SUBTEXT_LENS.value},
        ).status_code == 200

    response = client.post(
        "/api/v1/translate",
        json={"input_text": "hello", "mode": Mode.SUBTEXT_LENS.value},
    )
    assert response.status_code == 429
    assert response.json()["error"] == "rate_limit_exceeded"


def _telemetry() -> ClassificationTelemetry:
    return ClassificationTelemetry(
        primary_emotion=PrimaryEmotion.NEUTRAL,
        urgency=3,
        passive_aggression_score=2,
        underlying_need=UnderlyingNeed.CLARITY,
        confidence=0.7,
    )


def _get_test_settings() -> Settings:
    return Settings.model_construct(
        rate_limit_requests=5,
        rate_limit_window_seconds=60,
        trust_proxy=False,
    )
