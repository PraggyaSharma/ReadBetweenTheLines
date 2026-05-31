import asyncio
import json
import logging
import time
from collections.abc import AsyncGenerator
from pathlib import Path

from app.agents.base import SafetyBlockedError, TranslatorError
from app.config import Settings, get_settings, require_llm_api_key
from app.llm_errors import LLMQuotaError
from app.rag.retriever import RetrievedContext
from app.schemas.common import Mode
from app.schemas.telemetry import ClassificationTelemetry
from app.services.llm_client import LLMClientProtocol, create_llm_client

logger = logging.getLogger(__name__)

USER_MESSAGE_TEMPLATE = """Mode: {mode}

Message to translate:
{input_text}

Classifier telemetry (JSON):
{telemetry_json}

Relationship context:
{context_block}
"""


class TranslatorAgent:
    def __init__(
        self,
        llm_client: LLMClientProtocol | None = None,
        settings: Settings | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._model = self._settings.translator_model
        self._temperature = self._settings.translator_temperature
        self._timeout_seconds = self._settings.translator_timeout_seconds
        self._prompt_paths: dict[Mode, Path] = {
            Mode.SUBTEXT_LENS: Path(self._settings.translator_subtext_lens_prompt_path),
            Mode.BREVITY_BRIDGE: Path(self._settings.translator_brevity_bridge_prompt_path),
        }

        if llm_client is not None:
            self._llm_client = llm_client
        else:
            try:
                require_llm_api_key(self._settings)
            except ValueError as exc:
                raise TranslatorError(str(exc)) from exc
            self._llm_client = create_llm_client(
                self._settings,
                timeout_seconds=self._timeout_seconds,
            )

    def _load_prompt(self, mode: Mode) -> str:
        prompt_path = self._prompt_paths[mode]
        if not prompt_path.is_file():
            raise TranslatorError(f"Translator prompt not found: {prompt_path}")
        return prompt_path.read_text(encoding="utf-8").strip()

    def _build_user_message(
        self,
        *,
        input_text: str,
        mode: Mode,
        telemetry: ClassificationTelemetry,
        context: RetrievedContext,
    ) -> str:
        if context.chunks:
            context_block = "\n".join(f"- {chunk}" for chunk in context.chunks)
        else:
            context_block = "No relationship context available."

        return USER_MESSAGE_TEMPLATE.format(
            mode=mode.value,
            input_text=input_text,
            telemetry_json=json.dumps(telemetry.model_dump(mode="json"), indent=2),
            context_block=context_block,
        )

    async def translate_stream(
        self,
        input_text: str,
        mode: Mode,
        telemetry: ClassificationTelemetry,
        context: RetrievedContext,
    ) -> AsyncGenerator[str, None]:
        if telemetry.safety_flag:
            reason = telemetry.safety_reason or "Content flagged by safety guardrails"
            raise SafetyBlockedError(reason)

        system_prompt = self._load_prompt(mode)
        user_message = self._build_user_message(
            input_text=input_text,
            mode=mode,
            telemetry=telemetry,
            context=context,
        )
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]

        started = time.perf_counter()
        first_token = True
        token_count = 0

        try:
            async with asyncio.timeout(self._timeout_seconds):
                async for token in self._llm_client.stream_chat(
                    model=self._model,
                    messages=messages,
                    temperature=self._temperature,
                ):
                    if first_token:
                        ttft_ms = (time.perf_counter() - started) * 1000
                        logger.info(
                            "translator_ttft mode=%s ttft_ms=%.1f model=%s",
                            mode.value,
                            ttft_ms,
                            self._model,
                        )
                        first_token = False
                    token_count += 1
                    yield token
        except TimeoutError as exc:
            raise TranslatorError(
                f"Translator stream exceeded {self._timeout_seconds}s timeout"
            ) from exc
        except LLMQuotaError:
            raise
        except Exception as exc:
            raise TranslatorError(f"Translator stream failed: {exc}") from exc
        finally:
            total_ms = (time.perf_counter() - started) * 1000
            logger.info(
                "translator_stream_complete mode=%s tokens=%d total_ms=%.1f",
                mode.value,
                token_count,
                total_ms,
            )
