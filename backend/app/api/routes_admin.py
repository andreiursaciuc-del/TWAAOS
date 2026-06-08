from __future__ import annotations

from collections import Counter

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import require_admin
from app.db.session import get_db
from app.models.enrollment import Enrollment, EnrollmentStatus
from app.models.event import Event, EventStatus
from app.models.user import AuthProvider, User, UserRole
from app.schemas.admin import OrganizerAdminRead, OrganizerCreate, OrganizerUpdate
from app.schemas.event import EventRead
from app.schemas.stats import AdminReportsRead, MonthlyReportItemRead, OrganizerReportItemRead
from app.services.security import hash_password

router = APIRouter(prefix="/admin")


def to_organizer_read(user: User) -> OrganizerAdminRead:
    return OrganizerAdminRead(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        faculty=user.faculty,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def to_event_read(event: Event) -> EventRead:
    return EventRead.model_validate(
        {
            "id": event.id,
            "title": event.title,
            "description": event.description,
            "start_at": event.start_at,
            "end_at": event.end_at,
            "faculty": event.faculty,
            "category": event.category,
            "location": event.location,
            "participation_mode": event.participation_mode,
            "capacity": event.capacity,
            "is_free_entry": event.is_free_entry,
            "registration_url": event.registration_url,
            "qr_code_url": event.qr_code_url,
            "sponsors": event.sponsors,
            "materials_url": event.materials_url,
            "organizer_id": event.organizer_id,
            "organizer_name": event.organizer.full_name if event.organizer is not None else "",
            "status": event.status,
            "is_published": event.is_published,
            "created_at": event.created_at,
            "updated_at": event.updated_at,
        }
    )


@router.get("/organizers", response_model=list[OrganizerAdminRead])
def list_organizers(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[OrganizerAdminRead]:
    users = list(
        db.scalars(
            select(User)
            .where(User.role == UserRole.ORGANIZER)
            .order_by(User.created_at.desc(), User.id.desc())
        ).all()
    )
    return [to_organizer_read(user) for user in users]


@router.post("/organizers", response_model=OrganizerAdminRead, status_code=status.HTTP_201_CREATED)
def create_organizer(
    payload: OrganizerCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> OrganizerAdminRead:
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already in use.")

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=UserRole.ORGANIZER,
        auth_provider=AuthProvider.LOCAL,
        faculty=payload.faculty,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return to_organizer_read(user)


@router.put("/organizers/{organizer_id}", response_model=OrganizerAdminRead)
def update_organizer(
    organizer_id: int,
    payload: OrganizerUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> OrganizerAdminRead:
    user = db.scalar(select(User).where(User.id == organizer_id, User.role == UserRole.ORGANIZER))
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organizer not found.")

    user.full_name = payload.full_name
    user.faculty = payload.faculty
    user.is_active = payload.is_active
    if payload.password:
        user.password_hash = hash_password(payload.password)

    db.commit()
    db.refresh(user)
    return to_organizer_read(user)


@router.get("/events/pending", response_model=list[EventRead])
def list_pending_events(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[EventRead]:
    events = list(
        db.scalars(
            select(Event)
            .where(Event.status == EventStatus.PENDING)
            .options(joinedload(Event.organizer))
            .order_by(Event.created_at.asc(), Event.id.asc())
        ).unique().all()
    )
    return [to_event_read(event) for event in events]


@router.post("/events/{event_id}/approve", response_model=EventRead)
def approve_event(
    event_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> EventRead:
    event = db.scalar(select(Event).where(Event.id == event_id).options(joinedload(Event.organizer)))
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

    event.status = EventStatus.APPROVED
    event.is_published = True
    db.commit()
    db.refresh(event)
    return to_event_read(event)


@router.post("/events/{event_id}/reject", response_model=EventRead)
def reject_event(
    event_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> EventRead:
    event = db.scalar(select(Event).where(Event.id == event_id).options(joinedload(Event.organizer)))
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

    event.status = EventStatus.REJECTED
    event.is_published = False
    db.commit()
    db.refresh(event)
    return to_event_read(event)


@router.get("/reports", response_model=AdminReportsRead)
def get_admin_reports(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> AdminReportsRead:
    events = list(
        db.scalars(select(Event).options(joinedload(Event.organizer)).order_by(Event.start_at.asc(), Event.id.asc())).all()
    )
    total_events = len(events)
    approved_events = sum(1 for event in events if event.status == EventStatus.APPROVED)
    pending_events = sum(1 for event in events if event.status == EventStatus.PENDING)
    rejected_events = sum(1 for event in events if event.status == EventStatus.REJECTED)

    event_ids = [event.id for event in events]
    registered_counts_by_event: dict[int, int] = {}
    if event_ids:
        enrollment_rows = db.execute(
            select(Enrollment.event_id, func.count(Enrollment.id))
            .where(
                Enrollment.event_id.in_(event_ids),
                Enrollment.status.in_([EnrollmentStatus.REGISTERED, EnrollmentStatus.ATTENDED]),
            )
            .group_by(Enrollment.event_id)
        ).all()
        registered_counts_by_event = {event_id: int(count) for event_id, count in enrollment_rows}

    total_registered = sum(registered_counts_by_event.values())
    average_participation = round(total_registered / total_events, 2) if total_events > 0 else 0.0

    monthly_counter: Counter[str] = Counter()
    organizer_counter: Counter[tuple[int, str]] = Counter()
    for event in events:
        month_key = event.start_at.strftime("%Y-%m")
        monthly_counter[month_key] += 1
        organizer_name = event.organizer.full_name if event.organizer is not None else "Unknown Organizer"
        organizer_counter[(event.organizer_id, organizer_name)] += 1

    monthly_events = [
        MonthlyReportItemRead(month=month, events_count=count)
        for month, count in sorted(monthly_counter.items())
    ]
    top_organizers = [
        OrganizerReportItemRead(organizer_id=organizer_id, organizer_name=name, events_count=count)
        for (organizer_id, name), count in organizer_counter.most_common(5)
    ]

    return AdminReportsRead(
        total_events=total_events,
        approved_events=approved_events,
        pending_events=pending_events,
        rejected_events=rejected_events,
        average_participation_per_event=average_participation,
        monthly_events=monthly_events,
        top_organizers=top_organizers,
    )
