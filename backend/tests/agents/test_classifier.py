from unittest.mock import AsyncMock, MagicMock

import pytest

from app.agents.base import ClassifierError, LLMParseError
from app.agents.classifier import ClassifierAgent
from app.config import Settings
from app.schemas.common import Mode
from app.schemas.telemetry import ClassificationTelemetry, PrimaryEmotion, UnderlyingNeed
from app.services.llm_client import LLMClient, ParsedCompletion


def _telemetry(**overrides: object) -> ClassificationTelemetry:
    defaults = {
        "primary_emotion": PrimaryEmotion.ANXIETY,
        "urgency": 6,
        "passive_aggression_score": 4,
        "underlying_need": UnderlyingNeed.ACKNOWLEDGMENT,
        "confidence": 0.78,
        "safety_flag": False,
        "safety_reason": None,
    }
    defaults.update(overrides)
    return ClassificationTelemetry(**defaults)


def _parsed(telemetry: ClassificationTelemetry) -> ParsedCompletion[ClassificationTelemetry]:
    return ParsedCompletion(
        parsed=telemetry,
        model="gemini-2.5-flash",
        prompt_tokens=120,
        completion_tokens=40,
        total_tokens=160,
        latency_ms=250.0,
    )


@pytest.fixture
def settings(tmp_path) -> Settings:
    prompt_path = tmp_path / "classifier.txt"
    prompt_path.write_text("You are a classifier.", encoding="utf-8")
    return Settings.model_construct(
        gemini_api_key="test-key",
        classifier_prompt_path=str(prompt_path),
        classifier_model="gemini-2.5-flash",
        classifier_timeout_seconds=8.0,
        classifier_max_retries=2,
    )


@pytest.fixture
def mock_llm_client() -> MagicMock:
    client = MagicMock(spec=LLMClient)
    client.parse_structured = AsyncMock()
    return client


@pytest.mark.asyncio
async def test_classify_happy_path(
    settings: Settings,
    mock_llm_client: MagicMock,
) -> None:
    expected = _telemetry()
    mock_llm_client.parse_structured.return_value = _parsed(expected)

    agent = ClassifierAgent(llm_client=mock_llm_client, settings=settings)
    result = await agent.classify("It's fine, go ahead", Mode.SUBTEXT_LENS)

    assert result == expected
    mock_llm_client.parse_structured.assert_awaited_once()
    call_kwargs = mock_llm_client.parse_structured.await_args.kwargs
    assert call_kwargs["model"] == "gemini-2.5-flash"
    assert call_kwargs["response_format"] is ClassificationTelemetry
    assert call_kwargs["temperature"] == 0.0


@pytest.mark.asyncio
async def test_classify_safety_flag_on_abusive_input(
    settings: Settings,
    mock_llm_client: MagicMock,
) -> None:
    expected = _telemetry(
        primary_emotion=PrimaryEmotion.ANGER,
        urgency=10,
        passive_aggression_score=10,
        underlying_need=UnderlyingNeed.SPACE,
        confidence=0.95,
        safety_flag=True,
        safety_reason="Contains explicit threat of violence",
    )
    mock_llm_client.parse_structured.return_value = _parsed(expected)

    agent = ClassifierAgent(llm_client=mock_llm_client, settings=settings)
    result = await agent.classify("I will hurt you if you leave", Mode.SUBTEXT_LENS)

    assert result.safety_flag is True
    assert result.safety_reason == "Contains explicit threat of violence"


@pytest.mark.asyncio
async def test_classify_retries_on_parse_failure_then_succeeds(
    settings: Settings,
    mock_llm_client: MagicMock,
) -> None:
    expected = _telemetry()
    mock_llm_client.parse_structured.side_effect = [
        LLMParseError("invalid schema"),
        _parsed(expected),
    ]

    agent = ClassifierAgent(llm_client=mock_llm_client, settings=settings)
    result = await agent.classify("Ok.", Mode.BREVITY_BRIDGE)

    assert result == expected
    assert mock_llm_client.parse_structured.await_count == 2


@pytest.mark.asyncio
async def test_classify_raises_after_max_retries(
    settings: Settings,
    mock_llm_client: MagicMock,
) -> None:
    mock_llm_client.parse_structured.side_effect = LLMParseError("invalid schema")

    agent = ClassifierAgent(llm_client=mock_llm_client, settings=settings)

    with pytest.raises(ClassifierError, match="failed after 3 attempts"):
        await agent.classify("Hello?", Mode.BREVITY_BRIDGE)

    assert mock_llm_client.parse_structured.await_count == 3
