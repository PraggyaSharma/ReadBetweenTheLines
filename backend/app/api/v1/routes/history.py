from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories.translation_repo import list_translations
from app.db.session import get_db
from app.dependencies import UserContext, get_current_user
from app.schemas.history import HistoryItemResponse, HistoryListResponse

router = APIRouter()


@router.get("/history", response_model=HistoryListResponse)
async def get_history(
    limit: int = Query(default=20, ge=1, le=100),
    user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> HistoryListResponse:
    translations = await list_translations(session, user.user_id, limit=limit)

    items = [
        HistoryItemResponse(
            id=str(translation.id),
            mode=translation.mode,
            input_text=translation.input_text,
            output_text=translation.output_text,
            telemetry=translation.telemetry,
            safety_flag=translation.safety_flag,
            created_at=translation.created_at,
        )
        for translation in translations
    ]

    return HistoryListResponse(items=items, limit=limit)
