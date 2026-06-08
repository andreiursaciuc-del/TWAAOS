from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, Enum as SqlEnum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ParticipationMode(str, Enum):
    ONSITE = "onsite"
    ONLINE = "online"
    HYBRID = "hybrid"


class EventStatus(str, Enum):
    DRAFT = "draft"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    faculty: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    location: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    participation_mode: Mapped[ParticipationMode] = mapped_column(SqlEnum(ParticipationMode), nullable=False)
    capacity: Mapped[Optional[int]] = mapped_column(Integer)
    is_free_entry: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    registration_url: Mapped[Optional[str]] = mapped_column(String(255))
    qr_code_url: Mapped[Optional[str]] = mapped_column(String(255))
    sponsors: Mapped[Optional[list[str]]] = mapped_column(JSON)
    materials_url: Mapped[Optional[str]] = mapped_column(String(255))
    organizer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    status: Mapped[EventStatus] = mapped_column(
        SqlEnum(EventStatus),
        default=EventStatus.PENDING,
        nullable=False,
        index=True,
    )
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    organizer = relationship("User", back_populates="organized_events")
    enrollments = relationship("Enrollment", back_populates="event", cascade="all, delete-orphan")
    feedback_entries = relationship("Feedback", back_populates="event", cascade="all, delete-orphan")
    materials = relationship("EventMaterial", back_populates="event", cascade="all, delete-orphan")
