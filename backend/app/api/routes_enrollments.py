from datetime import UTC, datetime
from io import StringIO
import csv

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import require_organizer, require_student
from app.db.session import get_db
from app.models.enrollment import Enrollment, EnrollmentStatus
from app.models.event import Event, EventStatus
from app.models.user import User, UserRole
from app.schemas.enrollment import EnrollmentRead, EnrollmentSummaryRead, ParticipantRead
from app.services.ticketing import build_ticket_html, build_ticket_payload, generate_ticket_qr_svg

router = APIRouter()


def to_enrollment_read(enrollment: Enrollment) -> EnrollmentRead:
    return EnrollmentRead.model_validate(enrollment)


def get_event_or_404(event_id: int, db: Session) -> Event:
    event = db.scalar(
        select(Event).where(
            Event.id == event_id,
            Event.status == EventStatus.APPROVED,
            Event.is_published.is_(True),
        )
    )
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    return event


def get_enrollment_counts(event_id: int, db: Session) -> tuple[int, int]:
    registered_count = db.scalar(
        select(func.count(Enrollment.id)).where(
            Enrollment.event_id == event_id,
            Enrollment.status == EnrollmentStatus.REGISTERED,
        )
    ) or 0
    waitlisted_count = db.scalar(
        select(func.count(Enrollment.id)).where(
            Enrollment.event_id == event_id,
            Enrollment.status == EnrollmentStatus.WAITLISTED,
        )
    ) or 0
    return int(registered_count), int(waitlisted_count)


def get_manageable_event_or_404(event_id: int, current_user: User, db: Session) -> Event:
    event = db.scalar(select(Event).where(Event.id == event_id))
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    if current_user.role != UserRole.ADMIN and event.organizer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can manage participants only for your own events.",
        )
    return event


def to_participant_read(enrollment: Enrollment) -> ParticipantRead:
    return ParticipantRead(
        id=enrollment.id,
        user_id=enrollment.user_id,
        user_name=enrollment.user.full_name if enrollment.user is not None else "",
        user_email=enrollment.user.email if enrollment.user is not None else "",
        status=enrollment.status,
        registered_at=enrollment.registered_at,
        attendance_checked_at=enrollment.attendance_checked_at,
    )


@router.get("/events/{event_id}/enrollment", response_model=EnrollmentSummaryRead)
def get_my_enrollment_summary(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student),
) -> EnrollmentSummaryRead:
    event = get_event_or_404(event_id, db)
    registered_count, waitlisted_count = get_enrollment_counts(event_id, db)
    current_enrollment = db.scalar(
        select(Enrollment).where(
            Enrollment.event_id == event_id,
            Enrollment.user_id == current_user.id,
        )
    )

    available_slots = None
    if event.capacity is not None:
        available_slots = max(event.capacity - registered_count, 0)

    return EnrollmentSummaryRead(
        capacity=event.capacity,
        registered_count=registered_count,
        waitlisted_count=waitlisted_count,
        available_slots=available_slots,
        current_user_status=current_enrollment.status if current_enrollment is not None else None,
    )


@router.post("/events/{event_id}/enroll", response_model=EnrollmentRead, status_code=status.HTTP_201_CREATED)
def enroll_in_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student),
) -> EnrollmentRead:
    event = get_event_or_404(event_id, db)
    event_end = event.end_at if event.end_at.tzinfo is not None else event.end_at.replace(tzinfo=UTC)
    if event_end <= datetime.now(UTC):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enrollment is available only before the event ends.",
        )

    enrollment = db.scalar(
        select(Enrollment).where(
            Enrollment.event_id == event_id,
            Enrollment.user_id == current_user.id,
        )
    )

    registered_count, _ = get_enrollment_counts(event_id, db)
    target_status = EnrollmentStatus.REGISTERED
    if event.capacity is not None and registered_count >= event.capacity:
        target_status = EnrollmentStatus.WAITLISTED

    if enrollment is None:
        enrollment = Enrollment(
            event_id=event_id,
            user_id=current_user.id,
            status=target_status,
        )
        db.add(enrollment)
        db.commit()
        db.refresh(enrollment)
        return to_enrollment_read(enrollment)

    if enrollment.status in {EnrollmentStatus.REGISTERED, EnrollmentStatus.WAITLISTED, EnrollmentStatus.ATTENDED}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"You are already enrolled with status '{enrollment.status.value}'.",
        )

    enrollment.status = target_status
    enrollment.registered_at = datetime.now(UTC)
    db.commit()
    db.refresh(enrollment)
    return to_enrollment_read(enrollment)


@router.post("/events/{event_id}/cancel", response_model=EnrollmentRead)
def cancel_event_enrollment(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student),
) -> EnrollmentRead:
    event = get_event_or_404(event_id, db)
    event_end = event.end_at if event.end_at.tzinfo is not None else event.end_at.replace(tzinfo=UTC)
    if event_end <= datetime.now(UTC):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enrollment can no longer be cancelled after the event ends.",
        )

    enrollment = db.scalar(
        select(Enrollment).where(
            Enrollment.event_id == event_id,
            Enrollment.user_id == current_user.id,
        )
    )
    if enrollment is None or enrollment.status == EnrollmentStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active enrollment was found for this event.",
        )

    previous_status = enrollment.status
    enrollment.status = EnrollmentStatus.CANCELLED

    if previous_status == EnrollmentStatus.REGISTERED and event.capacity is not None:
        next_waitlisted = db.scalar(
            select(Enrollment)
            .where(
                Enrollment.event_id == event_id,
                Enrollment.status == EnrollmentStatus.WAITLISTED,
            )
            .order_by(Enrollment.registered_at.asc(), Enrollment.id.asc())
            .limit(1)
        )
        if next_waitlisted is not None:
            next_waitlisted.status = EnrollmentStatus.REGISTERED

    db.commit()
    db.refresh(enrollment)
    return to_enrollment_read(enrollment)


@router.get("/events/{event_id}/ticket", response_class=HTMLResponse)
def get_event_ticket(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student),
) -> HTMLResponse:
    event = get_event_or_404(event_id, db)
    enrollment = db.scalar(
        select(Enrollment).where(
            Enrollment.event_id == event_id,
            Enrollment.user_id == current_user.id,
            Enrollment.status == EnrollmentStatus.REGISTERED,
        )
    )
    if enrollment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="A confirmed enrollment is required to generate the QR ticket.",
        )

    qr_payload = build_ticket_payload(event=event, enrollment=enrollment, user=current_user)
    qr_svg = generate_ticket_qr_svg(qr_payload)
    html = build_ticket_html(event=event, enrollment=enrollment, user=current_user, qr_svg=qr_svg)
    return HTMLResponse(content=html)


@router.get("/events/{event_id}/participants", response_model=list[ParticipantRead])
def list_event_participants(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer),
) -> list[ParticipantRead]:
    get_manageable_event_or_404(event_id, current_user, db)
    enrollments = list(
        db.scalars(
            select(Enrollment)
            .where(Enrollment.event_id == event_id)
            .options(joinedload(Enrollment.user))
            .order_by(Enrollment.registered_at.asc(), Enrollment.id.asc())
        ).all()
    )
    return [to_participant_read(enrollment) for enrollment in enrollments]


@router.get("/events/{event_id}/participants/export")
def export_event_participants(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer),
) -> Response:
    event = get_manageable_event_or_404(event_id, current_user, db)
    enrollments = list(
        db.scalars(
            select(Enrollment)
            .where(Enrollment.event_id == event_id)
            .options(joinedload(Enrollment.user))
            .order_by(Enrollment.registered_at.asc(), Enrollment.id.asc())
        ).all()
    )

    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["enrollment_id", "student_name", "student_email", "status", "registered_at", "attendance_checked_at"])
    for enrollment in enrollments:
        writer.writerow(
            [
                enrollment.id,
                enrollment.user.full_name if enrollment.user is not None else "",
                enrollment.user.email if enrollment.user is not None else "",
                enrollment.status.value,
                enrollment.registered_at.isoformat(),
                enrollment.attendance_checked_at.isoformat() if enrollment.attendance_checked_at else "",
            ]
        )

    filename = f"participants-event-{event.id}.csv"
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@router.post("/events/{event_id}/participants/{enrollment_id}/check-in", response_model=ParticipantRead)
def check_in_participant(
    event_id: int,
    enrollment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer),
) -> ParticipantRead:
    get_manageable_event_or_404(event_id, current_user, db)
    enrollment = db.scalar(
        select(Enrollment)
        .where(Enrollment.id == enrollment_id, Enrollment.event_id == event_id)
        .options(joinedload(Enrollment.user))
    )
    if enrollment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Participant enrollment not found.")

    if enrollment.status not in {EnrollmentStatus.REGISTERED, EnrollmentStatus.ATTENDED}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only confirmed participants can be checked in.",
        )

    enrollment.status = EnrollmentStatus.ATTENDED
    enrollment.attendance_checked_at = datetime.now(UTC)
    db.commit()
    db.refresh(enrollment)
    return to_participant_read(enrollment)
