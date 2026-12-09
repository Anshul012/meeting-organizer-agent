from pydantic import BaseModel
from datetime import datetime


class MeetingUserMappingCreate(BaseModel):
    meeting_id: int
    user_id: int


class MeetingUserMappingUpdate(BaseModel):
    is_active: bool | None = None