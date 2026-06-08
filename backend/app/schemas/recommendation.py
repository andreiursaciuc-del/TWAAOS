from pydantic import BaseModel

from app.schemas.event import EventRead


class RecommendationRead(BaseModel):
    event: EventRead
    score: int
    reason: str
