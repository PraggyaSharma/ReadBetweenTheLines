import uuid
from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.routes.me import router as me_router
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

    class FakeUser:
        def __init__(self) -> None:
            self.id = user.user_id
            self.email = user.email
            self.created_at = datetime(2026, 1, 15, tzinfo=UTC)

    async def fake_get_user_record(_session, _user_id: uuid.UUID) -> FakeUser:
        return FakeUser()

    monkeypatch.setattr("app.api.v1.routes.me.get_user_record", fake_get_user_record)
    app.dependency_overrides[get_current_user] = override_user
    app.include_router(me_router, prefix="/api/v1")
    return app


def test_get_me_returns_user_info(test_app: FastAPI, user: UserContext) -> None:
    client = TestClient(test_app)
    response = client.get("/api/v1/me")
    assert response.status_code == 200
    body = response.json()
    assert body["user_id"] == str(user.user_id)
    assert body["email"] == user.email
    assert body["created_at"] is not None
