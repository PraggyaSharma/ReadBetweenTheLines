from pydantic import BaseModel, Field

from app.schemas.common import Mode, TranslateEventType
from app.schemas.telemetry import ClassificationTelemetry


class TranslateRequest(BaseModel):
    input_text: str = Field(min_length=1, max_length=2000)
    mode: Mode


class TokenEventData(BaseModel):
    delta: str


class DoneEventData(BaseModel):
    translation_id: str


class ErrorEventData(BaseModel):
    message: str


class TranslateEvent(BaseModel):
    """Discriminated SSE payload helper for Part 7."""

    event: TranslateEventType
    data: ClassificationTelemetry | TokenEventData | DoneEventData | ErrorEventData
