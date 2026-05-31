import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import RelationshipProfile


async def get_profile(
    session: AsyncSession,
    user_id: uuid.UUID,
) -> RelationshipProfile | None:
    result = await session.execute(
        select(RelationshipProfile).where(RelationshipProfile.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def upsert_profile(
    session: AsyncSession,
    user_id: uuid.UUID,
    context_notes: str | None,
) -> RelationshipProfile:
    profile = await get_profile(session, user_id)
    if profile is None:
        profile = RelationshipProfile(user_id=user_id, context_notes=context_notes)
        session.add(profile)
    else:
        profile.context_notes = context_notes

    await session.flush()
    await session.refresh(profile)
    return profile
