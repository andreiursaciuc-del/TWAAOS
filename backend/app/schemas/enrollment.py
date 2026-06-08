from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enrollment import EnrollmentStatus


class EnrollmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    event_id: int
    status: EnrollmentStatus
    registered_at: datetime
    attendance_checked_at: datetime | None


class EnrollmentSummaryRead(BaseModel):
    capacity: int | None
    registered_count: int
    waitlisted_count: int
    available_slots: int | None
    current_user_status: EnrollmentStatus | None


class ParticipantRead(BaseModel):
    id: int
    user_id: int
    user_name: str
    user_email: str
    status: EnrollmentStatus
    registered_at: datetime
    attendance_checked_at: datetime | None
