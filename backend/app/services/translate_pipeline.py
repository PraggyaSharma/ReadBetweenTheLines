import asyncio
import json
import logging
import time
import uuid
from collections.abc import AsyncGenerator
from dataclasses import dataclass
from typing import Any

from app.agents.base import ClassifierError, TranslatorError
from app.agents.classifier import ClassifierAgent
from app.agents.translator import TranslatorAgent
from app.config import get_settings, resolved_llm_provider
from app.db.repositories.translation_repo import create_translation
from app.db.session import AsyncSessionLocal
from app.llm_errors import LLMQuotaError
from app.logging_config import get_request_id
from app.rag.embedder import EmbedderProtocol, create_embedder
from app.rag.ingest import ingest_translation
from app.rag.retriever import RetrievedContext, Retriever
from app.rag.vector_store import VectorStore
from app.schemas.common import TranslateEventType
from app.schemas.telemetry import ClassificationTelemetry
from app.schemas.translate import TranslateRequest
from app.services.gemini_errors import as_quota_error, quota_user_message
from app.services.safety_fallback import build_safety_fallback_message

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class SSEMessage:
    event: str
    data: dict[str, Any]


def format_sse(message: SSEMessage) -> str:
    payload = json.dumps(message.data, separators=(",", ":"), default=str)
    return f"event: {message.event}\ndata: {payload}\n\n"


async def _persist_translation(
    *,
    user_id: uuid.UUID,
    request: TranslateRequest,
    telemetry: ClassificationTelemetry,
    output_text: str | None,
    safety_flag: bool,
) -> uuid.UUID:
    async with AsyncSessionLocal() as session:
        try:
            translation = await create_translation(
                session,
                user_id=user_id,
                mode=request.mode.value,
                input_text=request.input_text,
                telemetry=telemetry.model_dump(mode="json"),
                output_text=output_text,
                safety_flag=safety_flag,
            )
            await session.commit()
            return translation.id
        except Exception:
            await session.rollback()
            raise


async def _ingest_completed_translation(
    *,
    user_id: uuid.UUID,
    translation_id: uuid.UUID,
    input_text: str,
    output_text: str,
    embedder: EmbedderProtocol,
    vector_store: VectorStore,
) -> None:
    try:
        await ingest_translation(
            user_id,
            translation_id,
            input_text,
            output_text,
            embedder=embedder,
            vector_store=vector_store,
        )
        logger.info(
            "translation_ingest_complete translation_id=%s user_id=%s",
            translation_id,
            user_id,
        )
    except Exception:
        logger.exception(
            "translation_ingest_failed translation_id=%s user_id=%s",
            translation_id,
            user_id,
        )


async def run_translate_pipeline(
    *,
    user_id: uuid.UUID,
    request: TranslateRequest,
    classifier: ClassifierAgent,
    retriever: Retriever,
    translator: TranslatorAgent,
    embedder: EmbedderProtocol | None = None,
    vector_store: VectorStore | None = None,
) -> AsyncGenerator[SSEMessage, None]:
    pipeline_started = time.perf_counter()
    request_id = get_request_id() or "-"
    settings = get_settings()
    rag_enabled = settings.rag_enabled

    if rag_enabled:
        if embedder is None:
            embedder = create_embedder(settings)
        if vector_store is None:
            vector_store = VectorStore(persist_dir=settings.chroma_persist_dir)

    try:

        async def timed_classify() -> tuple[ClassificationTelemetry, float]:
            started = time.perf_counter()
            telemetry = await classifier.classify(request.input_text, request.mode)
            return telemetry, (time.perf_counter() - started) * 1000

        async def timed_retrieve() -> tuple[RetrievedContext, float]:
            started = time.perf_counter()
            context = await retriever.retrieve(user_id, request.input_text, k=2)
            return context, (time.perf_counter() - started) * 1000

        if rag_enabled:
            (telemetry, classify_ms), (context, retrieve_ms) = await asyncio.gather(
                timed_classify(),
                timed_retrieve(),
            )
        else:
            telemetry, classify_ms = await timed_classify()
            context = RetrievedContext()
            retrieve_ms = 0.0
            logger.info(
                "translate_stage_complete stage=classify_only rag_disabled=true request_id=%s",
                request_id,
            )

        logger.info(
            "translate_stage_complete stage=classify_retrieve classify_ms=%.1f "
            "retrieve_ms=%.1f request_id=%s",
            classify_ms,
            retrieve_ms,
            request_id,
        )

        yield SSEMessage(
            event=TranslateEventType.TELEMETRY.value,
            data=telemetry.model_dump(mode="json"),
        )

        if telemetry.safety_flag:
            fallback_text = build_safety_fallback_message(telemetry)
            translation_id = await _persist_translation(
                user_id=user_id,
                request=request,
                telemetry=telemetry,
                output_text=fallback_text,
                safety_flag=True,
            )
            total_ms = (time.perf_counter() - pipeline_started) * 1000
            logger.info(
                "translate_stage_complete stage=safety_fallback total_ms=%.1f "
                "translation_id=%s request_id=%s",
                total_ms,
                translation_id,
                request_id,
            )
            yield SSEMessage(
                event=TranslateEventType.DONE.value,
                data={"translation_id": str(translation_id)},
            )
            return

        output_parts: list[str] = []
        ttft_ms: float | None = None
        stream_started = time.perf_counter()

        async for token in translator.translate_stream(
            request.input_text,
            request.mode,
            telemetry,
            context,
        ):
            if ttft_ms is None:
                ttft_ms = (time.perf_counter() - stream_started) * 1000
                logger.info(
                    "translate_stage_complete stage=translator_ttft ttft_ms=%.1f request_id=%s",
                    ttft_ms,
                    request_id,
                )
            output_parts.append(token)
            yield SSEMessage(
                event=TranslateEventType.TOKEN.value,
                data={"delta": token},
            )

        output_text = "".join(output_parts)
        translation_id = await _persist_translation(
            user_id=user_id,
            request=request,
            telemetry=telemetry,
            output_text=output_text,
            safety_flag=False,
        )

        if rag_enabled and embedder is not None and vector_store is not None:
            await _ingest_completed_translation(
                user_id=user_id,
                translation_id=translation_id,
                input_text=request.input_text,
                output_text=output_text,
                embedder=embedder,
                vector_store=vector_store,
            )

        total_ms = (time.perf_counter() - pipeline_started) * 1000
        logger.info(
            "translate_stage_complete stage=done classify_ms=%.1f retrieve_ms=%.1f "
            "ttft_ms=%s total_ms=%.1f translation_id=%s request_id=%s",
            classify_ms,
            retrieve_ms,
            f"{ttft_ms:.1f}" if ttft_ms is not None else "n/a",
            total_ms,
            translation_id,
            request_id,
        )
        yield SSEMessage(
            event=TranslateEventType.DONE.value,
            data={"translation_id": str(translation_id)},
        )

    except LLMQuotaError as exc:
        logger.warning(
            "translate_pipeline_quota_exceeded retry_after=%s request_id=%s",
            exc.retry_after_seconds,
            request_id,
        )
        yield SSEMessage(
            event=TranslateEventType.ERROR.value,
            data={
                "message": quota_user_message(
                    exc.retry_after_seconds,
                    provider=resolved_llm_provider(settings),
                )
            },
        )
    except (ClassifierError, TranslatorError) as exc:
        quota_error = as_quota_error(exc)
        if quota_error is not None:
            yield SSEMessage(
                event=TranslateEventType.ERROR.value,
                data={
                    "message": quota_user_message(
                        quota_error.retry_after_seconds,
                        provider=resolved_llm_provider(settings),
                    )
                },
            )
            return
        logger.exception(
            "translate_pipeline_failed error=%s request_id=%s",
            exc,
            request_id,
        )
        yield SSEMessage(
            event=TranslateEventType.ERROR.value,
            data={"message": str(exc)},
        )
    except Exception as exc:
        logger.exception(
            "translate_pipeline_unhandled error=%s request_id=%s",
            exc,
            request_id,
        )
        yield SSEMessage(
            event=TranslateEventType.ERROR.value,
            data={"message": "Translation failed unexpectedly."},
        )
