import logging
from pathlib import Path

from app.agents.base import ClassifierError, LLMParseError
from app.config import Settings, get_settings, require_llm_api_key
from app.llm_errors import LLMQuotaError
from app.schemas.common import Mode
from app.schemas.telemetry import ClassificationTelemetry
from app.services.llm_client import LLMClientProtocol, create_llm_client

logger = logging.getLogger(__name__)

REPAIR_PROMPT = (
    "Your previous response failed schema validation. "
    "Return ONLY a valid JSON object that matches the ClassificationTelemetry schema. "
    "Use exact enum values for primary_emotion and underlying_need. "
    "Ensure urgency and passive_aggression_score are integers from 1 to 10, "
    "and confidence is a float from 0.0 to 1.0."
)

MODE_HINTS: dict[Mode, str] = {
    Mode.SUBTEXT_LENS: (
        "Mode: subtext_lens. Watch for indirectness, passive aggression, "
        "and unstated emotional needs behind polite or vague phrasing."
    ),
    Mode.BREVITY_BRIDGE: (
        "Mode: brevity_bridge. Watch for neutral or terse tone that may be "
        "mistaken as coldness; low word count does not mean low care."
    ),
}


class ClassifierAgent:
    def __init__(
        self,
        llm_client: LLMClientProtocol | None = None,
        settings: Settings | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._prompt_path = Path(self._settings.classifier_prompt_path)
        self._model = self._settings.classifier_model
        self._max_retries = self._settings.classifier_max_retries

        if llm_client is not None:
            self._llm_client = llm_client
        else:
            try:
                require_llm_api_key(self._settings)
            except ValueError as exc:
                raise ClassifierError(str(exc)) from exc
            self._llm_client = create_llm_client(
                self._settings,
                timeout_seconds=self._settings.classifier_timeout_seconds,
            )

    def _load_prompt(self) -> str:
        if not self._prompt_path.is_file():
            raise ClassifierError(f"Classifier prompt not found: {self._prompt_path}")
        return self._prompt_path.read_text(encoding="utf-8").strip()

    async def classify(self, input_text: str, mode: Mode) -> ClassificationTelemetry:
        system_prompt = self._load_prompt()
        mode_hint = MODE_HINTS[mode]
        messages: list[dict[str, str]] = [
            {
                "role": "system",
                "content": f"{system_prompt}\n\n{mode_hint}",
            },
            {"role": "user", "content": input_text},
        ]

        last_error: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                result = await self._llm_client.parse_structured(
                    model=self._model,
                    messages=messages,
                    response_format=ClassificationTelemetry,
                    temperature=0.0,
                )
                logger.info(
                    "classifier_success mode=%s attempt=%d latency_ms=%.1f total_tokens=%d",
                    mode.value,
                    attempt + 1,
                    result.latency_ms,
                    result.total_tokens,
                )
                return result.parsed
            except LLMQuotaError:
                raise
            except LLMParseError as exc:
                last_error = exc
                logger.warning(
                    "classifier_parse_failed mode=%s attempt=%d error=%s",
                    mode.value,
                    attempt + 1,
                    exc,
                )
                if attempt >= self._max_retries:
                    break
                messages.append({"role": "assistant", "content": str(exc)})
                messages.append({"role": "user", "content": REPAIR_PROMPT})

        raise ClassifierError(
            f"Classifier failed after {self._max_retries + 1} attempts: {last_error}"
        ) from last_error
