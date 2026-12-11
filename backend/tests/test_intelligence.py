import hashlib
from datetime import date
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.api.meetings import analyse_meeting, get_meeting_intelligence
from app.models import Meeting, TranscriptSegment
from app.services.intelligence import IntelligenceAnalysisError, MeetingIntelligenceService
from conftest import ApiClient


def run_immediate(coroutine):
    """Run a test coroutine whose mocked async dependencies complete immediately."""
    try:
        coroutine.send(None)
    except StopIteration as result:
        return result.value
    raise AssertionError("Mocked operation unexpectedly yielded to an event loop")


def make_meeting(db: Session) -> Meeting:
    source = "[00:00:01] Alex: We agreed to publish the guide.\n[00:00:10] Sam: I can send it Friday."
    meeting = Meeting(
        title="Planning", original_filename="planning.txt", meeting_date=date(2026, 12, 10),
        participants=["Alex", "Sam"], status="processed", source_sha256=hashlib.sha256(source.encode()).hexdigest(), source_text=source,
    )
    db.add(meeting)
    db.commit()
    db.add_all([
        TranscriptSegment(meeting_id=meeting.id, speaker="Alex", timestamp="00:00:01", content="We agreed to publish the guide.", segment_index=0),
        TranscriptSegment(meeting_id=meeting.id, speaker="Sam", timestamp="00:00:10", content="I can send it Friday.", segment_index=1),
    ])
    db.commit()
    return meeting


def fake_openai(content: str):
    async def create(**_kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


def test_structured_analysis_saves_decision_task_and_explicit_owner(db_factory: Session):
    meeting = make_meeting(db_factory)
    fake = fake_openai('{"summary":"The team agreed to publish a guide.","discussion_topics":["Guide publication"],"key_decisions":[{"decision":"Publish the guide","source_timestamp":"00:00:01"}],"action_items":[{"description":"Send the guide","assigned_to":"Sam","due_date":"2026-12-11","source_timestamp":"00:00:10"}]}')

    result = run_immediate(MeetingIntelligenceService(client=fake).analyse(db_factory, meeting.id))

    assert result.analysis_status == "completed"
    assert result.summary == "The team agreed to publish a guide."
    assert result.key_decisions[0]["decision"] == "Publish the guide"
    assert result.key_decisions[0]["source_timestamp"] == "00:00:01"
    assert result.action_items[0].assigned_to == "Sam"
    assert result.action_items[0].due_date == date(2026, 12, 11)


def test_absent_owner_and_deadline_stay_null(db_factory: Session):
    meeting = make_meeting(db_factory)
    fake = fake_openai('{"summary":"A guide was discussed.","discussion_topics":[],"key_decisions":[],"action_items":[{"description":"Prepare the guide","assigned_to":null,"due_date":null,"source_timestamp":null}]}')

    result = run_immediate(MeetingIntelligenceService(client=fake).analyse(db_factory, meeting.id))

    assert result.action_items[0].assigned_to is None
    assert result.action_items[0].due_date is None


def test_invalid_ai_response_marks_failed_and_retry_succeeds(db_factory: Session):
    meeting = make_meeting(db_factory)
    source_text = meeting.source_text
    with pytest.raises(IntelligenceAnalysisError, match="validated"):
        run_immediate(MeetingIntelligenceService(client=fake_openai('{"summary":42}')).analyse(db_factory, meeting.id))
    failed = db_factory.get(Meeting, meeting.id)
    assert failed.analysis_status == "failed"
    assert failed.source_text == source_text

    retry = run_immediate(MeetingIntelligenceService(client=fake_openai('{"summary":"Ready.","discussion_topics":[],"key_decisions":[],"action_items":[]}')).analyse(db_factory, meeting.id))
    assert retry.analysis_status == "completed"


def test_intelligence_api_returns_saved_analysis(client: ApiClient, db_factory: Session):
    meeting = make_meeting(db_factory)
    meeting.summary = "A saved summary."
    meeting.analysis_status = "completed"
    meeting.key_decisions = [{"decision": "Ship the guide", "source_timestamp": "00:00:01"}]
    db_factory.commit()

    response = client.get(f"/api/v1/meetings/{meeting.id}/intelligence")

    assert response.status_code == 200
    assert response.json()["summary"] == "A saved summary."
    assert response.json()["key_decisions"][0]["decision"] == "Ship the guide"


def test_analysis_api_failure_keeps_data_and_retry_is_available(db_factory: Session):
    meeting = make_meeting(db_factory)
    bad = MeetingIntelligenceService(client=fake_openai("not json"))
    with pytest.raises(HTTPException) as failed:
        run_immediate(analyse_meeting(meeting.id, db_factory, bad))
    saved = get_meeting_intelligence(meeting.id, db_factory)

    assert failed.value.status_code == 503
    assert saved.analysis_status == "failed"
    assert db_factory.get(Meeting, meeting.id).source_text == meeting.source_text

    retry_service = MeetingIntelligenceService(client=fake_openai('{"summary":"Retry succeeded.","discussion_topics":[],"key_decisions":[],"action_items":[]}'))
    retried = run_immediate(analyse_meeting(meeting.id, db_factory, retry_service))
    assert retried.analysis_status == "completed"
