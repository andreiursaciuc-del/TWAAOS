from datetime import UTC, datetime
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import require_organizer
from app.db.session import get_db
from app.models.enrollment import Enrollment, EnrollmentStatus
from app.models.event import Event, EventStatus, ParticipationMode
from app.models.event_material import EventMaterial
from app.models.feedback import Feedback
from app.models.user import User, UserRole
from app.schemas.event import EventCreate, EventRead, EventUpdate
from app.schemas.stats import EventStatsRead, OrganizerOverviewStatsRead, RatingBreakdownRead

router = APIRouter()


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


def get_manageable_event_or_404(event_id: int, current_user: User, db: Session) -> Event:
    event = db.scalar(select(Event).where(Event.id == event_id).options(joinedload(Event.organizer)))
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

    is_admin = current_user.role == UserRole.ADMIN
    is_owner = event.organizer_id == current_user.id
    if not is_admin and not is_owner:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can manage only your own events.",
        )

    return event


def escape_ics_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace(";", r"\;").replace(",", r"\,").replace("\n", r"\n")


def to_utc_calendar_value(value: datetime) -> str:
    normalized = value if value.tzinfo is not None else value.replace(tzinfo=UTC)
    return normalized.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def build_google_calendar_url(event: Event) -> str:
    details = [
        event.description,
        f"Locatie: {event.location}",
        f"Organizator: {event.organizer.full_name if event.organizer else ''}",
    ]
    if event.registration_url:
        details.append(f"Inscriere: {event.registration_url}")
    if event.qr_code_url:
        details.append(f"Cod QR: {event.qr_code_url}")

    return (
        "https://calendar.google.com/calendar/render?action=TEMPLATE"
        f"&text={quote(event.title)}"
        f"&dates={quote(f'{to_utc_calendar_value(event.start_at)}/{to_utc_calendar_value(event.end_at)}')}"
        f"&details={quote('\n'.join(details))}"
        f"&location={quote(event.location)}"
    )


def build_ics_content(event: Event) -> str:
    organizer_name = event.organizer.full_name if event.organizer else ""
    description_parts = [event.description]
    if organizer_name:
        description_parts.append(f"Organizator: {organizer_name}")
    if event.registration_url:
        description_parts.append(f"Link inscriere: {event.registration_url}")
    if event.qr_code_url:
        description_parts.append(f"Cod QR: {event.qr_code_url}")

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//TWAAOS-SIC//Event Calendar//RO",
        "CALSCALE:GREGORIAN",
        "BEGIN:VEVENT",
        f"UID:event-{event.id}@twaaos-sic",
        f"DTSTAMP:{to_utc_calendar_value(datetime.now(UTC))}",
        f"DTSTART:{to_utc_calendar_value(event.start_at)}",
        f"DTEND:{to_utc_calendar_value(event.end_at)}",
        f"SUMMARY:{escape_ics_text(event.title)}",
        f"DESCRIPTION:{escape_ics_text(chr(10).join(description_parts))}",
        f"LOCATION:{escape_ics_text(event.location)}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(lines)


def build_event_stats(event: Event, db: Session) -> EventStatsRead:
    registered_count = int(
        db.scalar(
            select(func.count(Enrollment.id)).where(
                Enrollment.event_id == event.id,
                Enrollment.status == EnrollmentStatus.REGISTERED,
            )
        )
        or 0
    )
    waitlisted_count = int(
        db.scalar(
            select(func.count(Enrollment.id)).where(
                Enrollment.event_id == event.id,
                Enrollment.status == EnrollmentStatus.WAITLISTED,
            )
        )
        or 0
    )
    cancelled_count = int(
        db.scalar(
            select(func.count(Enrollment.id)).where(
                Enrollment.event_id == event.id,
                Enrollment.status == EnrollmentStatus.CANCELLED,
            )
        )
        or 0
    )
    attended_count = int(
        db.scalar(
            select(func.count(Enrollment.id)).where(
                Enrollment.event_id == event.id,
                Enrollment.status == EnrollmentStatus.ATTENDED,
            )
        )
        or 0
    )
    feedback_count = int(db.scalar(select(func.count(Feedback.id)).where(Feedback.event_id == event.id)) or 0)
    average_rating_raw = db.scalar(select(func.avg(Feedback.rating)).where(Feedback.event_id == event.id))
    material_count = int(
        db.scalar(select(func.count(EventMaterial.id)).where(EventMaterial.event_id == event.id)) or 0
    )

    rating_counts: dict[int, int] = {}
    for stars in range(1, 6):
        rating_counts[stars] = int(
            db.scalar(
                select(func.count(Feedback.id)).where(Feedback.event_id == event.id, Feedback.rating == stars)
            )
            or 0
        )

    available_slots = None
    occupancy_rate = None
    if event.capacity is not None:
        available_slots = max(event.capacity - registered_count, 0)
        occupancy_rate = round((registered_count / event.capacity) * 100, 2) if event.capacity > 0 else 0.0

    return EventStatsRead(
        event_id=event.id,
        event_title=event.title,
        capacity=event.capacity,
        registered_count=registered_count,
        waitlisted_count=waitlisted_count,
        cancelled_count=cancelled_count,
        attended_count=attended_count,
        available_slots=available_slots,
        occupancy_rate=occupancy_rate,
        feedback_count=feedback_count,
        average_rating=round(float(average_rating_raw), 2) if average_rating_raw is not None else None,
        material_count=material_count,
        rating_breakdown=RatingBreakdownRead(
            one_star=rating_counts[1],
            two_star=rating_counts[2],
            three_star=rating_counts[3],
            four_star=rating_counts[4],
            five_star=rating_counts[5],
        ),
    )


@router.post("", response_model=EventRead, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer),
) -> EventRead:
    if payload.end_at <= payload.start_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Event end time must be later than start time.",
        )

    event = Event(
        title=payload.title,
        description=payload.description,
        start_at=payload.start_at,
        end_at=payload.end_at,
        faculty=payload.faculty,
        category=payload.category,
        location=payload.location,
        participation_mode=payload.participation_mode,
        capacity=payload.capacity,
        is_free_entry=payload.is_free_entry,
        registration_url=payload.registration_url,
        qr_code_url=payload.qr_code_url,
        sponsors=payload.sponsors,
        materials_url=payload.materials_url,
        organizer_id=current_user.id,
        status=EventStatus.PENDING,
        is_published=False,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    db.refresh(current_user)
    event.organizer = current_user
    return to_event_read(event)


@router.get("/mine", response_model=list[EventRead])
def list_my_events(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer),
) -> list[EventRead]:
    statement = select(Event).options(joinedload(Event.organizer)).order_by(Event.start_at.asc())
    if current_user.role != UserRole.ADMIN:
        statement = statement.where(Event.organizer_id == current_user.id)

    events = list(db.scalars(statement).unique().all())
    return [to_event_read(event) for event in events]


@router.get("/stats/overview", response_model=OrganizerOverviewStatsRead)
def get_organizer_stats_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer),
) -> OrganizerOverviewStatsRead:
    event_statement = select(Event)
    if current_user.role != UserRole.ADMIN:
        event_statement = event_statement.where(Event.organizer_id == current_user.id)
    organizer_events = list(db.scalars(event_statement).all())
    event_ids = [event.id for event in organizer_events]

    approved_events = sum(1 for event in organizer_events if event.status == EventStatus.APPROVED)
    pending_events = sum(1 for event in organizer_events if event.status == EventStatus.PENDING)

    total_registered_participants = 0
    total_feedback_entries = 0
    if event_ids:
        total_registered_participants = int(
            db.scalar(
                select(func.count(Enrollment.id)).where(
                    Enrollment.event_id.in_(event_ids),
                    Enrollment.status.in_([EnrollmentStatus.REGISTERED, EnrollmentStatus.ATTENDED]),
                )
            )
            or 0
        )
        total_feedback_entries = int(
            db.scalar(select(func.count(Feedback.id)).where(Feedback.event_id.in_(event_ids))) or 0
        )

    return OrganizerOverviewStatsRead(
        total_events=len(organizer_events),
        approved_events=approved_events,
        pending_events=pending_events,
        total_registered_participants=total_registered_participants,
        total_feedback_entries=total_feedback_entries,
    )


@router.get("", response_model=list[EventRead])
def list_events(
    search: str | None = Query(default=None),
    faculty: str | None = Query(default=None),
    category: str | None = Query(default=None),
    location: str | None = Query(default=None),
    organizer: str | None = Query(default=None),
    participation_mode: ParticipationMode | None = Query(default=None),
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    is_free_entry: bool | None = Query(default=None),
    requires_registration: bool | None = Query(default=None),
    has_qr_code: bool | None = Query(default=None),
    filter_logic: str = Query(default="and"),
    sort_by: str = Query(default="start_at"),
    sort_order: str = Query(default="asc"),
    db: Session = Depends(get_db),
) -> list[EventRead]:
    statement: Select[tuple[Event]] = select(Event).where(
        Event.status == EventStatus.APPROVED,
        Event.is_published.is_(True),
    ).options(joinedload(Event.organizer))

    needs_organizer_join = bool(organizer or search)
    if needs_organizer_join:
        statement = statement.join(Event.organizer)

    predicates = []
    if faculty:
        predicates.append(Event.faculty == faculty)
    if category:
        predicates.append(Event.category == category)
    if location:
        predicates.append(Event.location.ilike(f"%{location}%"))
    if organizer:
        predicates.append(User.full_name.ilike(f"%{organizer}%"))
    if participation_mode:
        predicates.append(Event.participation_mode == participation_mode)
    if start_date:
        predicates.append(Event.start_at >= start_date)
    if end_date:
        predicates.append(Event.end_at <= end_date)
    if is_free_entry is not None:
        predicates.append(Event.is_free_entry == is_free_entry)
    if requires_registration is not None:
        if requires_registration:
            predicates.append(Event.registration_url.is_not(None))
        else:
            predicates.append(Event.registration_url.is_(None))
    if has_qr_code is not None:
        if has_qr_code:
            predicates.append(Event.qr_code_url.is_not(None))
        else:
            predicates.append(Event.qr_code_url.is_(None))
    if search:
        search_clause = f"%{search}%"
        predicates.append(
            Event.title.ilike(search_clause)
            | Event.description.ilike(search_clause)
            | Event.category.ilike(search_clause)
            | Event.location.ilike(search_clause)
            | Event.faculty.ilike(search_clause)
            | User.full_name.ilike(search_clause)
        )

    if predicates:
        logic = filter_logic.lower()
        if logic == "or":
            statement = statement.where(or_(*predicates))
        else:
            statement = statement.where(and_(*predicates))

    sort_options = {
        "start_at": Event.start_at,
        "title": Event.title,
        "category": Event.category,
        "location": Event.location,
        "faculty": Event.faculty,
    }
    sort_column = sort_options.get(sort_by, Event.start_at)
    if sort_order.lower() == "desc":
        statement = statement.order_by(sort_column.desc(), Event.start_at.asc())
    else:
        statement = statement.order_by(sort_column.asc(), Event.start_at.asc())
    events = list(db.scalars(statement).unique().all())
    return [to_event_read(event) for event in events]


@router.get("/{event_id}/calendar/google")
def get_google_calendar_redirect(event_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    statement = (
        select(Event)
        .where(
            Event.id == event_id,
            Event.status == EventStatus.APPROVED,
            Event.is_published.is_(True),
        )
        .options(joinedload(Event.organizer))
    )
    event = db.scalar(statement)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

    return {"url": build_google_calendar_url(event)}


@router.get("/{event_id}/calendar.ics")
def download_ics(event_id: int, db: Session = Depends(get_db)) -> Response:
    statement = (
        select(Event)
        .where(
            Event.id == event_id,
            Event.status == EventStatus.APPROVED,
            Event.is_published.is_(True),
        )
        .options(joinedload(Event.organizer))
    )
    event = db.scalar(statement)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

    filename = f"event-{event.id}.ics"
    return Response(
        content=build_ics_content(event),
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{event_id}/stats", response_model=EventStatsRead)
def get_event_stats(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer),
) -> EventStatsRead:
    event = get_manageable_event_or_404(event_id, current_user, db)
    return build_event_stats(event, db)


@router.put("/{event_id}", response_model=EventRead)
def update_event(
    event_id: int,
    payload: EventUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer),
) -> EventRead:
    if payload.end_at <= payload.start_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Event end time must be later than start time.",
        )

    event = get_manageable_event_or_404(event_id, current_user, db)
    event.title = payload.title
    event.description = payload.description
    event.start_at = payload.start_at
    event.end_at = payload.end_at
    event.faculty = payload.faculty
    event.category = payload.category
    event.location = payload.location
    event.participation_mode = payload.participation_mode
    event.capacity = payload.capacity
    event.is_free_entry = payload.is_free_entry
    event.registration_url = payload.registration_url
    event.qr_code_url = payload.qr_code_url
    event.sponsors = payload.sponsors
    event.materials_url = payload.materials_url

    if current_user.role != UserRole.ADMIN and event.status == EventStatus.APPROVED:
        event.status = EventStatus.PENDING
        event.is_published = False

    db.commit()
    db.refresh(event)
    return to_event_read(event)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer),
) -> Response:
    event = get_manageable_event_or_404(event_id, current_user, db)
    db.delete(event)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{event_id}", response_model=EventRead)
def get_event(event_id: int, db: Session = Depends(get_db)) -> EventRead:
    statement = (
        select(Event)
        .where(
            Event.id == event_id,
            Event.status == EventStatus.APPROVED,
            Event.is_published.is_(True),
        )
        .options(joinedload(Event.organizer))
    )
    event = db.scalar(statement)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    return to_event_read(event)
