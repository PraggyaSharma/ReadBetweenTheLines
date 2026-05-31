import re

from google.genai import errors as genai_errors
from openai import RateLimitError

from app.llm_errors import LLMQuotaError

_RETRY_AFTER_RE = re.compile(r"retry in ([0-9]+(?:\.[0-9]+)?)s", re.IGNORECASE)


def _parse_retry_after_seconds(message: str) -> int | None:
    match = _RETRY_AFTER_RE.search(message)
    if not match:
        return None
    return max(1, int(float(match.group(1))))


def is_quota_exhausted(exc: BaseException) -> bool:
    if isinstance(exc, LLMQuotaError):
        return True
    if isinstance(exc, genai_errors.ClientError) and exc.code == 429:
        return True
    message = str(exc)
    return "429" in message or "RESOURCE_EXHAUSTED" in message


def as_quota_error(exc: BaseException) -> LLMQuotaError | None:
    if isinstance(exc, LLMQuotaError):
        return exc
    if isinstance(exc, RateLimitError):
        message = str(exc)
        return LLMQuotaError(
            message=message,
            retry_after_seconds=_parse_retry_after_seconds(message),
        )
    if isinstance(exc, genai_errors.ClientError) and exc.code == 429:
        message = str(exc)
        return LLMQuotaError(
            message=message,
            retry_after_seconds=_parse_retry_after_seconds(message),
        )
    message = str(exc)
    if "429" in message or "RESOURCE_EXHAUSTED" in message:
        return LLMQuotaError(
            message=message,
            retry_after_seconds=_parse_retry_after_seconds(message),
        )
    return None


def quota_user_message(
    retry_after_seconds: int | None = None,
    *,
    provider: str = "gemini",
) -> str:
    wait_hint = (
        f" Try again in about {retry_after_seconds} seconds."
        if retry_after_seconds
        else ""
    )
    if provider == "openrouter":
        billing_hint = (
            wait_hint or " Try again later or add credits at https://openrouter.ai/settings/credits."
        )
        return f"OpenRouter API rate limit or quota exceeded.{billing_hint}"
    billing_hint = (
        wait_hint or " Try again later or enable billing on your Gemini API key."
    )
    return (
        "Gemini API quota exceeded (free tier is limited — about 20 generate calls "
        f"per day per model).{billing_hint} See https://ai.google.dev/gemini-api/docs/rate-limits"
    )
