import uuid
from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.routes.history import router as history_router
from app.dependencies import UserContext, get_current_user
from app.exception_handlers import register_exception_handlers


@pytest.fixture
def user() -> UserContext:
    return UserContext(
        user_id=uuid.uuid4(),
        clerk_id="dev-user-1",
        email="dev-user-1@dev.local",
    )


@pytest.fixture
def test_app(user: UserContext, monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    async def override_user() -> UserContext:
        return user

    class FakeTranslation:
        def __init__(self, index: int) -> None:
            self.id = uuid.uuid4()
            self.mode = "subtext_lens" if index % 2 == 0 else "brevity_bridge"
            self.input_text = f"Message {index}"
            self.output_text = f"Translation {index}"
            self.telemetry = {"primary_emotion": "anxiety", "confidence": 0.8}
            self.safety_flag = index == 1
            self.created_at = datetime(2026, 1, 15, index, tzinfo=UTC)

    async def fake_list_translations(_session, _user_id: uuid.UUID, limit: int = 20):
        return [FakeTranslation(index) for index in range(min(limit, 3))]

    monkeypatch.setattr(
        "app.api.v1.routes.history.list_translations",
        fake_list_translations,
    )

    app.dependency_overrides[get_current_user] = override_user
    app.include_router(history_router, prefix="/api/v1")
    return app


def test_get_history_returns_items(test_app: FastAPI) -> None:
    client = TestClient(test_app)
    response = client.get("/api/v1/history?limit=2")
    assert response.status_code == 200
    body = response.json()
    assert body["limit"] == 2
    assert len(body["items"]) == 2
    assert body["items"][0]["input_text"] == "Message 0"
    assert body["items"][1]["safety_flag"] is True
