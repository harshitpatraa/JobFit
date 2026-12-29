from datetime import datetime

from pydantic import BaseModel

from app.schemas.resume import ATSReport, AnalysisResponse


class MatchSummary(BaseModel):
    id: int
    job_title: str | None
    match_percent: float
    created_at: datetime


class HistoryItem(BaseModel):
    id: int
    filename: str
    candidate_name: str | None
    overall: int
    grade: str
    created_at: datetime
    match_count: int


class SavedAnalysis(AnalysisResponse):
    created_at: datetime
    matches: list[MatchSummary]


class SubscoreDelta(BaseModel):
    name: str
    before: int
    after: int
    change: int


class Comparison(BaseModel):
    base_id: int
    other_id: int
    overall_before: int
    overall_after: int
    overall_change: int
    subscores: list[SubscoreDelta]


__all__ = ["ATSReport"]
