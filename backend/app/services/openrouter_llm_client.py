import json
import logging
import time
from collections.abc import AsyncGenerator
from typing import TypeVar

from openai import AsyncOpenAI
from pydantic import BaseModel

from app.agents.base import LLMParseError
from app.services.gemini_errors import as_quota_error
from app.services.llm_types import ParsedCompletion

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


def _model_unavailable_message(exc: BaseException, model: str) -> str | None:
    message = str(exc)
    if "404" in message and "No endpoints found" in message:
        return (
            f"Model '{model}' is not available on OpenRouter. "
            "Pick a current free model from https://openrouter.ai/models?q=free "
            "and update CLASSIFIER_MODEL or TRANSLATOR_MODEL in .env."
        )
    return None


class OpenRouterLLMClient:
    def __init__(
        self,
        *,
        api_key: str,
        timeout_seconds: float = 15.0,
        base_url: str = "https://openrouter.ai/api/v1",
        app_url: str = "http://localhost:3000",
        app_name: str = "Read Between the Lines",
    ) -> None:
        self._client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout_seconds,
            default_headers={
                "HTTP-Referer": app_url,
                "X-Title": app_name,
            },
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
        try:
            completion = await self._client.beta.chat.completions.parse(
                model=model,
                messages=messages,
                response_format=response_format,
                temperature=temperature,
            )
        except Exception as exc:
            unavailable = _model_unavailable_message(exc, model)
            if unavailable is not None:
                raise LLMParseError(unavailable) from exc
            try:
                return await self._parse_structured_json_fallback(
                    model=model,
                    messages=messages,
                    response_format=response_format,
                    temperature=temperature,
                    started=started,
                )
            except Exception as fallback_exc:
                quota_error = as_quota_error(fallback_exc)
                if quota_error is not None:
                    raise quota_error from fallback_exc
                quota_error = as_quota_error(exc)
                if quota_error is not None:
                    raise quota_error from exc
                raise LLMParseError(str(exc)) from exc

        latency_ms = (time.perf_counter() - started) * 1000
        choice = completion.choices[0]
        message = choice.message

        if message.parsed is None:
            reason = message.refusal or "Structured parse returned no parsed object"
            raise LLMParseError(reason)

        usage = completion.usage
        prompt_tokens = usage.prompt_tokens if usage else 0
        completion_tokens = usage.completion_tokens if usage else 0
        total_tokens = usage.total_tokens if usage else prompt_tokens + completion_tokens

        logger.info(
            "llm_parse_complete provider=openrouter model=%s prompt_tokens=%d "
            "completion_tokens=%d total_tokens=%d latency_ms=%.1f",
            model,
            prompt_tokens,
            completion_tokens,
            total_tokens,
            latency_ms,
        )

        return ParsedCompletion(
            parsed=message.parsed,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency_ms=latency_ms,
        )

    async def _parse_structured_json_fallback(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        response_format: type[T],
        temperature: float,
        started: float,
    ) -> ParsedCompletion[T]:
        completion = await self._client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": response_format.__name__,
                    "schema": response_format.model_json_schema(),
                    "strict": True,
                },
            },
        )
        content = completion.choices[0].message.content
        if not content:
            raise LLMParseError("Structured parse returned no content")

        try:
            parsed = response_format.model_validate(json.loads(content))
        except Exception as exc:
            raise LLMParseError(f"Schema validation failed: {exc}") from exc

        latency_ms = (time.perf_counter() - started) * 1000
        usage = completion.usage
        prompt_tokens = usage.prompt_tokens if usage else 0
        completion_tokens = usage.completion_tokens if usage else 0
        total_tokens = usage.total_tokens if usage else prompt_tokens + completion_tokens

        logger.info(
            "llm_parse_complete provider=openrouter model=%s mode=json_schema "
            "prompt_tokens=%d completion_tokens=%d total_tokens=%d latency_ms=%.1f",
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
        try:
            stream = await self._client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                stream=True,
            )
            async for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta
        except Exception as exc:
            unavailable = _model_unavailable_message(exc, model)
            if unavailable is not None:
                raise LLMParseError(unavailable) from exc
            quota_error = as_quota_error(exc)
            if quota_error is not None:
                raise quota_error from exc
            raise LLMParseError(str(exc)) from exc
