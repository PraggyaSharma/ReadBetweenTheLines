from datetime import datetime

from pydantic import BaseModel, Field

MAX_CONTEXT_NOTES_LENGTH = 5000


class ProfileResponse(BaseModel):
    context_notes: str | None
    updated_at: datetime | None


class ProfileUpdateRequest(BaseModel):
    context_notes: str = Field(max_length=MAX_CONTEXT_NOTES_LENGTH)


class MeResponse(BaseModel):
    user_id: str
    email: str
    created_at: datetime
