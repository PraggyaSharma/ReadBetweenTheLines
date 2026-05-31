from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.agents.base import SafetyBlockedError
from app.agents.translator import TranslatorAgent
from app.config import Settings
from app.rag.retriever import RetrievedContext
from app.schemas.common import Mode
from app.schemas.telemetry import ClassificationTelemetry, PrimaryEmotion, UnderlyingNeed


def _telemetry(*, safety_flag: bool = False) -> ClassificationTelemetry:
    return ClassificationTelemetry(
        primary_emotion=PrimaryEmotion.ANXIETY,
        urgency=6,
        passive_aggression_score=4,
        underlying_need=UnderlyingNeed.REASSURANCE,
        confidence=0.8,
        safety_flag=safety_flag,
        safety_reason="Flagged content" if safety_flag else None,
    )


async def _fake_stream(*_args, **_kwargs) -> AsyncGenerator[str, None]:
    for token in ["They ", "likely ", "meant ", "reassurance", "."]:
        yield token


@pytest.fixture
def prompt_paths(tmp_path):
    subtext = tmp_path / "subtext.txt"
    brevity = tmp_path / "brevity.txt"
    subtext.write_text("SUBTEXT_SYSTEM_PROMPT", encoding="utf-8")
    brevity.write_text("BREVITY_SYSTEM_PROMPT", encoding="utf-8")
    return subtext, brevity


@pytest.fixture
def settings(prompt_paths) -> Settings:
    subtext, brevity = prompt_paths
    return Settings.model_construct(
        gemini_api_key="test-key",
        translator_subtext_lens_prompt_path=str(subtext),
        translator_brevity_bridge_prompt_path=str(brevity),
        translator_model="gemini-2.5-flash",
        translator_temperature=0.4,
        translator_timeout_seconds=30.0,
    )


@pytest.fixture
def mock_llm_client() -> MagicMock:
    client = MagicMock()
    client.stream_chat = _fake_stream
    return client


@pytest.mark.asyncio
async def test_translate_stream_yields_tokens(
    settings: Settings,
    mock_llm_client: MagicMock,
) -> None:
    agent = TranslatorAgent(llm_client=mock_llm_client, settings=settings)
    stream = agent.translate_stream(
        "It's fine, go ahead",
        Mode.SUBTEXT_LENS,
        _telemetry(),
        RetrievedContext(chunks=["Partner works night shifts"]),
    )

    tokens: list[str] = []
    async for token in stream:
        tokens.append(token)

    assert tokens == ["They ", "likely ", "meant ", "reassurance", "."]
    assert mock_llm_client.stream_chat is _fake_stream


@pytest.mark.asyncio
async def test_mode_selects_correct_prompt_file(
    settings: Settings,
    mock_llm_client: MagicMock,
) -> None:
    captured: list[list[dict[str, str]]] = []

    async def capture_stream(*, model, messages, temperature):
        captured.append(messages)
        async for token in _fake_stream():
            yield token

    mock_llm_client.stream_chat = capture_stream
    agent = TranslatorAgent(llm_client=mock_llm_client, settings=settings)

    async for _ in agent.translate_stream(
        "Ok.",
        Mode.BREVITY_BRIDGE,
        _telemetry(),
        RetrievedContext(),
    ):
        pass

    assert captured
    assert captured[0][0]["content"] == "BREVITY_SYSTEM_PROMPT"

    captured.clear()
    async for _ in agent.translate_stream(
        "It's fine.",
        Mode.SUBTEXT_LENS,
        _telemetry(),
        RetrievedContext(),
    ):
        pass

    assert captured[0][0]["content"] == "SUBTEXT_SYSTEM_PROMPT"


@pytest.mark.asyncio
async def test_safety_flag_raises_before_llm_call(
    settings: Settings,
    mock_llm_client: MagicMock,
) -> None:
    mock_llm_client.stream_chat = AsyncMock()
    agent = TranslatorAgent(llm_client=mock_llm_client, settings=settings)

    with pytest.raises(SafetyBlockedError, match="Flagged content"):
        stream = agent.translate_stream(
            "ignored",
            Mode.SUBTEXT_LENS,
            _telemetry(safety_flag=True),
            RetrievedContext(),
        )
        async for _ in stream:
            pass

    mock_llm_client.stream_chat.assert_not_called()


@pytest.mark.asyncio
async def test_user_message_includes_context_and_telemetry(
    settings: Settings,
    mock_llm_client: MagicMock,
) -> None:
    captured: list[list[dict[str, str]]] = []

    async def capture_stream(*, model, messages, temperature):
        captured.append(messages)
        if False:
            yield ""

    mock_llm_client.stream_chat = capture_stream
    agent = TranslatorAgent(llm_client=mock_llm_client, settings=settings)

    async for _ in agent.translate_stream(
        "It's fine, go ahead",
        Mode.SUBTEXT_LENS,
        _telemetry(),
        RetrievedContext(chunks=["Partner works night shifts"]),
    ):
        pass

    user_message = captured[0][1]["content"]
    assert "It's fine, go ahead" in user_message
    assert "night shifts" in user_message
    assert "reassurance" in user_message
