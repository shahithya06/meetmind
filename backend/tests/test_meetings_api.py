import hashlib
import asyncio
from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ActionItem, Meeting, TranscriptChunk, TranscriptSegment
from app.services.embeddings import EmbeddingService
from app.services.ingestion import TranscriptIngestionService, TranscriptProcessingError
from app.services.vector_store import FaissVectorStore
from conftest import ApiClient


def test_meeting_list_and_metadata(client: ApiClient, db_factory: Session) -> None:
    meeting = Meeting(
        title="Planning session", original_filename="planning.txt", meeting_date=date(2026, 12, 10), duration=120,
        participants=["Ari"], status="processed", source_sha256=hashlib.sha256(b"source").hexdigest(), source_text="[00:00:01] Ari: Hello.",
    )
    db_factory.add(meeting)
    db_factory.commit()

    response = client.get("/api/v1/meetings")
    assert response.status_code == 200
    assert response.json()[0]["title"] == "Planning session"
    metadata = client.get(f"/api/v1/meetings/{meeting.id}")
    assert metadata.status_code == 200
    assert metadata.json()["participants"] == ["Ari"]
    processing = client.get(f"/api/v1/meetings/{meeting.id}/status")
    assert processing.status_code == 200
    assert processing.json()["status"] == "processed"
    transcript = client.get(f"/api/v1/meetings/{meeting.id}/transcript")
    assert transcript.status_code == 200
    assert transcript.json()["source_text"] == meeting.source_text


def test_delete_meeting_cascades_transcript_and_action_rows(client: ApiClient, db_factory: Session) -> None:
    source = "[00:00:01] Ari: Hello."
    meeting = Meeting(
        title="To delete", original_filename="delete.txt", meeting_date=date(2026, 12, 10), duration=None,
        participants=["Ari"], status="failed", source_sha256=hashlib.sha256(source.encode()).hexdigest(), source_text=source,
    )
    db_factory.add(meeting)
    db_factory.flush()
    db_factory.add(TranscriptSegment(meeting_id=meeting.id, speaker="Ari", timestamp="00:00:01", content="Hello.", segment_index=0))
    db_factory.add(TranscriptChunk(meeting_id=meeting.id, chunk_index=0, content="[00:00:01] Ari: Hello.", start_timestamp="00:00:01", end_timestamp="00:00:01", speaker_metadata=["Ari"], source_segment_indices=[0]))
    db_factory.add(ActionItem(meeting_id=meeting.id, description="Follow up", status="pending"))
    db_factory.commit()

    response = client.delete(f"/api/v1/meetings/{meeting.id}")
    assert response.status_code == 204
    assert client.get(f"/api/v1/meetings/{meeting.id}").status_code == 404


def test_delete_meeting_removes_its_faiss_vector(client: ApiClient, db_factory: Session, tmp_path, monkeypatch) -> None:
    from app.api import meetings as meetings_api

    vector_store = FaissVectorStore(tmp_path / "test.faiss", dimension=3)
    monkeypatch.setattr(meetings_api, "get_vector_store", lambda: vector_store)
    source = "[00:00:01] Ari: Hello."
    meeting = Meeting(
        title="Indexed meeting", original_filename="indexed.txt", meeting_date=date(2026, 12, 10), duration=None,
        participants=["Ari"], status="processed", source_sha256=hashlib.sha256(source.encode()).hexdigest(), source_text=source,
    )
    db_factory.add(meeting)
    db_factory.flush()
    chunk = TranscriptChunk(meeting_id=meeting.id, chunk_index=0, content=source, start_timestamp="00:00:01", end_timestamp="00:00:01", speaker_metadata=["Ari"], source_segment_indices=[0])
    db_factory.add(chunk)
    db_factory.flush()
    chunk.faiss_vector_id = chunk.id
    db_factory.commit()
    vector_store.add([chunk.id], [[1.0, 0.0, 0.0]])

    response = client.delete(f"/api/v1/meetings/{meeting.id}")
    assert response.status_code == 204
    assert vector_store.vector_ids() == set()


def test_missing_openai_key_keeps_transcript_as_failed(db_factory: Session, tmp_path) -> None:
    source = "[00:00:01] Ari: A real transcript line."
    service = TranscriptIngestionService(
        embedder=EmbeddingService(api_key=""),
        vector_store=FaissVectorStore(tmp_path / "unused.faiss"),
    )
    with pytest.raises(TranscriptProcessingError, match="OPENAI_API_KEY"):
        asyncio.run(service.ingest(db_factory, "meeting.txt", source))

    meeting = db_factory.scalar(select(Meeting).where(Meeting.source_sha256 == hashlib.sha256(source.encode()).hexdigest()))
    assert meeting is not None
    assert meeting.status == "failed"
    assert meeting.source_text == source
    assert len(meeting.transcript_segments) == 1


def test_transcript_validation_errors(client: ApiClient) -> None:
    unsupported = client.post("/api/v1/meetings/upload", files={"file": ("notes.pdf", b"text", "application/pdf")})
    assert unsupported.status_code == 415

    malformed = client.post("/api/v1/meetings/upload", files={"file": ("notes.txt", b"no speaker labels", "text/plain")})
    assert malformed.status_code == 422
    assert "Expected [HH:MM:SS] Speaker: text" in malformed.json()["detail"]


def test_duplicate_transcript_returns_existing_meeting_id(client: ApiClient, db_factory: Session) -> None:
    source = "[00:00:01] Ari: Hello."
    meeting = Meeting(
        title="Existing", original_filename="existing.txt", meeting_date=date(2026, 12, 10), duration=None,
        participants=["Ari"], status="failed", source_sha256=hashlib.sha256(source.encode()).hexdigest(), source_text=source,
    )
    db_factory.add(meeting)
    db_factory.commit()

    response = client.post("/api/v1/meetings/upload", files={"file": ("renamed.txt", source.encode(), "text/plain")})
    assert response.status_code == 409
    assert response.json()["detail"]["existing_meeting_id"] == meeting.id
