from typing import Protocol

from app.schemas.common import Mode
from app.schemas.telemetry import ClassificationTelemetry


class ClassifierError(Exception):
    """Raised when the classifier agent fails after retries or times out."""


class LLMParseError(Exception):
    """Raised when structured output parsing fails."""


class SafetyBlockedError(Exception):
    """Raised when translation is blocked due to classifier safety flag."""


class TranslatorError(Exception):
    """Raised when the translator agent fails or times out."""


class AgentProtocol(Protocol):
    async def classify(self, input_text: str, mode: Mode) -> ClassificationTelemetry: ...
