import hashlib
import logging
import re
from datetime import date, datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Meeting, TranscriptChunk, TranscriptSegment
from app.services.chunking import chunk_segments
from app.services.embeddings import EmbeddingConfigurationError, EmbeddingService
from app.services.transcript_parser import parse_transcript, timestamp_to_seconds
from app.services.vector_store import FaissUnavailableError, FaissVectorStore

logger = logging.getLogger(__name__)


class TranscriptValidationError(ValueError):
    pass


class DuplicateTranscriptError(ValueError):
    def __init__(self, meeting_id: int) -> None:
        super().__init__("This transcript has already been uploaded")
        self.meeting_id = meeting_id


class TranscriptProcessingError(RuntimeError):
    def __init__(self, message: str, meeting_id: int, status_code: int = 502) -> None:
        super().__init__(message)
        self.meeting_id = meeting_id
        self.status_code = status_code


def safe_filename(filename: str | None) -> str:
    normalized = (filename or "").replace("\\", "/")
    name = Path(normalized).name
    name = re.sub(r"[\x00-\x1f\x7f]", "", name).strip()
    if not name or len(name) > 255:
        raise TranscriptValidationError("A valid filename of at most 255 characters is required")
    return name


class TranscriptIngestionService:
    def __init__(self, embedder: EmbeddingService, vector_store: FaissVectorStore) -> None:
        self.embedder = embedder
        self.vector_store = vector_store

    async def ingest(
        self,
        db: Session,
        filename: str,
        source_text: str,
        title: str | None = None,
        meeting_date: date | None = None,
    ) -> tuple[Meeting, list[str]]:
        parsed = parse_transcript(source_text.lstrip("\ufeff"))
        if not parsed.segments:
            detail = "No valid timestamped speaker lines were found. Expected [HH:MM:SS] Speaker: text."
            if parsed.warnings:
                detail += f" {parsed.warnings[0]}"
            raise TranscriptValidationError(detail)

        settings = get_settings()
        chunk_data = chunk_segments(parsed.segments, settings.chunk_max_characters, settings.chunk_overlap_characters)
        source_hash = hashlib.sha256(source_text.encode("utf-8")).hexdigest()
        existing = db.scalar(select(Meeting).where(Meeting.source_sha256 == source_hash))
        if existing:
            raise DuplicateTranscriptError(existing.id)

        seconds = [timestamp_to_seconds(segment.timestamp) for segment in parsed.segments]
        duration = max(0, max(seconds) - min(seconds)) if len(seconds) > 1 else None
        participants = list(dict.fromkeys(segment.speaker for segment in parsed.segments))
        meeting = Meeting(
            title=(title or Path(filename).stem).strip()[:240] or Path(filename).stem[:240],
            original_filename=filename,
            meeting_date=meeting_date or datetime.now(timezone.utc).date(),
            duration=duration,
            participants=participants,
            status="processing",
            source_sha256=source_hash,
            source_text=source_text,
        )
        db.add(meeting)
        try:
            db.flush()
            db.add_all([
                TranscriptSegment(meeting_id=meeting.id, speaker=segment.speaker, timestamp=segment.timestamp, content=segment.content, segment_index=segment.segment_index)
                for segment in parsed.segments
            ])
            db.add_all([
                TranscriptChunk(
                    meeting_id=meeting.id,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    start_timestamp=chunk.start_timestamp,
                    end_timestamp=chunk.end_timestamp,
                    speaker_metadata=chunk.speaker_metadata,
                    source_segment_indices=chunk.source_segment_indices,
                )
                for chunk in chunk_data
            ])
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            existing = db.scalar(select(Meeting).where(Meeting.source_sha256 == source_hash))
            if existing:
                raise DuplicateTranscriptError(existing.id) from exc
            raise

        chunks = list(db.scalars(select(TranscriptChunk).where(TranscriptChunk.meeting_id == meeting.id).order_by(TranscriptChunk.chunk_index)))
        try:
            vectors = await self.embedder.embed([chunk.content for chunk in chunks])
            if not vectors:
                raise TranscriptProcessingError("No embeddings were generated")
            self.vector_store.add([chunk.id for chunk in chunks], vectors)
            for chunk in chunks:
                chunk.faiss_vector_id = chunk.id
            meeting.status = "processed"
            meeting.processing_error = None
            db.commit()
        except EmbeddingConfigurationError:
            self._mark_failed(db, meeting, chunks, "OPENAI_API_KEY is not configured")
            raise TranscriptProcessingError("OPENAI_API_KEY is not configured", meeting.id, status_code=503)
        except FaissUnavailableError:
            self._mark_failed(db, meeting, chunks, "faiss-cpu is not installed")
            raise TranscriptProcessingError("faiss-cpu is not installed", meeting.id, status_code=503)
        except Exception as exc:
            logger.exception("Transcript processing failed for meeting_id=%s", meeting.id)
            try:
                self.vector_store.remove([chunk.id for chunk in chunks])
            except Exception:
                logger.exception("Unable to roll back FAISS entries for meeting_id=%s", meeting.id)
            self._mark_failed(db, meeting, chunks, "Embedding generation or vector indexing failed. Check server logs.")
            raise TranscriptProcessingError("Transcript was saved, but embedding/index processing failed", meeting.id) from exc

        db.refresh(meeting)
        return meeting, parsed.warnings

    @staticmethod
    def _mark_failed(db: Session, meeting: Meeting, chunks: list[TranscriptChunk], message: str) -> None:
        db.rollback()
        stored_meeting = db.get(Meeting, meeting.id)
        if stored_meeting is not None:
            stored_meeting.status = "failed"
            stored_meeting.processing_error = message
            for chunk in chunks:
                stored_chunk = db.get(TranscriptChunk, chunk.id)
                if stored_chunk is not None:
                    stored_chunk.faiss_vector_id = None
            db.commit()
