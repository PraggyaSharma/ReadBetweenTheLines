import logging
from typing import Protocol

from google import genai
from openai import AsyncOpenAI

from app.config import Settings, get_settings, resolved_embedding_provider
from app.services.gemini_errors import as_quota_error

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "gemini-embedding-001"
OPENROUTER_EMBEDDING_MODEL = "openai/text-embedding-3-small"


class EmbedderProtocol(Protocol):
    async def embed(self, text: str) -> list[float]: ...

    async def embed_batch(self, texts: list[str]) -> list[list[float]]: ...


class GeminiEmbedder:
    def __init__(self, *, api_key: str, model: str = EMBEDDING_MODEL) -> None:
        self._client = genai.Client(api_key=api_key)
        self._model = model

    async def embed(self, text: str) -> list[float]:
        vectors = await self.embed_batch([text])
        return vectors[0]

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        try:
            response = await self._client.aio.models.embed_content(
                model=self._model,
                contents=texts,
            )
        except Exception as exc:
            quota_error = as_quota_error(exc)
            if quota_error is not None:
                raise quota_error from exc
            raise

        vectors = [embedding.values for embedding in response.embeddings]

        logger.info(
            "embed_batch_complete provider=gemini model=%s count=%d",
            self._model,
            len(vectors),
        )
        return vectors


class OpenRouterEmbedder:
    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str = "https://openrouter.ai/api/v1",
        app_url: str = "http://localhost:3000",
        app_name: str = "Read Between the Lines",
    ) -> None:
        self._client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            default_headers={
                "HTTP-Referer": app_url,
                "X-Title": app_name,
            },
        )
        self._model = model

    async def embed(self, text: str) -> list[float]:
        vectors = await self.embed_batch([text])
        return vectors[0]

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        try:
            response = await self._client.embeddings.create(
                model=self._model,
                input=texts,
            )
        except Exception as exc:
            quota_error = as_quota_error(exc)
            if quota_error is not None:
                raise quota_error from exc
            raise

        vectors = [item.embedding for item in response.data]
        logger.info(
            "embed_batch_complete provider=openrouter model=%s count=%d",
            self._model,
            len(vectors),
        )
        return vectors


# Backward-compatible alias
Embedder = GeminiEmbedder


def create_embedder(settings: Settings | None = None) -> EmbedderProtocol:
    resolved = settings or get_settings()
    provider = resolved_embedding_provider(resolved)
    if provider == "openrouter":
        return OpenRouterEmbedder(
            api_key=resolved.openrouter_api_key,
            model=resolved.embedding_model or OPENROUTER_EMBEDDING_MODEL,
            base_url=resolved.openrouter_base_url,
            app_url=resolved.openrouter_app_url,
            app_name=resolved.openrouter_app_name,
        )
    return GeminiEmbedder(
        api_key=resolved.gemini_api_key,
        model=resolved.embedding_model,
    )


class MockEmbedder:
    """Deterministic embedder for tests — maps keyword buckets to fixed vectors."""

    def __init__(self, *, keyword: str = "night shift") -> None:
        self._keyword = keyword.lower()

    async def embed(self, text: str) -> list[float]:
        vectors = await self.embed_batch([text])
        return vectors[0]

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self._vectorize(text) for text in texts]

    def _vectorize(self, text: str) -> list[float]:
        normalized = text.lower()
        if self._keyword in normalized:
            return [1.0, 0.0, 0.0]
        return [0.0, 1.0, 0.0]
