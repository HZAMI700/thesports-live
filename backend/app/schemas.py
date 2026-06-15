from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, HttpUrl


MatchStatus = Literal['upcoming', 'live', 'finished']


class MatchRecord(BaseModel):
    id: str
    sport: str
    competition: str
    home_team: str
    away_team: str
    home_logo: Optional[HttpUrl | str] = None
    away_logo: Optional[HttpUrl | str] = None
    kickoff_time: Optional[datetime] = None
    status: MatchStatus
    minute: Optional[str] = None
    home_score: Optional[int] = None
    away_score: Optional[int] = None
    source_url: str
    last_updated: datetime


class MatchListResponse(BaseModel):
    matches: list[MatchRecord]
    last_updated: datetime
    source: str
    count: int


class HealthResponse(BaseModel):
    status: str
    database: str
    live_cached_items: int
    upcoming_cached_items: int
    results_cached_items: int


class RefreshRequest(BaseModel):
    token: str
    categories: list[str] | None = None
