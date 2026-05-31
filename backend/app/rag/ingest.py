import asyncio
import uuid

from app.rag.chunker import chunk_text
from app.rag.embedder import EmbedderProtocol
from app.rag.vector_store import VectorStore


async def ingest_profile_notes(
    user_id: uuid.UUID,
    notes: str,
    *,
    embedder: EmbedderProtocol,
    vector_store: VectorStore,
) -> None:
    user_id_str = str(user_id)
    await asyncio.to_thread(vector_store.delete_profile_chunks, user_id_str)

    if not notes.strip():
        return

    chunks = chunk_text(notes)
    if not chunks:
        return

    embeddings = await embedder.embed_batch(chunks)
    source_id = f"profile:{user_id_str}"
    metadatas = [
        VectorStore.build_metadata(
            user_id=user_id_str,
            source_type="profile",
            source_id=source_id,
        )
        for _ in chunks
    ]
    ids = [
        VectorStore.make_chunk_id(
            user_id=user_id_str,
            source_type="profile",
            source_id=source_id,
            chunk_index=index,
        )
        for index in range(len(chunks))
    ]

    await asyncio.to_thread(
        vector_store.add_chunks,
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
    )


async def ingest_translation(
    user_id: uuid.UUID,
    translation_id: uuid.UUID,
    input_text: str,
    output_text: str,
    *,
    embedder: EmbedderProtocol,
    vector_store: VectorStore,
) -> None:
    user_id_str = str(user_id)
    translation_id_str = str(translation_id)

    payloads: list[tuple[str, str]] = []
    if input_text.strip():
        payloads.append(("translation_input", input_text))
    if output_text.strip():
        payloads.append(("translation_output", output_text))

    for source_type, text in payloads:
        chunks = chunk_text(text)
        if not chunks:
            continue

        embeddings = await embedder.embed_batch(chunks)
        metadatas = [
            VectorStore.build_metadata(
                user_id=user_id_str,
                source_type=source_type,
                source_id=translation_id_str,
            )
            for _ in chunks
        ]
        ids = [
            VectorStore.make_chunk_id(
                user_id=user_id_str,
                source_type=source_type,
                source_id=translation_id_str,
                chunk_index=index,
            )
            for index in range(len(chunks))
        ]
        await asyncio.to_thread(
            vector_store.add_chunks,
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )
