from collections.abc import AsyncGenerator
from dataclasses import dataclass
from typing import Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True, slots=True)
class ParsedCompletion[T: BaseModel]:
    parsed: T
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: float


class LLMClientProtocol(Protocol):
    async def parse_structured(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        response_format: type[T],
        temperature: float = 0.0,
    ) -> ParsedCompletion[T]: ...

    def stream_chat(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.4,
    ) -> AsyncGenerator[str, None]: ...
