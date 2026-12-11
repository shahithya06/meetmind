import hashlib
from datetime import date
from types import SimpleNamespace

import pytest
from sqlalchemy.orm import Session

from app.api.chat import get_chat_service
from app.api.meetings import get_ingestion_service, get_intelligence_service
from app.main import app
from app.models import Meeting, TranscriptChunk, TranscriptSegment
from app.schemas.chat import ChatRequest
from app.services.chat import ConversationalRAGService
from app.services.ingestion import TranscriptIngestionService
from app.services.intelligence import MeetingIntelligenceService
from app.services.retrieval import TranscriptRetrievalService
from app.services.vector_store import FaissVectorStore, VectorHit
from conftest import ApiClient


def run_immediate(coroutine):
    try:
        coroutine.send(None)
    except StopIteration as result:
        return result.value
    raise AssertionError("Mocked operation unexpectedly yielded to an event loop")


class FakeEmbedder:
    async def embed(self, _texts):
        return [[1.0, 0.0]]


class FakeVectorStore:
    def __init__(self, hits):
        self.hits = hits
        self.allowed_ids = None

    def search(self, _vector, limit=10, allowed_vector_ids=None):
        self.allowed_ids = allowed_vector_ids
        matches = [hit for hit in self.hits if allowed_vector_ids is None or hit.vector_id in allowed_vector_ids]
        return matches[:limit]


class FakeLLM:
    def __init__(self, answer="Sam will send the guide [S1].", error=None):
        self.answer = answer
        self.error = error
        self.messages = None
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    async def create(self, **kwargs):
        self.messages = kwargs["messages"]
        if self.error:
            raise self.error
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=self.answer))])


def add_chunk(db: Session, title: str, speaker: str, content: str, timestamp: str) -> tuple[Meeting, TranscriptChunk]:
    source = f"[{timestamp}] {speaker}: {content}"
    meeting = Meeting(
        title=title,
        original_filename=f"{title}.txt",
        meeting_date=date(2026, 12, 10),
        participants=[speaker],
        status="processed",
        source_sha256=hashlib.sha256(source.encode()).hexdigest(),
        source_text=source,
    )
    db.add(meeting)
    db.flush()
    segment = TranscriptSegment(meeting_id=meeting.id, speaker=speaker, timestamp=timestamp, content=content, segment_index=0)
    db.add(segment)
    chunk = TranscriptChunk(
        meeting_id=meeting.id,
        chunk_index=0,
        content=source,
        start_timestamp=timestamp,
        end_timestamp=timestamp,
        speaker_metadata=[speaker],
        source_segment_indices=[0],
    )
    db.add(chunk)
    db.flush()
    chunk.faiss_vector_id = chunk.id
    db.commit()
    return meeting, chunk


def test_retrieval_filters_hits_to_requested_meeting(db_factory: Session):
    first_meeting, first_chunk = add_chunk(db_factory, "Launch planning", "Sam", "I will send the guide.", "00:00:10")
    _, second_chunk = add_chunk(db_factory, "Budget review", "Mira", "We approved the budget.", "00:01:00")
    store = FakeVectorStore([VectorHit(first_chunk.id, 0.9), VectorHit(second_chunk.id, 0.8)])

    hits = TranscriptRetrievalService(store).search(db_factory, [1.0, 0.0], meeting_id=first_meeting.id)

    assert [hit.vector_id for hit in hits] == [first_chunk.id]
    assert store.allowed_ids == {first_chunk.id}


def test_answer_uses_retrieved_context_and_returns_real_citation(db_factory: Session):
    meeting, chunk = add_chunk(db_factory, "Launch planning", "Sam", "I will send the guide.", "00:00:10")
    llm = FakeLLM("Sam will send the guide [S1].")
    service = ConversationalRAGService(
        FakeEmbedder(),
        TranscriptRetrievalService(FakeVectorStore([VectorHit(chunk.id, 0.91)])),
        client=llm,
    )

    response = run_immediate(service.answer(db_factory, ChatRequest(question="Who will send the guide?")))

    assert "Sam will send the guide" in response.answer
    assert response.citations[0].meeting_title == meeting.title
    assert response.citations[0].speaker == "Sam"
    assert response.citations[0].timestamp == "00:00:10"
    assert response.citations[0].excerpt == "I will send the guide."
    assert f"[{response.citations[0].source_id}]" in llm.messages[0]["content"]


def test_chat_api_returns_answer_citations_and_conversation_id(client: ApiClient, db_factory: Session):
    meeting, chunk = add_chunk(db_factory, "Launch planning", "Sam", "I will send the guide.", "00:00:10")
    service = ConversationalRAGService(
        FakeEmbedder(),
        TranscriptRetrievalService(FakeVectorStore([VectorHit(chunk.id, 0.91)])),
        client=FakeLLM("Sam will send it [S1]."),
    )
    app.dependency_overrides[get_chat_service] = lambda: service

    response = client.post("/api/v1/chat", json={"question": "Who will send the guide?", "meeting_id": meeting.id, "conversation_id": "conversation-1"})

    assert response.status_code == 200
    assert response.json()["conversation_id"] == "conversation-1"
    assert response.json()["citations"][0]["meeting_title"] == meeting.title
    assert response.json()["citations"][0]["speaker"] == "Sam"


def test_no_relevant_context_returns_explicit_empty_answer(db_factory: Session):
    _, chunk = add_chunk(db_factory, "Launch planning", "Sam", "I will send the guide.", "00:00:10")
    llm = FakeLLM()
    service = ConversationalRAGService(
        FakeEmbedder(),
        TranscriptRetrievalService(FakeVectorStore([VectorHit(chunk.id, 0.05)])),
        client=llm,
    )

    response = run_immediate(service.answer(db_factory, ChatRequest(question="What was the weather?")))

    assert "couldn't find relevant information" in response.answer
    assert response.citations == []
    assert llm.messages is None


def test_answer_adds_citations_when_model_omits_source_marker(db_factory: Session):
    _, chunk = add_chunk(db_factory, "Launch planning", "Sam", "I will send the guide.", "00:00:10")
    service = ConversationalRAGService(
        FakeEmbedder(),
        TranscriptRetrievalService(FakeVectorStore([VectorHit(chunk.id, 0.91)])),
        client=FakeLLM("Sam offered to send the guide."),
    )

    response = run_immediate(service.answer(db_factory, ChatRequest(question="What did Sam offer?")))

    assert "Sources: [S1]" in response.answer


def test_chat_api_rejects_invalid_request(client: ApiClient):
    response = client.post("/api/v1/chat", json={"question": "", "meeting_id": 0})
    assert response.status_code == 422


def test_chat_api_maps_provider_errors_to_502(client: ApiClient, db_factory: Session):
    _, chunk = add_chunk(db_factory, "Launch planning", "Sam", "I will send the guide.", "00:00:10")
    service = ConversationalRAGService(
        FakeEmbedder(),
        TranscriptRetrievalService(FakeVectorStore([VectorHit(chunk.id, 0.91)])),
        client=FakeLLM(error=RuntimeError("provider detail")),
    )
    app.dependency_overrides[get_chat_service] = lambda: service

    response = client.post("/api/v1/chat", json={"question": "Who will send the guide?"})

    assert response.status_code == 502
    assert response.json()["detail"] == "Could not answer the question. Please try again."


def test_upload_to_index_to_analysis_to_cited_chat_e2e(client: ApiClient, tmp_path):
    transcript = (
        "[00:00:05] Alex: We approved the launch checklist.\n"
        "[00:00:12] Sam: I will send the final checklist on 2026-12-14."
    )
    vector_store = FaissVectorStore(tmp_path / "e2e.faiss", dimension=2)
    ingestion = TranscriptIngestionService(FakeEmbedder(), vector_store)
    intelligence = MeetingIntelligenceService(client=FakeLLM(
        '{"summary":"The checklist was approved.","discussion_topics":["Launch checklist"],'
        '"key_decisions":[{"decision":"Approve the launch checklist","source_timestamp":"00:00:05"}],'
        '"action_items":[{"description":"Send the final checklist","assigned_to":"Sam",'
        '"due_date":"2026-12-14","source_timestamp":"00:00:12"}]}'
    ))
    chat_service = ConversationalRAGService(
        FakeEmbedder(),
        TranscriptRetrievalService(vector_store),
        client=FakeLLM("Sam will send the final checklist [S2]."),
    )
    app.dependency_overrides[get_ingestion_service] = lambda: ingestion
    app.dependency_overrides[get_intelligence_service] = lambda: intelligence
    app.dependency_overrides[get_chat_service] = lambda: chat_service

    upload = client.post("/api/v1/meetings/upload", files={"file": ("launch.txt", transcript.encode(), "text/plain")})

    assert upload.status_code == 201
    meeting_id = upload.json()["id"]
    assert upload.json()["analysis_status"] == "completed"
    assert vector_store.vector_ids()
    saved_transcript = client.get(f"/api/v1/meetings/{meeting_id}/transcript").json()
    assert saved_transcript["source_text"] == transcript
    assert [segment["timestamp"] for segment in saved_transcript["segments"]] == ["00:00:05", "00:00:12"]
    intelligence_response = client.get(f"/api/v1/meetings/{meeting_id}/intelligence").json()
    assert intelligence_response["summary"] == "The checklist was approved."
    assert intelligence_response["action_items"][0]["assigned_to"] == "Sam"

    answer = client.post("/api/v1/chat", json={"question": "Who will send the final checklist?", "meeting_id": meeting_id})

    assert answer.status_code == 200
    cited_source_id = answer.json()["answer"].split("[")[-1].split("]")[0]
    citation = next(item for item in answer.json()["citations"] if item["source_id"] == cited_source_id)
    assert citation["meeting_id"] == meeting_id
    assert citation["speaker"] == "Sam"
    assert citation["timestamp"] == "00:00:12"
    assert citation["excerpt"] == "I will send the final checklist on 2026-12-14."
    assert citation["timestamp"] in [segment["timestamp"] for segment in saved_transcript["segments"]]
