from chromadb.api.models.Collection import Collection
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_collection, get_llm_service, get_session_id
from app.core.database import get_db
from app.models.chat import ChatMessage
from app.schemas.chat import AskRequest, AskResponse, ChatHistoryResponse, ChatMessageResponse
from app.services.llm import LLMClient
from app.services.rag import answer_question, clear_session_data

router = APIRouter(tags=["chat"])


@router.post("/chat/ask", response_model=AskResponse)
async def ask_question(
    payload: AskRequest,
    session_id: str = Depends(get_session_id),
    db: AsyncSession = Depends(get_db),
    collection: Collection = Depends(get_collection),
    llm: LLMClient = Depends(get_llm_service),
) -> AskResponse:
    """Ask a question against the current session's uploaded documents."""
    try:
        return await answer_question(
            db=db,
            collection=collection,
            llm=llm,
            session_id=session_id,
            question=payload.question.strip(),
            document_ids=payload.document_ids,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.get("/chat/history", response_model=ChatHistoryResponse)
async def get_chat_history(
    session_id: str = Depends(get_session_id),
    db: AsyncSession = Depends(get_db),
) -> ChatHistoryResponse:
    """Fetch chat messages for the current anonymous session."""
    rows = (
        await db.execute(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.asc())
        )
    ).scalars().all()
    return ChatHistoryResponse(messages=[ChatMessageResponse.model_validate(m) for m in rows])


@router.delete("/session", status_code=status.HTTP_204_NO_CONTENT)
async def clear_session(
    session_id: str = Depends(get_session_id),
    db: AsyncSession = Depends(get_db),
    collection: Collection = Depends(get_collection),
) -> None:
    """Wipe all documents, vectors, and chat messages for the current session."""
    await clear_session_data(db=db, collection=collection, session_id=session_id)
