from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.event import Event, EventStatus
from app.models.feedback import Feedback
from app.models.user import User, UserRole
from app.schemas.feedback import (
    FeedbackCreate,
    FeedbackRead,
    FeedbackSentimentRead,
    FeedbackSentimentSummaryRead,
)
from app.services.sentiment import analyze_sentiment, summarize_sentiments

router = APIRouter()


def to_feedback_read(feedback: Feedback) -> FeedbackRead:
    return FeedbackRead.model_validate(
        {
            "id": feedback.id,
            "user_id": feedback.user_id,
            "user_name": feedback.user.full_name if feedback.user is not None else "",
            "event_id": feedback.event_id,
            "rating": feedback.rating,
            "comment": feedback.comment,
            "created_at": feedback.created_at,
        }
    )


@router.get("/events/{event_id}/feedback", response_model=list[FeedbackRead])
def list_event_feedback(event_id: int, db: Session = Depends(get_db)) -> list[FeedbackRead]:
    event = db.scalar(
        select(Event).where(
            Event.id == event_id,
            Event.status == EventStatus.APPROVED,
            Event.is_published.is_(True),
        )
    )
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

    statement = (
        select(Feedback)
        .where(Feedback.event_id == event_id)
        .options(joinedload(Feedback.user))
        .order_by(Feedback.created_at.desc())
    )
    feedback_entries = list(db.scalars(statement).all())
    return [to_feedback_read(entry) for entry in feedback_entries]


@router.post("/events/{event_id}/feedback", response_model=FeedbackRead, status_code=status.HTTP_201_CREATED)
def create_or_update_feedback(
    event_id: int,
    payload: FeedbackCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FeedbackRead:
    if current_user.role != UserRole.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only authenticated students can submit feedback.",
        )

    event = db.scalar(
        select(Event)
        .where(
            Event.id == event_id,
            Event.status == EventStatus.APPROVED,
            Event.is_published.is_(True),
        )
        .options(joinedload(Event.organizer))
    )
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

    event_end = event.end_at if event.end_at.tzinfo is not None else event.end_at.replace(tzinfo=UTC)
    if event_end > datetime.now(UTC):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Feedback can be submitted only after the event has ended.",
        )

    existing_feedback = db.scalar(
        select(Feedback)
        .where(Feedback.user_id == current_user.id, Feedback.event_id == event_id)
        .options(joinedload(Feedback.user))
    )

    if existing_feedback is None:
        existing_feedback = Feedback(
            user_id=current_user.id,
            event_id=event_id,
            rating=payload.rating,
            comment=payload.comment,
        )
        db.add(existing_feedback)
    else:
        existing_feedback.rating = payload.rating
        existing_feedback.comment = payload.comment

    db.commit()
    db.refresh(existing_feedback)
    existing_feedback.user = current_user
    return to_feedback_read(existing_feedback)


@router.get("/events/{event_id}/feedback/sentiment", response_model=FeedbackSentimentSummaryRead)
def analyze_event_feedback_sentiment(
    event_id: int,
    db: Session = Depends(get_db),
) -> FeedbackSentimentSummaryRead:
    event = db.scalar(
        select(Event).where(
            Event.id == event_id,
            Event.status == EventStatus.APPROVED,
            Event.is_published.is_(True),
        )
    )
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

    feedback_entries = list(
        db.scalars(
            select(Feedback)
            .where(Feedback.event_id == event_id)
            .options(joinedload(Feedback.user))
            .order_by(Feedback.created_at.desc())
        ).all()
    )

    sentiment_entries: list[FeedbackSentimentRead] = []
    sentiment_labels: list[str] = []
    for feedback in feedback_entries:
        sentiment, sentiment_score = analyze_sentiment(feedback.comment, feedback.rating)
        sentiment_labels.append(sentiment)
        sentiment_entries.append(
            FeedbackSentimentRead(
                feedback_id=feedback.id,
                user_name=feedback.user.full_name if feedback.user is not None else "",
                rating=feedback.rating,
                comment=feedback.comment,
                sentiment=sentiment,
                sentiment_score=sentiment_score,
            )
        )

    summary = summarize_sentiments(sentiment_labels)
    return FeedbackSentimentSummaryRead(
        positive=int(summary["positive"]),
        neutral=int(summary["neutral"]),
        negative=int(summary["negative"]),
        dominant=str(summary["dominant"]),
        entries=sentiment_entries,
    )
