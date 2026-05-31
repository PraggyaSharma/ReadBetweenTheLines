from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.routes.profile import get_user_record
from app.db.session import get_db
from app.dependencies import UserContext, get_current_user
from app.logging_config import get_request_id
from app.schemas.common import ErrorResponse
from app.schemas.profile import MeResponse

router = APIRouter()


@router.get("/me", response_model=MeResponse)
async def get_me(
    user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> MeResponse:
    db_user = await get_user_record(session, user.user_id)
    if db_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                error="not_found",
                message="User record not found.",
                request_id=get_request_id(),
            ).model_dump(),
        )

    return MeResponse(
        user_id=str(db_user.id),
        email=db_user.email,
        created_at=db_user.created_at,
    )
