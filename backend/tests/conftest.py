import pytest

from app.config import get_settings


@pytest.fixture(autouse=True)
def _enable_rag_in_tests(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests assume RAG is on unless a case explicitly disables it."""
    monkeypatch.setenv("RAG_ENABLED", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
