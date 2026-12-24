from datetime import datetime

from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: str
    session_id: str
    filename: str
    file_type: str
    file_size: int
    status: str
    error_message: str | None = None
    chunk_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]
