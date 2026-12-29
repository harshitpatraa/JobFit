from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.analysis import Analysis, MatchRecord
from app.models.user import User
from app.schemas.history import Comparison, HistoryItem, MatchSummary, SavedAnalysis, SubscoreDelta
from app.schemas.match import MatchResult
from app.schemas.resume import AnalysisResponse


def save_analysis(db: Session, user: User, result: AnalysisResponse) -> int:
    row = Analysis(user_id=user.id, filename=result.document.filename[:255], candidate_name=result.parsed.contact.name,
                   overall=result.ats.overall, grade=result.ats.grade, document=result.document.model_dump(),
                   parsed=result.parsed.model_dump(), ats=result.ats.model_dump())
    db.add(row)
    db.commit()
    return row.id


def save_match(db: Session, user: User, analysis_id: int, result: MatchResult) -> None:
    owned = db.scalar(select(Analysis.id).where(Analysis.id == analysis_id, Analysis.user_id == user.id))
    if owned is None:
        return  # silently skip: matching still works, it just isn't attached to someone else's record
    db.add(MatchRecord(analysis_id=owned, job_title=result.job.title, match_percent=result.match_percent,
                       result=result.model_dump()))
    db.commit()


def list_history(db: Session, user: User) -> list[HistoryItem]:
    counts = dict(db.execute(select(MatchRecord.analysis_id, func.count()).group_by(MatchRecord.analysis_id)).all())
    rows = db.scalars(select(Analysis).where(Analysis.user_id == user.id).order_by(Analysis.created_at.desc(), Analysis.id.desc()))
    return [HistoryItem(id=a.id, filename=a.filename, candidate_name=a.candidate_name, overall=a.overall,
                        grade=a.grade, created_at=a.created_at, match_count=counts.get(a.id, 0)) for a in rows]


def get_owned(db: Session, user: User, analysis_id: int) -> Analysis | None:
    return db.scalar(select(Analysis).where(Analysis.id == analysis_id, Analysis.user_id == user.id))


def to_saved(a: Analysis) -> SavedAnalysis:
    return SavedAnalysis(id=a.id, document=a.document, parsed=a.parsed, ats=a.ats, created_at=a.created_at,
                         matches=[MatchSummary(id=m.id, job_title=m.job_title, match_percent=m.match_percent,
                                               created_at=m.created_at) for m in a.matches])


def compare(base: Analysis, other: Analysis) -> Comparison:
    before = {s["name"]: s["score"] for s in base.ats["subscores"]}
    deltas = [SubscoreDelta(name=s["name"], before=before.get(s["name"], 0), after=s["score"],
                            change=s["score"] - before.get(s["name"], 0)) for s in other.ats["subscores"]]
    return Comparison(base_id=base.id, other_id=other.id, overall_before=base.overall, overall_after=other.overall,
                      overall_change=other.overall - base.overall, subscores=deltas)
