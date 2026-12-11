import logging
from datetime import date

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.db.session import get_db
from app.models import Meeting, TranscriptChunk
from app.schemas.meeting import MeetingIntelligenceRead, MeetingRead, MeetingUploadRead, ProcessingStatusRead, TranscriptRead
from app.services.embeddings import EmbeddingService
from app.services.ingestion import DuplicateTranscriptError, TranscriptIngestionService, TranscriptProcessingError, TranscriptValidationError, safe_filename
from app.services.intelligence import IntelligenceAnalysisError, MeetingIntelligenceService
from app.services.vector_factory import get_vector_store

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/meetings", tags=["meetings"])


def get_ingestion_service() -> TranscriptIngestionService:
    settings = get_settings()
    return TranscriptIngestionService(
        embedder=EmbeddingService(batch_size=settings.embedding_batch_size),
        vector_store=get_vector_store(),
    )


def get_intelligence_service() -> MeetingIntelligenceService:
    return MeetingIntelligenceService()


def _intelligence_read(meeting: Meeting) -> MeetingIntelligenceRead:
    return MeetingIntelligenceRead(
        meeting_id=meeting.id,
        analysis_status=meeting.analysis_status,
        analysis_error=meeting.analysis_error,
        summary=meeting.summary,
        discussion_topics=meeting.discussion_topics or [],
        key_decisions=meeting.key_decisions or [],
        action_items=meeting.action_items,
    )


@router.post("/upload", response_model=MeetingUploadRead, status_code=status.HTTP_201_CREATED)
async def upload_meeting(
    file: UploadFile = File(...),
    title: str | None = Form(default=None, max_length=240),
    meeting_date: date | None = Form(default=None),
    db: Session = Depends(get_db),
    ingestion: TranscriptIngestionService = Depends(get_ingestion_service),
    intelligence: MeetingIntelligenceService = Depends(get_intelligence_service),
) -> MeetingUploadRead:
    try:
        try:
            filename = safe_filename(file.filename)
        except TranscriptValidationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if not filename.lower().endswith(".txt"):
            raise HTTPException(status_code=415, detail="Only .txt transcript files are supported")
        settings = get_settings()
        contents = bytearray()
        while block := await file.read(64 * 1024):
            contents.extend(block)
            if len(contents) > settings.upload_max_bytes:
                raise HTTPException(status_code=413, detail=f"Transcript exceeds the {settings.upload_max_bytes // (1024 * 1024)} MB upload limit")
        if not contents:
            raise HTTPException(status_code=422, detail="Transcript file is empty")
        try:
            source_text = bytes(contents).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise HTTPException(status_code=422, detail="Transcript must be UTF-8 encoded text") from exc
        try:
            meeting, warnings = await ingestion.ingest(db, filename, source_text, title, meeting_date)
        except TranscriptValidationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except DuplicateTranscriptError as exc:
            raise HTTPException(status_code=409, detail={"message": str(exc), "existing_meeting_id": exc.meeting_id}) from exc
        except TranscriptProcessingError as exc:
            raise HTTPException(status_code=exc.status_code, detail={"message": str(exc), "meeting_id": exc.meeting_id}) from exc
        try:
            await intelligence.analyse(db, meeting.id)
        except IntelligenceAnalysisError:
            # Keep successful transcript parsing and FAISS indexing even if GPT is unavailable.
            db.refresh(meeting)
            logger.warning("Transcript indexed but intelligence analysis failed: meeting_id=%s", meeting.id)
        return MeetingUploadRead(
            **MeetingRead.model_validate(meeting).model_dump(),
            segments_created=len(meeting.transcript_segments),
            chunks_created=len(meeting.transcript_chunks),
            warnings=warnings,
        )
    finally:
        await file.close()


@router.get("", response_model=list[MeetingRead])
def list_meetings(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[Meeting]:
    statement = select(Meeting).order_by(Meeting.meeting_date.desc(), Meeting.created_at.desc()).limit(limit).offset(offset)
    return list(db.scalars(statement))


@router.get("/{meeting_id}", response_model=MeetingRead)
def get_meeting(meeting_id: int, db: Session = Depends(get_db)) -> Meeting:
    meeting = db.get(Meeting, meeting_id)
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return meeting


@router.get("/{meeting_id}/transcript", response_model=TranscriptRead)
def get_transcript(meeting_id: int, db: Session = Depends(get_db)) -> TranscriptRead:
    meeting = db.scalar(select(Meeting).options(selectinload(Meeting.transcript_segments)).where(Meeting.id == meeting_id))
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return TranscriptRead(
        meeting_id=meeting.id,
        original_filename=meeting.original_filename,
        source_text=meeting.source_text,
        segments=meeting.transcript_segments,
    )


@router.get("/{meeting_id}/intelligence", response_model=MeetingIntelligenceRead)
def get_meeting_intelligence(meeting_id: int, db: Session = Depends(get_db)) -> MeetingIntelligenceRead:
    meeting = db.scalar(select(Meeting).options(selectinload(Meeting.action_items)).where(Meeting.id == meeting_id))
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return _intelligence_read(meeting)


@router.post("/{meeting_id}/analyse", response_model=MeetingIntelligenceRead)
async def analyse_meeting(
    meeting_id: int,
    db: Session = Depends(get_db),
    intelligence: MeetingIntelligenceService = Depends(get_intelligence_service),
) -> MeetingIntelligenceRead:
    try:
        meeting = await intelligence.analyse(db, meeting_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except IntelligenceAnalysisError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    meeting = db.scalar(select(Meeting).options(selectinload(Meeting.action_items)).where(Meeting.id == meeting_id))
    return _intelligence_read(meeting)


@router.get("/{meeting_id}/status", response_model=ProcessingStatusRead)
def get_meeting_status(meeting_id: int, db: Session = Depends(get_db)) -> ProcessingStatusRead:
    meeting = db.get(Meeting, meeting_id)
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return ProcessingStatusRead(meeting_id=meeting.id, status=meeting.status, processing_error=meeting.processing_error)


@router.delete("/{meeting_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_meeting(meeting_id: int, db: Session = Depends(get_db)) -> None:
    meeting = db.scalar(select(Meeting).options(selectinload(Meeting.transcript_chunks)).where(Meeting.id == meeting_id))
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found")
    vector_ids = [chunk.faiss_vector_id for chunk in meeting.transcript_chunks if chunk.faiss_vector_id is not None]
    vector_store = get_vector_store()
    removed_vectors = vector_store.remove(vector_ids)
    try:
        db.delete(meeting)
        db.commit()
    except Exception:
        db.rollback()
        if removed_vectors:
            try:
                vector_store.add([item[0] for item in removed_vectors], [item[1] for item in removed_vectors])
            except Exception:
                logger.exception("Failed to restore FAISS entries after meeting delete rollback: meeting_id=%s", meeting_id)
        raise
