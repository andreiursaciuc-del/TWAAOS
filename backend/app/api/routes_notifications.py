from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.dependencies import require_student
from app.db.session import get_db
from app.models.enrollment import Enrollment, EnrollmentStatus
from app.models.event import Event, EventStatus
from app.models.user import User
from app.schemas.notification import ReminderRead

router = APIRouter()


def classify_registered_reminder(hours_until_start: int) -> tuple[str, str, str]:
    if hours_until_start <= 6:
        return (
            "starting_soon",
            "high",
            "Evenimentul incepe foarte curand. Verifica detaliile de participare si pregateste-te.",
        )
    if hours_until_start <= 24:
        return (
            "tomorrow",
            "medium",
            "Evenimentul la care esti inscris are loc in urmatoarele 24 de ore.",
        )
    if hours_until_start <= 72:
        return (
            "this_week",
            "low",
            "Evenimentul la care esti inscris are loc in urmatoarele 3 zile.",
        )
    return (
        "upcoming",
        "info",
        "Ai un eveniment viitor confirmat in platforma.",
    )


@router.get("/notifications/reminders", response_model=list[ReminderRead])
def list_student_reminders(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student),
) -> list[ReminderRead]:
    now = datetime.now(UTC)
    enrollments = db.scalars(
        select(Enrollment)
        .options(selectinload(Enrollment.event))
        .join(Event, Enrollment.event_id == Event.id)
        .where(
            Enrollment.user_id == current_user.id,
            Enrollment.status.in_([EnrollmentStatus.REGISTERED, EnrollmentStatus.WAITLISTED]),
            Event.status == EventStatus.APPROVED,
            Event.is_published.is_(True),
            Event.end_at > now,
        )
        .order_by(Event.start_at.asc())
    ).all()

    reminders: list[ReminderRead] = []
    for enrollment in enrollments:
        event = enrollment.event
        start_at = event.start_at if event.start_at.tzinfo is not None else event.start_at.replace(tzinfo=UTC)
        hours_until_start = max(int((start_at - now).total_seconds() // 3600), 0)

        if enrollment.status == EnrollmentStatus.WAITLISTED:
            reminder_type = "waitlist"
            severity = "medium"
            message = "Esti pe lista de asteptare. Urmareste disponibilitatea locurilor pentru acest eveniment."
        else:
            reminder_type, severity, message = classify_registered_reminder(hours_until_start)

        reminders.append(
            ReminderRead(
                event_id=event.id,
                event_title=event.title,
                event_start_at=event.start_at,
                event_end_at=event.end_at,
                location=event.location,
                participation_mode=event.participation_mode.value,
                enrollment_status=enrollment.status,
                reminder_type=reminder_type,
                severity=severity,
                message=message,
                hours_until_start=hours_until_start,
            )
        )

    return reminders
