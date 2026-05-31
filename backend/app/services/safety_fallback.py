from app.schemas.telemetry import ClassificationTelemetry


def build_safety_fallback_message(telemetry: ClassificationTelemetry) -> str:
    reason = (telemetry.safety_reason or "").lower()

    if any(keyword in reason for keyword in ("self-harm", "suicide", "hurt yourself")):
        return (
            "We paused translation because this message may involve self-harm. "
            "You deserve support, and you do not have to handle this alone. "
            "If you are in immediate danger, contact local emergency services. "
            "In the U.S., you can call or text 988 for the Suicide & Crisis Lifeline."
        )

    if any(keyword in reason for keyword in ("threat", "violence", "abuse", "harm")):
        return (
            "We paused translation because this message may involve threats or abuse. "
            "Your safety matters. If you feel unsafe, consider reaching out to someone "
            "you trust or local support services. In the U.S., the National Domestic "
            "Violence Hotline is available at 1-800-799-7233."
        )

    return (
        "We paused translation because this message may involve content we cannot "
        "safely analyze here. If you or someone else may be at risk, please reach "
        "out to appropriate local support or emergency resources."
    )
