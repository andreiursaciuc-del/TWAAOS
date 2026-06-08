from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.event import EventStatus, ParticipationMode


class EventCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=10)
    start_at: datetime
    end_at: datetime
    faculty: str = Field(min_length=2, max_length=120)
    category: str = Field(min_length=2, max_length=120)
    location: str = Field(min_length=2, max_length=255)
    participation_mode: ParticipationMode
    capacity: int | None = Field(default=None, ge=1)
    is_free_entry: bool = True
    registration_url: str | None = Field(default=None, max_length=255)
    qr_code_url: str | None = Field(default=None, max_length=255)
    sponsors: list[str] | None = None
    materials_url: str | None = Field(default=None, max_length=255)


class EventUpdate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=10)
    start_at: datetime
    end_at: datetime
    faculty: str = Field(min_length=2, max_length=120)
    category: str = Field(min_length=2, max_length=120)
    location: str = Field(min_length=2, max_length=255)
    participation_mode: ParticipationMode
    capacity: int | None = Field(default=None, ge=1)
    is_free_entry: bool = True
    registration_url: str | None = Field(default=None, max_length=255)
    qr_code_url: str | None = Field(default=None, max_length=255)
    sponsors: list[str] | None = None
    materials_url: str | None = Field(default=None, max_length=255)


class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    start_at: datetime
    end_at: datetime
    faculty: str
    category: str
    location: str
    participation_mode: ParticipationMode
    capacity: int | None
    is_free_entry: bool
    registration_url: str | None
    qr_code_url: str | None
    sponsors: list[str] | None
    materials_url: str | None
    organizer_id: int
    organizer_name: str
    status: EventStatus
    is_published: bool
    created_at: datetime
    updated_at: datetime
