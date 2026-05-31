import asyncio
import uuid
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.agents.base import ClassifierError
from app.rag.retriever import RetrievedContext
from app.schemas.common import Mode, TranslateEventType
from app.schemas.telemetry import ClassificationTelemetry, PrimaryEmotion, UnderlyingNeed
from app.schemas.translate import TranslateRequest
from app.services.translate_pipeline import SSEMessage, format_sse, run_translate_pipeline


def _telemetry(*, safety_flag: bool = False) -> ClassificationTelemetry:
    return ClassificationTelemetry(
        primary_emotion=PrimaryEmotion.ANXIETY,
        urgency=7,
        passive_aggression_score=5,
        underlying_need=UnderlyingNeed.REASSURANCE,
        confidence=0.82,
        safety_flag=safety_flag,
        safety_reason="Contains explicit threat" if safety_flag else None,
    )


def _request() -> TranslateRequest:
    return TranslateRequest(input_text="It's fine, go ahead", mode=Mode.SUBTEXT_LENS)


async def _collect_events(**kwargs) -> list[SSEMessage]:
    events: list[SSEMessage] = []
    async for event in run_translate_pipeline(**kwargs):
        events.append(event)
    return events


@pytest.fixture
def classifier() -> MagicMock:
    mock = MagicMock()
    mock.classify = AsyncMock(return_value=_telemetry())
    return mock


@pytest.fixture
def retriever() -> MagicMock:
    mock = MagicMock()
    mock.retrieve = AsyncMock(return_value=RetrievedContext(chunks=["Partner works night shifts"]))
    return mock


@pytest.fixture
def translator() -> MagicMock:
    async def stream(*_args, **_kwargs) -> AsyncGenerator[str, None]:
        for token in ["They ", "likely ", "meant ", "reassurance", "."]:
            yield token

    mock = MagicMock()
    mock.translate_stream = stream
    return mock


@pytest.mark.asyncio
async def test_rag_disabled_skips_retrieve_and_ingest(
    classifier: MagicMock,
    retriever: MagicMock,
    translator: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.translate_pipeline.get_settings",
        lambda: MagicMock(rag_enabled=False),
    )
    translation_id = uuid.uuid4()
    monkeypatch.setattr(
        "app.services.translate_pipeline._persist_translation",
        AsyncMock(return_value=translation_id),
    )
    ingest = AsyncMock()
    monkeypatch.setattr(
        "app.services.translate_pipeline._ingest_completed_translation",
        ingest,
    )

    events = await _collect_events(
        user_id=uuid.uuid4(),
        request=_request(),
        classifier=classifier,
        retriever=retriever,
        translator=translator,
    )

    assert events[-1].event == TranslateEventType.DONE.value
    retriever.retrieve.assert_not_awaited()
    ingest.assert_not_awaited()


@pytest.mark.asyncio
async def test_pipeline_streams_telemetry_tokens_done(
    classifier: MagicMock,
    retriever: MagicMock,
    translator: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    translation_id = uuid.uuid4()
    monkeypatch.setattr(
        "app.services.translate_pipeline._persist_translation",
        AsyncMock(return_value=translation_id),
    )
    ingest = AsyncMock()
    monkeypatch.setattr(
        "app.services.translate_pipeline._ingest_completed_translation",
        ingest,
    )

    events = await _collect_events(
        user_id=uuid.uuid4(),
        request=_request(),
        classifier=classifier,
        retriever=retriever,
        translator=translator,
        embedder=MagicMock(),
        vector_store=MagicMock(),
    )

    assert [event.event for event in events] == [
        TranslateEventType.TELEMETRY.value,
        TranslateEventType.TOKEN.value,
        TranslateEventType.TOKEN.value,
        TranslateEventType.TOKEN.value,
        TranslateEventType.TOKEN.value,
        TranslateEventType.TOKEN.value,
        TranslateEventType.DONE.value,
    ]
    assert events[0].data["primary_emotion"] == "anxiety"
    assert events[1].data["delta"] == "They "
    assert events[-1].data["translation_id"] == str(translation_id)
    ingest.assert_awaited_once()


@pytest.mark.asyncio
async def test_safety_flag_skips_tokens(
    classifier: MagicMock,
    retriever: MagicMock,
    translator: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    classifier.classify.return_value = _telemetry(safety_flag=True)
    translation_id = uuid.uuid4()
    persist = AsyncMock(return_value=translation_id)
    monkeypatch.setattr("app.services.translate_pipeline._persist_translation", persist)
    ingest = AsyncMock()
    monkeypatch.setattr(
        "app.services.translate_pipeline._ingest_completed_translation",
        ingest,
    )

    events = await _collect_events(
        user_id=uuid.uuid4(),
        request=_request(),
        classifier=classifier,
        retriever=retriever,
        translator=translator,
        embedder=MagicMock(),
        vector_store=MagicMock(),
    )

    assert [event.event for event in events] == [
        TranslateEventType.TELEMETRY.value,
        TranslateEventType.DONE.value,
    ]
    assert TranslateEventType.TOKEN.value not in [event.event for event in events]
    persist.assert_awaited_once()
    assert persist.await_args.kwargs["safety_flag"] is True
    ingest.assert_not_awaited()


@pytest.mark.asyncio
async def test_parallel_classify_and_retrieve(
    classifier: MagicMock,
    retriever: MagicMock,
    translator: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def slow_classify(*_args, **_kwargs) -> ClassificationTelemetry:
        await asyncio.sleep(0.2)
        return _telemetry()

    async def fast_retrieve(*_args, **_kwargs) -> RetrievedContext:
        await asyncio.sleep(0.01)
        return RetrievedContext()

    classifier.classify = slow_classify
    retriever.retrieve = fast_retrieve
    monkeypatch.setattr(
        "app.services.translate_pipeline._persist_translation",
        AsyncMock(return_value=uuid.uuid4()),
    )
    monkeypatch.setattr(
        "app.services.translate_pipeline._ingest_completed_translation",
        AsyncMock(),
    )

    import time

    started = time.perf_counter()
    await _collect_events(
        user_id=uuid.uuid4(),
        request=_request(),
        classifier=classifier,
        retriever=retriever,
        translator=translator,
        embedder=MagicMock(),
        vector_store=MagicMock(),
    )
    elapsed = time.perf_counter() - started

    assert elapsed < 0.35


@pytest.mark.asyncio
async def test_pipeline_yields_error_on_classifier_failure(
    classifier: MagicMock,
    retriever: MagicMock,
    translator: MagicMock,
) -> None:
    classifier.classify.side_effect = ClassifierError("classifier failed")

    events = await _collect_events(
        user_id=uuid.uuid4(),
        request=_request(),
        classifier=classifier,
        retriever=retriever,
        translator=translator,
        embedder=MagicMock(),
        vector_store=MagicMock(),
    )

    assert len(events) == 1
    assert events[0].event == TranslateEventType.ERROR.value
    assert "classifier failed" in events[0].data["message"]


def test_format_sse_message() -> None:
    rendered = format_sse(SSEMessage(event="token", data={"delta": "Hi"}))
    assert rendered == 'event: token\ndata: {"delta":"Hi"}\n\n'
