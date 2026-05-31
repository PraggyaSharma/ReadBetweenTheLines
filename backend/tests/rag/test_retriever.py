import uuid

import pytest

from app.rag.embedder import MockEmbedder
from app.rag.ingest import ingest_profile_notes, ingest_translation
from app.rag.retriever import Retriever
from app.rag.vector_store import VectorStore


@pytest.fixture
def embedder() -> MockEmbedder:
    return MockEmbedder(keyword="night shift")


@pytest.fixture
def vector_store(tmp_path) -> VectorStore:
    return VectorStore(persist_dir=str(tmp_path / "chroma"))


@pytest.fixture
def retriever(embedder: MockEmbedder, vector_store: VectorStore) -> Retriever:
    return Retriever(embedder=embedder, vector_store=vector_store)


@pytest.mark.asyncio
async def test_ingest_profile_and_retrieve_relevant_chunk(
    embedder: MockEmbedder,
    vector_store: VectorStore,
    retriever: Retriever,
) -> None:
    user_id = uuid.uuid4()
    await ingest_profile_notes(
        user_id,
        "My partner works night shifts and is often exhausted on weekends.",
        embedder=embedder,
        vector_store=vector_store,
    )

    result = await retriever.retrieve(
        user_id,
        "Tell me about their night shift schedule",
        k=2,
    )

    assert len(result.chunks) >= 1
    assert "night shifts" in result.chunks[0].lower()
    assert result.source_types[0] == "profile"
    assert len(result.scores) == len(result.chunks)


@pytest.mark.asyncio
async def test_user_isolation(
    embedder: MockEmbedder,
    vector_store: VectorStore,
    retriever: Retriever,
) -> None:
    user_a = uuid.uuid4()
    user_b = uuid.uuid4()

    await ingest_profile_notes(
        user_a,
        "My partner works night shifts.",
        embedder=embedder,
        vector_store=vector_store,
    )

    result = await retriever.retrieve(user_b, "night shift schedule", k=2)

    assert result.chunks == []
    assert result.scores == []
    assert result.source_types == []


@pytest.mark.asyncio
async def test_top_k_enforced(
    embedder: MockEmbedder,
    vector_store: VectorStore,
    retriever: Retriever,
) -> None:
    user_id = uuid.uuid4()
    long_notes = "\n\n".join(
        [
            "My partner works night shifts and sleeps during the day.",
            "Weekends are our main time together after night shift weeks.",
            "Night shift fatigue makes short texts feel colder than intended.",
        ]
    )
    await ingest_profile_notes(
        user_id,
        long_notes,
        embedder=embedder,
        vector_store=vector_store,
    )

    result = await retriever.retrieve(user_id, "night shift", k=2)

    assert len(result.chunks) <= 2


@pytest.mark.asyncio
async def test_empty_profile_returns_empty_context(
    embedder: MockEmbedder,
    vector_store: VectorStore,
    retriever: Retriever,
) -> None:
    user_id = uuid.uuid4()
    await ingest_profile_notes(user_id, "   ", embedder=embedder, vector_store=vector_store)

    result = await retriever.retrieve(user_id, "anything", k=2)

    assert result.chunks == []


@pytest.mark.asyncio
async def test_ingest_translation_appends_chunks(
    embedder: MockEmbedder,
    vector_store: VectorStore,
    retriever: Retriever,
) -> None:
    user_id = uuid.uuid4()
    translation_id = uuid.uuid4()

    await ingest_translation(
        user_id,
        translation_id,
        input_text="Ok.",
        output_text="They likely meant they are not upset, just tired after night shift.",
        embedder=embedder,
        vector_store=vector_store,
    )

    result = await retriever.retrieve(user_id, "night shift meaning", k=2)

    assert len(result.chunks) >= 1
    allowed = {"translation_input", "translation_output"}
    assert any(source in allowed for source in result.source_types)
