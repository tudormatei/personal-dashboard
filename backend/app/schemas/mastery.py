from datetime import date
from typing import Annotated, List, Optional

from pydantic import BaseModel, Field, StringConstraints

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)
]


class HistoryEntry(BaseModel):
    date: date
    hours: float


class Milestone(BaseModel):
    label: str
    hours: float
    short_label: Optional[str] = None


class ActivityCreateRequest(BaseModel):
    name: Name
    starting_hours: float = Field(default=0, ge=0, le=100_000)
    max_hours: float = Field(default=10000, ge=1, le=100_000)


class ActivityUpdateRequest(BaseModel):
    name: Name
    max_hours: float = Field(ge=1, le=100_000)


class LogHoursRequest(BaseModel):
    hours: float = Field(ge=0.01, le=24)
    entry_date: Optional[date] = None


class LoggedDayUpdateRequest(BaseModel):
    hours: float = Field(ge=0.01, le=24)
    entry_date: date


class ActivityStats(BaseModel):
    today_hours: float
    weekly_hours: float
    monthly_hours: float
    streak_days: int
    remaining_hours: float
    progress_pct: float


class NextMilestone(BaseModel):
    label: str
    hours: float
    short_label: Optional[str] = None
    distance_hours: float
    progress_pct: int


class ActivityResponse(BaseModel):
    id: int
    name: str
    max_hours: float
    total_hours: float
    milestones: List[Milestone]
    history: List[HistoryEntry]
    current_level: str
    next_milestone: Optional[NextMilestone] = None
    stats: ActivityStats
    completed_milestones: List[Milestone]
