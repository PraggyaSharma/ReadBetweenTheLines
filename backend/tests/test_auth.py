from types import SimpleNamespace

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.dependencies import DEFAULT_USER_ID, USER_ID_HEADER, UserContext, get_current_user
from app.exception_handlers import register_exception_handlers
from app.middleware.request_id import RequestIdMiddleware


def _build_auth_app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(RequestIdMiddleware)
    register_exception_handlers(app)

    @app.get("/protected")
    async def protected(user: UserContext = Depends(get_current_user)) -> dict[str, str]:
        return {"clerk_id": user.clerk_id, "email": user.email}

    return app


def _fake_user(user_id: str, user_email: str):
    return SimpleNamespace(
        id="550e8400-e29b-41d4-a716-446655440000",
        clerk_id=user_id,
        email=user_email,
    )


def test_default_user_without_headers(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.config import get_settings

    get_settings.cache_clear()

    async def fake_get_or_create_user(_session, *, clerk_id: str, email: str):
        return _fake_user(clerk_id, email)

    monkeypatch.setattr("app.dependencies.get_or_create_user", fake_get_or_create_user)

    client = TestClient(_build_auth_app())
    response = client.get("/protected")

    assert response.status_code == 200
    assert response.json()["clerk_id"] == DEFAULT_USER_ID

    get_settings.cache_clear()


def test_custom_user_via_header(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.config import get_settings

    get_settings.cache_clear()

    async def fake_get_or_create_user(_session, *, clerk_id: str, email: str):
        return _fake_user(clerk_id, email)

    monkeypatch.setattr("app.dependencies.get_or_create_user", fake_get_or_create_user)

    client = TestClient(_build_auth_app())
    response = client.get("/protected", headers={USER_ID_HEADER: "demo-user"})

    assert response.status_code == 200
    assert response.json()["clerk_id"] == "demo-user"

    get_settings.cache_clear()
