import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Translation


async def create_translation(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    mode: str,
    input_text: str,
    telemetry: dict[str, Any],
    output_text: str | None = None,
    safety_flag: bool = False,
) -> Translation:
    translation = Translation(
        user_id=user_id,
        mode=mode,
        input_text=input_text,
        telemetry=telemetry,
        output_text=output_text,
        safety_flag=safety_flag,
    )
    session.add(translation)
    await session.flush()
    await session.refresh(translation)
    return translation


async def list_translations(
    session: AsyncSession,
    user_id: uuid.UUID,
    limit: int = 20,
) -> list[Translation]:
    result = await session.execute(
        select(Translation)
        .where(Translation.user_id == user_id)
        .order_by(Translation.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())
