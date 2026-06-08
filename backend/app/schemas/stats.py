from pydantic import BaseModel


class RatingBreakdownRead(BaseModel):
    one_star: int
    two_star: int
    three_star: int
    four_star: int
    five_star: int


class EventStatsRead(BaseModel):
    event_id: int
    event_title: str
    capacity: int | None
    registered_count: int
    waitlisted_count: int
    cancelled_count: int
    attended_count: int
    available_slots: int | None
    occupancy_rate: float | None
    feedback_count: int
    average_rating: float | None
    material_count: int
    rating_breakdown: RatingBreakdownRead


class OrganizerOverviewStatsRead(BaseModel):
    total_events: int
    approved_events: int
    pending_events: int
    total_registered_participants: int
    total_feedback_entries: int


class MonthlyReportItemRead(BaseModel):
    month: str
    events_count: int


class OrganizerReportItemRead(BaseModel):
    organizer_id: int
    organizer_name: str
    events_count: int


class AdminReportsRead(BaseModel):
    total_events: int
    approved_events: int
    pending_events: int
    rejected_events: int
    average_participation_per_event: float
    monthly_events: list[MonthlyReportItemRead]
    top_organizers: list[OrganizerReportItemRead]
