from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, Integer, JSON, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Meeting(Base):
    __tablename__ = "meetings"
    __table_args__ = (
        UniqueConstraint("source_sha256", name="uq_meetings_source_sha256"),
        CheckConstraint("status IN ('processing', 'processed', 'failed')", name="ck_meetings_status"),
        CheckConstraint("analysis_status IN ('pending', 'processing', 'completed', 'failed')", name="ck_meetings_analysis_status"),
        CheckConstraint("duration IS NULL OR duration >= 0", name="ck_meetings_duration_nonnegative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    meeting_date: Mapped[date] = mapped_column(Date, nullable=False)
    duration: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="Duration in seconds")
    participants: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="processing", index=True)
    source_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    source_text: Mapped[str] = mapped_column(Text, nullable=False)
    processing_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    discussion_topics: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    key_decisions: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    analysis_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending", index=True)
    analysis_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    transcript_segments: Mapped[list["TranscriptSegment"]] = relationship(back_populates="meeting", cascade="all, delete-orphan", passive_deletes=True, order_by="TranscriptSegment.segment_index")
    transcript_chunks: Mapped[list["TranscriptChunk"]] = relationship(back_populates="meeting", cascade="all, delete-orphan", passive_deletes=True)
    action_items: Mapped[list["ActionItem"]] = relationship(back_populates="meeting", cascade="all, delete-orphan", passive_deletes=True)
