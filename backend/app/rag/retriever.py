import asyncio
import logging
import time
import uuid

from pydantic import BaseModel, Field

from app.config import Settings, get_settings
from app.rag.embedder import EmbedderProtocol, create_embedder
from app.rag.vector_store import VectorStore

logger = logging.getLogger(__name__)


class RetrievedContext(BaseModel):
    chunks: list[str] = Field(default_factory=list)
    scores: list[float] = Field(default_factory=list)
    source_types: list[str] = Field(default_factory=list)


class Retriever:
    def __init__(
        self,
        embedder: EmbedderProtocol | None = None,
        vector_store: VectorStore | None = None,
        settings: Settings | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        if embedder is not None:
            self._embedder = embedder
        else:
            self._embedder = create_embedder(self._settings)

        self._vector_store = vector_store or VectorStore(
            persist_dir=self._settings.chroma_persist_dir,
        )

    async def retrieve(
        self,
        user_id: uuid.UUID,
        query_text: str,
        k: int = 2,
    ) -> RetrievedContext:
        if not query_text.strip():
            logger.info("retriever_skip_empty_query user_id=%s", user_id)
            return RetrievedContext()

        started = time.perf_counter()
        user_id_str = str(user_id)
        query_embedding = await self._embedder.embed(query_text)

        raw = await asyncio.to_thread(
            self._vector_store.query,
            query_embedding=query_embedding,
            user_id=user_id_str,
            k=k,
        )

        documents = raw.get("documents") or [[]]
        metadatas = raw.get("metadatas") or [[]]
        distances = raw.get("distances") or [[]]

        doc_list = documents[0] if documents else []
        meta_list = metadatas[0] if metadatas else []
        distance_list = distances[0] if distances else []

        chunks: list[str] = []
        scores: list[float] = []
        source_types: list[str] = []

        for document, metadata, distance in zip(doc_list, meta_list, distance_list, strict=False):
            if not document:
                continue
            chunks.append(document)
            scores.append(max(0.0, 1.0 - float(distance)))
            source_types.append(str(metadata.get("source_type", "unknown")))

        latency_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "retriever_complete user_id=%s hits=%d k=%d latency_ms=%.1f",
            user_id_str,
            len(chunks),
            k,
            latency_ms,
        )

        return RetrievedContext(chunks=chunks, scores=scores, source_types=source_types)
