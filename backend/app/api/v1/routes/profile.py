import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings, require_embedding_api_key
from app.db.models import User
from app.db.repositories.profile_repo import get_profile, upsert_profile
from app.db.session import get_db
from app.dependencies import UserContext, get_current_user
from app.llm_guard import llm_unavailable_http_exception
from app.logging_config import get_request_id
from app.rag.embedder import EmbedderProtocol, create_embedder
from app.rag.ingest import ingest_profile_notes
from app.rag.vector_store import VectorStore
from app.schemas.common import ErrorResponse
from app.schemas.profile import (
    MAX_CONTEXT_NOTES_LENGTH,
    ProfileResponse,
    ProfileUpdateRequest,
)

router = APIRouter()


def get_embedder(settings: Settings = Depends(get_settings)) -> EmbedderProtocol | None:
    if not settings.rag_enabled:
        return None
    try:
        require_embedding_api_key(settings)
    except ValueError as exc:
        raise llm_unavailable_http_exception(exc) from exc
    return create_embedder(settings)


def get_vector_store(settings: Settings = Depends(get_settings)) -> VectorStore:
    return VectorStore(persist_dir=settings.chroma_persist_dir)


def _normalize_notes(notes: str) -> str | None:
    stripped = notes.strip()
    return stripped if stripped else None


@router.get("/profile", response_model=ProfileResponse)
async def get_profile_route(
    user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> ProfileResponse:
    profile = await get_profile(session, user.user_id)
    if profile is None:
        return ProfileResponse(context_notes=None, updated_at=None)

    return ProfileResponse(
        context_notes=profile.context_notes,
        updated_at=profile.updated_at,
    )


@router.put("/profile", response_model=ProfileResponse)
async def update_profile_route(
    body: ProfileUpdateRequest,
    user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    embedder: EmbedderProtocol | None = Depends(get_embedder),
    vector_store: VectorStore = Depends(get_vector_store),
) -> ProfileResponse:
    if len(body.context_notes) > MAX_CONTEXT_NOTES_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=ErrorResponse(
                error="validation_error",
                message=f"context_notes must be at most {MAX_CONTEXT_NOTES_LENGTH} characters.",
                request_id=get_request_id(),
            ).model_dump(),
        )

    normalized = _normalize_notes(body.context_notes)
    profile = await upsert_profile(session, user.user_id, normalized)

    if settings.rag_enabled and embedder is not None:
        await ingest_profile_notes(
            user.user_id,
            body.context_notes,
            embedder=embedder,
            vector_store=vector_store,
        )

    return ProfileResponse(
        context_notes=profile.context_notes,
        updated_at=profile.updated_at,
    )


async def get_user_record(
    session: AsyncSession,
    user_id: uuid.UUID,
) -> User | None:
    result = await session.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()
