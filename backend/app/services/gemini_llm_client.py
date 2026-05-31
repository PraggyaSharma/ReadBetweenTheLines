import logging
import time
from collections.abc import AsyncGenerator
from typing import TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

from app.agents.base import LLMParseError
from app.services.gemini_errors import as_quota_error
from app.services.llm_types import ParsedCompletion

logger = logging.getLogger(__name__)

GEMINI_MIN_HTTP_TIMEOUT_SECONDS = 10.0

T = TypeVar("T", bound=BaseModel)


def _split_messages(
    messages: list[dict[str, str]],
) -> tuple[str | None, list[types.Content]]:
    system_parts: list[str] = []
    contents: list[types.Content] = []

    for message in messages:
        role = message["role"]
        text = message["content"]
        if role == "system":
            system_parts.append(text)
        elif role == "user":
            contents.append(types.Content(role="user", parts=[types.Part(text=text)]))
        elif role == "assistant":
            contents.append(types.Content(role="model", parts=[types.Part(text=text)]))
        else:
            raise LLMParseError(f"Unsupported message role: {role}")

    system_instruction = "\n\n".join(system_parts) if system_parts else None
    return system_instruction, contents


def _usage_counts(response: types.GenerateContentResponse) -> tuple[int, int, int]:
    usage = response.usage_metadata
    if usage is None:
        return 0, 0, 0

    prompt_tokens = usage.prompt_token_count or 0
    completion_tokens = usage.candidates_token_count or 0
    total_tokens = usage.total_token_count or prompt_tokens + completion_tokens
    return prompt_tokens, completion_tokens, total_tokens


class GeminiLLMClient:
    def __init__(self, *, api_key: str, timeout_seconds: float = 15.0) -> None:
        effective_timeout = max(timeout_seconds, GEMINI_MIN_HTTP_TIMEOUT_SECONDS)
        timeout_ms = int(effective_timeout * 1000)
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=timeout_ms),
        )

    async def parse_structured(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        response_format: type[T],
        temperature: float = 0.0,
    ) -> ParsedCompletion[T]:
        started = time.perf_counter()
        system_instruction, contents = _split_messages(messages)

        try:
            response = await self._client.aio.models.generate_content(
                model=model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=temperature,
                    response_mime_type="application/json",
                    response_schema=response_format.model_json_schema(),
                ),
            )
        except Exception as exc:
            quota_error = as_quota_error(exc)
            if quota_error is not None:
                raise quota_error from exc
            raise LLMParseError(str(exc)) from exc

        latency_ms = (time.perf_counter() - started) * 1000
        raw_text = response.text
        if not raw_text:
            raise LLMParseError("Structured parse returned no text")

        try:
            parsed = response_format.model_validate_json(raw_text)
        except Exception as exc:
            raise LLMParseError(f"Schema validation failed: {exc}") from exc

        prompt_tokens, completion_tokens, total_tokens = _usage_counts(response)

        logger.info(
            "llm_parse_complete provider=gemini model=%s prompt_tokens=%d "
            "completion_tokens=%d total_tokens=%d latency_ms=%.1f",
            model,
            prompt_tokens,
            completion_tokens,
            total_tokens,
            latency_ms,
        )

        return ParsedCompletion(
            parsed=parsed,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency_ms=latency_ms,
        )

    async def stream_chat(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.4,
    ) -> AsyncGenerator[str, None]:
        system_instruction, contents = _split_messages(messages)

        try:
            stream = await self._client.aio.models.generate_content_stream(
                model=model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=temperature,
                ),
            )
            async for chunk in stream:
                if chunk.text:
                    yield chunk.text
        except Exception as exc:
            quota_error = as_quota_error(exc)
            if quota_error is not None:
                raise quota_error from exc
            raise LLMParseError(str(exc)) from exc
