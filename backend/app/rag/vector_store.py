import uuid
from datetime import UTC, datetime
from typing import Any

import chromadb

COLLECTION_NAME = "relationship_context"

SourceType = str  # profile | translation_input | translation_output


class VectorStore:
    def __init__(self, persist_dir: str) -> None:
        self._client = chromadb.PersistentClient(path=persist_dir)
        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(
        self,
        *,
        ids: list[str],
        documents: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]],
    ) -> None:
        if not ids:
            return
        self._collection.add(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    def query(
        self,
        *,
        query_embedding: list[float],
        user_id: str,
        k: int,
    ) -> dict[str, Any]:
        return self._collection.query(
            query_embeddings=[query_embedding],
            n_results=k,
            where={"user_id": {"$eq": user_id}},
            include=["documents", "metadatas", "distances"],
        )

    def delete_profile_chunks(self, user_id: str) -> None:
        self._collection.delete(
            where={
                "$and": [
                    {"user_id": {"$eq": user_id}},
                    {"source_type": {"$eq": "profile"}},
                ]
            }
        )

    @staticmethod
    def build_metadata(
        *,
        user_id: str,
        source_type: SourceType,
        source_id: str,
        created_at: datetime | None = None,
    ) -> dict[str, str]:
        timestamp = (created_at or datetime.now(UTC)).isoformat()
        return {
            "user_id": user_id,
            "source_type": source_type,
            "source_id": source_id,
            "created_at": timestamp,
        }

    @staticmethod
    def make_chunk_id(
        *,
        user_id: str,
        source_type: SourceType,
        source_id: str,
        chunk_index: int,
    ) -> str:
        return f"{user_id}:{source_type}:{source_id}:{chunk_index}:{uuid.uuid4().hex[:8]}"
