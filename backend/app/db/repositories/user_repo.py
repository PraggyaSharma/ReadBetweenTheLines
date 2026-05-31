from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User


async def get_or_create_user(
    session: AsyncSession,
    clerk_id: str,
    email: str,
) -> User:
    result = await session.execute(select(User).where(User.clerk_id == clerk_id))
    user = result.scalar_one_or_none()
    if user is not None:
        if user.email != email:
            user.email = email
            await session.flush()
            await session.refresh(user)
        return user

    user = User(clerk_id=clerk_id, email=email)
    session.add(user)
    await session.flush()
    await session.refresh(user)
    return user
