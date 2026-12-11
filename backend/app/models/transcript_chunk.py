from sqlalchemy import ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class TranscriptChunk(Base):
    __tablename__ = "transcript_chunks"
    __table_args__ = (UniqueConstraint("meeting_id", "chunk_index", name="uq_transcript_chunks_meeting_index"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    meeting_id: Mapped[int] = mapped_column(ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    start_timestamp: Mapped[str] = mapped_column(String(16), nullable=False)
    end_timestamp: Mapped[str] = mapped_column(String(16), nullable=False)
    speaker_metadata: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    source_segment_indices: Mapped[list[int]] = mapped_column(JSON, nullable=False, default=list)
    faiss_vector_id: Mapped[int | None] = mapped_column(Integer, nullable=True, unique=True)

    meeting: Mapped["Meeting"] = relationship(back_populates="transcript_chunks")
