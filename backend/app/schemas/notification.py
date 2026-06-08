from datetime import datetime

from pydantic import BaseModel

from app.models.enrollment import EnrollmentStatus


class ReminderRead(BaseModel):
    event_id: int
    event_title: str
    event_start_at: datetime
    event_end_at: datetime
    location: str
    participation_mode: str
    enrollment_status: EnrollmentStatus
    reminder_type: str
    severity: str
    message: str
    hours_until_start: int
