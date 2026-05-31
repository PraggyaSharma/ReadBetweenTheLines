import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.routes.profile import (
    get_embedder,
    get_vector_store,
)
from app.api.v1.routes.profile import (
    router as profile_router,
)
from app.dependencies import UserContext, get_current_user
from app.exception_handlers import register_exception_handlers
from app.rag.embedder import Embedder
from app.rag.vector_store import VectorStore


@pytest.fixture
def user() -> UserContext:
    return UserContext(
        user_id=uuid.uuid4(),
        clerk_id="dev-user-1",
        email="dev-user-1@dev.local",
    )


@pytest.fixture
def mock_profile_store(monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    store: dict[str, object] = {
        "context_notes": None,
        "updated_at": None,
    }

    async def fake_get_profile(_session, user_id: uuid.UUID):
        if store["context_notes"] is None and store["updated_at"] is None:
            return None

        class FakeProfile:
            def __init__(self) -> None:
                self.user_id = user_id
                self.context_notes = store["context_notes"]
                self.updated_at = store["updated_at"]

        return FakeProfile()

    async def fake_upsert_profile(_session, user_id: uuid.UUID, context_notes: str | None):
        store["context_notes"] = context_notes
        store["updated_at"] = datetime.now(UTC)

        class FakeProfile:
            def __init__(self) -> None:
                self.user_id = user_id
                self.context_notes = context_notes
                self.updated_at = store["updated_at"]

        return FakeProfile()

    ingest_mock = AsyncMock()
    monkeypatch.setattr("app.api.v1.routes.profile.get_profile", fake_get_profile)
    monkeypatch.setattr("app.api.v1.routes.profile.upsert_profile", fake_upsert_profile)
    monkeypatch.setattr("app.api.v1.routes.profile.ingest_profile_notes", ingest_mock)

    store["ingest_mock"] = ingest_mock
    return store


@pytest.fixture
def test_app(user: UserContext, mock_profile_store: dict[str, object]) -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    async def override_user() -> UserContext:
        return user

    app.dependency_overrides[get_current_user] = override_user
    app.dependency_overrides[get_embedder] = lambda: Embedder(api_key="test-key")
    app.dependency_overrides[get_vector_store] = lambda: VectorStore(persist_dir=":memory:")
    app.include_router(profile_router, prefix="/api/v1")
    return app


def test_get_profile_empty(test_app: FastAPI) -> None:
    client = TestClient(test_app)
    response = client.get("/api/v1/profile")
    assert response.status_code == 200
    body = response.json()
    assert body["context_notes"] is None
    assert body["updated_at"] is None


def test_put_profile_saves_and_ingests(
    test_app: FastAPI,
    mock_profile_store: dict[str, object],
) -> None:
    client = TestClient(test_app)
    notes = "Partner works night shifts and prefers direct communication."

    response = client.put("/api/v1/profile", json={"context_notes": notes})
    assert response.status_code == 200
    body = response.json()
    assert body["context_notes"] == notes
    assert body["updated_at"] is not None

    ingest_mock = mock_profile_store["ingest_mock"]
    assert ingest_mock.await_count == 1


def test_put_profile_empty_string_clears_notes(
    test_app: FastAPI,
    mock_profile_store: dict[str, object],
) -> None:
    client = TestClient(test_app)
    client.put("/api/v1/profile", json={"context_notes": "Some notes"})

    response = client.put("/api/v1/profile", json={"context_notes": ""})
    assert response.status_code == 200
    assert response.json()["context_notes"] is None

    ingest_mock = mock_profile_store["ingest_mock"]
    assert ingest_mock.await_count == 2
    last_call = ingest_mock.await_args_list[-1]
    assert last_call.args[1] == ""


def test_put_profile_rejects_over_limit(test_app: FastAPI) -> None:
    client = TestClient(test_app)
    response = client.put("/api/v1/profile", json={"context_notes": "x" * 5001})
    assert response.status_code == 422
