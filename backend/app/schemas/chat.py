from datetime import datetime

from pydantic import BaseModel, Field


class Citation(BaseModel):
    document_id: str
    filename: str
    page_number: int | None = None
    snippet: str
    score: float


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    document_ids: list[str] | None = None


class ChatMessageResponse(BaseModel):
    id: str
    session_id: str
    role: str
    content: str
    citations: list[Citation] | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    message_id: str


class ChatHistoryResponse(BaseModel):
    messages: list[ChatMessageResponse]
