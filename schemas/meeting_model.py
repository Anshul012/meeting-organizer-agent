from pydantic import BaseModel
from datetime import datetime

class MeetingCreate(BaseModel):
    meeting_name: str
    start_time: datetime
    end_time: datetime
    participants: list[str]  # Participants email addresses
    description: str | None = None

class MeetingUpdate(BaseModel):
    meeting_name: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    description: str | None = None
    participants: list[str] | None = None