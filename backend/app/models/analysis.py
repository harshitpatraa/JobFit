from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, JSONType
from app.models.user import utcnow


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String(255))
    candidate_name: Mapped[str | None] = mapped_column(String(120))
    overall: Mapped[int] = mapped_column(Integer)
    grade: Mapped[str] = mapped_column(String(20))
    document: Mapped[dict] = mapped_column(JSONType)
    parsed: Mapped[dict] = mapped_column(JSONType)
    ats: Mapped[dict] = mapped_column(JSONType)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    user = relationship("User", back_populates="analyses")
    matches = relationship("MatchRecord", back_populates="analysis", cascade="all, delete-orphan", passive_deletes=True,
                           order_by="MatchRecord.id.desc()")


class MatchRecord(Base):
    __tablename__ = "match_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_id: Mapped[int] = mapped_column(ForeignKey("analyses.id", ondelete="CASCADE"), index=True)
    job_title: Mapped[str | None] = mapped_column(String(200))
    match_percent: Mapped[float] = mapped_column(Float)
    result: Mapped[dict] = mapped_column(JSONType)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    analysis = relationship("Analysis", back_populates="matches")
