import pytest
from pydantic import ValidationError

from app.schemas.telemetry import ClassificationTelemetry, PrimaryEmotion, UnderlyingNeed


def test_classification_telemetry_valid() -> None:
    telemetry = ClassificationTelemetry(
        primary_emotion=PrimaryEmotion.ANXIETY,
        urgency=7,
        passive_aggression_score=3,
        underlying_need=UnderlyingNeed.REASSURANCE,
        confidence=0.82,
    )
    assert telemetry.urgency == 7


def test_classification_telemetry_rejects_urgency_out_of_range() -> None:
    with pytest.raises(ValidationError) as exc_info:
        ClassificationTelemetry(
            primary_emotion=PrimaryEmotion.ANGER,
            urgency=11,
            passive_aggression_score=5,
            underlying_need=UnderlyingNeed.CLARITY,
            confidence=0.5,
        )

    errors = exc_info.value.errors()
    assert any(error["loc"] == ("urgency",) for error in errors)
