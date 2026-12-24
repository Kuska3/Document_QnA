from fastapi import Header, HTTPException, status
from chromadb.api.models.Collection import Collection

from app.core.chroma import get_chunks_collection
from app.services.llm import GeminiLLMService, LLMClient


def get_session_id(x_session_id: str | None = Header(default=None, alias="X-Session-Id")) -> str:
    """Require an anonymous X-Session-Id header to isolate visitor workspaces."""
    if not x_session_id or not x_session_id.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing X-Session-Id header.",
        )
    cleaned = x_session_id.strip()
    if len(cleaned) > 64:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Session-Id must be 64 characters or fewer.",
        )
    return cleaned


def get_collection() -> Collection:
    return get_chunks_collection()


def get_llm_service() -> LLMClient:
    return GeminiLLMService()
