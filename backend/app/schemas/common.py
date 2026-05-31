from enum import StrEnum

from pydantic import BaseModel, Field


class Mode(StrEnum):
    SUBTEXT_LENS = "subtext_lens"
    BREVITY_BRIDGE = "brevity_bridge"


class TranslateEventType(StrEnum):
    """SSE event types for the translate stream (Part 7)."""

    TELEMETRY = "telemetry"
    TOKEN = "token"
    DONE = "done"
    ERROR = "error"


class ErrorResponse(BaseModel):
    error: str
    message: str
    request_id: str | None = None
    details: list[dict[str, object]] | None = None


class HealthCheckResponse(BaseModel):
    status: str
    service: str
    checks: dict[str, str] = Field(default_factory=dict)
