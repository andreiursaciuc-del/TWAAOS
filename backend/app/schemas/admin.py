from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class OrganizerCreate(BaseModel):
    full_name: str = Field(min_length=3, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    faculty: str | None = Field(default=None, max_length=120)


class OrganizerUpdate(BaseModel):
    full_name: str = Field(min_length=3, max_length=150)
    faculty: str | None = Field(default=None, max_length=120)
    is_active: bool
    password: str | None = Field(default=None, min_length=8, max_length=128)


class OrganizerAdminRead(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    faculty: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
