from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ChatHistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    meeting_id: int | None = Field(default=None, gt=0)
    conversation_id: str | None = Field(default=None, min_length=1, max_length=120)
    history: list[ChatHistoryMessage] = Field(default_factory=list, max_length=12)


class ChatCitation(BaseModel):
    source_id: str
    chunk_id: int
    meeting_id: int
    meeting_title: str
    speaker: str
    timestamp: str
    excerpt: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[ChatCitation]
    conversation_id: str

    model_config = ConfigDict(from_attributes=True)
