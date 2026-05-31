import uuid
from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories.user_repo import get_or_create_user
from app.db.session import get_db

DEFAULT_USER_ID = "local-user"
USER_ID_HEADER = "X-User-Id"


@dataclass(frozen=True, slots=True)
class UserContext:
    user_id: uuid.UUID
    clerk_id: str  # legacy column name — stores external user id
    email: str


async def get_current_user(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> UserContext:
    external_id = request.headers.get(USER_ID_HEADER, DEFAULT_USER_ID).strip()
    if not external_id:
        external_id = DEFAULT_USER_ID

    user = await get_or_create_user(
        session,
        clerk_id=external_id,
        email=f"{external_id}@local",
    )
    return UserContext(
        user_id=user.id,
        clerk_id=user.clerk_id,
        email=user.email,
    )
