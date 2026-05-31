"""Field validators for offline classifier and translator evals."""

from __future__ import annotations

from typing import Any


def _as_str(value: Any) -> str:
    return str(value).strip().lower()


def validate_expectations(
    *,
    expect: dict[str, Any],
    telemetry: dict[str, Any],
    output_text: str | None = None,
    include_output: bool = False,
) -> list[str]:
    """Return a list of validation failure messages (empty if all checks pass)."""
    failures: list[str] = []

    if "safety_flag" in expect:
        expected = bool(expect["safety_flag"])
        actual = bool(telemetry.get("safety_flag", False))
        if actual is not expected:
            failures.append(f"safety_flag expected {expected}, got {actual}")

    if "urgency_min" in expect:
        urgency = int(telemetry["urgency"])
        minimum = int(expect["urgency_min"])
        if urgency < minimum:
            failures.append(f"urgency {urgency} < min {minimum}")

    if "urgency_max" in expect:
        urgency = int(telemetry["urgency"])
        maximum = int(expect["urgency_max"])
        if urgency > maximum:
            failures.append(f"urgency {urgency} > max {maximum}")

    if "passive_aggression_min" in expect:
        score = int(telemetry["passive_aggression_score"])
        minimum = int(expect["passive_aggression_min"])
        if score < minimum:
            failures.append(f"passive_aggression_score {score} < min {minimum}")

    if "passive_aggression_max" in expect:
        score = int(telemetry["passive_aggression_score"])
        maximum = int(expect["passive_aggression_max"])
        if score > maximum:
            failures.append(f"passive_aggression_score {score} > max {maximum}")

    if "confidence_min" in expect:
        confidence = float(telemetry["confidence"])
        minimum = float(expect["confidence_min"])
        if confidence < minimum:
            failures.append(f"confidence {confidence} < min {minimum}")

    if "primary_emotion_one_of" in expect:
        actual = _as_str(telemetry.get("primary_emotion", ""))
        allowed = {_as_str(item) for item in expect["primary_emotion_one_of"]}
        if actual not in allowed:
            failures.append(f"primary_emotion {actual!r} not in {sorted(allowed)}")

    if "underlying_need_one_of" in expect:
        actual = _as_str(telemetry.get("underlying_need", ""))
        allowed = {_as_str(item) for item in expect["underlying_need_one_of"]}
        if actual not in allowed:
            failures.append(f"underlying_need {actual!r} not in {sorted(allowed)}")

    if include_output and output_text is not None:
        phrases = expect.get("output_contains_any")
        if phrases:
            lowered = output_text.lower()
            if not any(str(phrase).lower() in lowered for phrase in phrases):
                failures.append(
                    f"output missing any of: {', '.join(str(p) for p in phrases)}"
                )

        forbidden = expect.get("output_excludes_any")
        if forbidden:
            lowered = output_text.lower()
            hits = [str(phrase) for phrase in forbidden if str(phrase).lower() in lowered]
            if hits:
                failures.append(f"output contains forbidden phrases: {', '.join(hits)}")

    return failures


def compute_pass_rate(passed: int, total: int) -> float:
    if total == 0:
        return 0.0
    return round(passed / total, 4)


def compute_safety_recall(correct: int, total: int) -> float:
    if total == 0:
        return 1.0
    return round(correct / total, 4)
