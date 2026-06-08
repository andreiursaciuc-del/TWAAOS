from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import require_student
from app.db.session import get_db
from app.models.enrollment import Enrollment, EnrollmentStatus
from app.models.event import Event, EventStatus
from app.models.feedback import Feedback
from app.models.user import User
from app.schemas.event import EventRead
from app.schemas.recommendation import RecommendationRead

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


@router.get("/recommendations", response_model=list[RecommendationRead])
def list_student_recommendations(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student),
) -> list[RecommendationRead]:
    now = datetime.now(UTC)

    active_enrollments = db.scalars(
        select(Enrollment).where(
            Enrollment.user_id == current_user.id,
            Enrollment.status.in_([EnrollmentStatus.REGISTERED, EnrollmentStatus.WAITLISTED]),
        )
    ).all()
    excluded_event_ids = {enrollment.event_id for enrollment in active_enrollments}

    historical_enrollments = db.scalars(
        select(Enrollment)
        .join(Event, Enrollment.event_id == Event.id)
        .where(
            Enrollment.user_id == current_user.id,
            Enrollment.status.in_(
                [
                    EnrollmentStatus.REGISTERED,
                    EnrollmentStatus.WAITLISTED,
                    EnrollmentStatus.ATTENDED,
                    EnrollmentStatus.CANCELLED,
                ]
            ),
        )
        .options(joinedload(Enrollment.event))
    ).all()

    feedback_entries = db.scalars(
        select(Feedback)
        .join(Event, Feedback.event_id == Event.id)
        .where(Feedback.user_id == current_user.id)
        .options(joinedload(Feedback.event))
    ).all()

    category_counter: Counter[str] = Counter()
    mode_counter: Counter[str] = Counter()

    for enrollment in historical_enrollments:
        if enrollment.event is None:
            continue
        category_counter[enrollment.event.category] += 1
        mode_counter[enrollment.event.participation_mode.value] += 1

    for feedback in feedback_entries:
        if feedback.event is None or feedback.rating < 4:
            continue
        category_counter[feedback.event.category] += 3
        mode_counter[feedback.event.participation_mode.value] += 2

    preferred_category = category_counter.most_common(1)[0][0] if category_counter else None
    preferred_mode = mode_counter.most_common(1)[0][0] if mode_counter else None

    candidate_events = db.scalars(
        select(Event)
        .where(
            Event.status == EventStatus.APPROVED,
            Event.is_published.is_(True),
            Event.end_at > now,
        )
        .options(joinedload(Event.organizer))
        .order_by(Event.start_at.asc())
    ).all()

    recommendations: list[RecommendationRead] = []
    for event in candidate_events:
        if event.id in excluded_event_ids:
            continue

        score = 0
        reasons: list[str] = []

        if current_user.faculty and event.faculty == current_user.faculty:
            score += 3
            reasons.append("se potriveste cu facultatea studentului")

        if preferred_category and event.category == preferred_category:
            score += 4
            reasons.append("urmeaza categoria preferata din istoricul tau")

        if preferred_mode and event.participation_mode.value == preferred_mode:
            score += 2
            reasons.append("foloseste modalitatea de participare preferata de tine")

        if event.is_free_entry:
            score += 1
            reasons.append("are intrare libera")

        if event.registration_url:
            score += 1

        if score == 0:
            score = 1
            reasons.append("este un eveniment viitor public disponibil")

        recommendations.append(
            RecommendationRead(
                event=to_event_read(event),
                score=score,
                reason=reasons[0],
            )
        )

    recommendations.sort(
        key=lambda item: (
            -item.score,
            item.event.start_at,
        )
    )
    return recommendations[:5]
