from enum import StrEnum

from pydantic import BaseModel, Field


class PrimaryEmotion(StrEnum):
    JOY = "joy"
    SADNESS = "sadness"
    ANGER = "anger"
    FEAR = "fear"
    SURPRISE = "surprise"
    DISGUST = "disgust"
    NEUTRAL = "neutral"
    ANXIETY = "anxiety"


class UnderlyingNeed(StrEnum):
    REASSURANCE = "reassurance"
    SPACE = "space"
    ACKNOWLEDGMENT = "acknowledgment"
    CLARITY = "clarity"
    CONNECTION = "connection"


class ClassificationTelemetry(BaseModel):
    primary_emotion: PrimaryEmotion
    urgency: int = Field(ge=1, le=10)
    passive_aggression_score: int = Field(ge=1, le=10)
    underlying_need: UnderlyingNeed
    safety_flag: bool = False
    safety_reason: str | None = None
    confidence: float = Field(ge=0.0, le=1.0)
