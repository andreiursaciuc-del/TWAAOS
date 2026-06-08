from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FeedbackCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)


class FeedbackRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    user_name: str
    event_id: int
    rating: int
    comment: str | None
    created_at: datetime


class FeedbackSentimentRead(BaseModel):
    feedback_id: int
    user_name: str
    rating: int
    comment: str | None
    sentiment: str
    sentiment_score: int


class FeedbackSentimentSummaryRead(BaseModel):
    positive: int
    neutral: int
    negative: int
    dominant: str
    entries: list[FeedbackSentimentRead]
