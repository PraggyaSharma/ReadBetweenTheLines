from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class HistoryItemResponse(BaseModel):
    id: str
    mode: str
    input_text: str
    output_text: str | None
    telemetry: dict[str, Any]
    safety_flag: bool
    created_at: datetime


class HistoryListResponse(BaseModel):
    items: list[HistoryItemResponse]
    limit: int


class HistoryQueryParams(BaseModel):
    limit: int = Field(default=20, ge=1, le=100)
