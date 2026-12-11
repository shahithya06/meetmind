from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class TranscriptSegmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    speaker: str
    timestamp: str
    content: str
    segment_index: int


class MeetingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    original_filename: str
    meeting_date: date
    duration: int | None
    participants: list[str]
    status: str
    analysis_status: str
    created_at: datetime


class MeetingUploadRead(MeetingRead):
    segments_created: int
    chunks_created: int
    warnings: list[str] = Field(default_factory=list)


class TranscriptRead(BaseModel):
    meeting_id: int
    original_filename: str
    source_text: str
    segments: list[TranscriptSegmentRead]


class ProcessingStatusRead(BaseModel):
    meeting_id: int
    status: str
    processing_error: str | None


class DecisionRead(BaseModel):
    decision: str
    source_timestamp: str | None = None


class IntelligenceActionItemRead(BaseModel):
    id: int
    description: str
    assigned_to: str | None
    due_date: date | None
    status: str
    source_timestamp: str | None

    model_config = ConfigDict(from_attributes=True)


class MeetingIntelligenceRead(BaseModel):
    meeting_id: int
    analysis_status: str
    analysis_error: str | None
    summary: str | None
    discussion_topics: list[str]
    key_decisions: list[DecisionRead]
    action_items: list[IntelligenceActionItemRead]
