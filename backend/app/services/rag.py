from chromadb.api.models.Collection import Collection
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.chroma import build_session_filter
from app.core.config import Settings, get_settings
from app.models.chat import ChatMessage
from app.models.document import Document
from app.schemas.chat import AskResponse, Citation
from app.services.chunker import chunk_segments
from app.services.llm import LLMClient
from app.services.parser import extract_segments


async def ingest_document(
    *,
    db: AsyncSession,
    collection: Collection,
    llm: LLMClient,
    session_id: str,
    filename: str,
    file_type: str,
    file_bytes: bytes,
    settings: Settings | None = None,
) -> Document:
    """Parse, chunk, embed, and store a document in ChromaDB + PostgreSQL."""
    cfg = settings or get_settings()
    doc = Document(
        session_id=session_id,
        filename=filename,
        file_type=file_type,
        file_size=len(file_bytes),
        status="processing",
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    try:
        segments = extract_segments(file_bytes, file_type)
        chunks = chunk_segments(
            segments,
            chunk_size=cfg.CHUNK_SIZE,
            chunk_overlap=cfg.CHUNK_OVERLAP,
        )
        if not chunks:
            raise ValueError("No readable text could be extracted from this document.")

        embeddings = llm.embed_texts([c.content for c in chunks])
        ids = [f"{doc.id}_{c.chunk_index}" for c in chunks]
        metadatas = [
            {
                "session_id": session_id,
                "document_id": doc.id,
                "filename": filename,
                "chunk_index": c.chunk_index,
                # Chroma metadata values cannot be None; use 0 when page_number is absent.
                "page_number": c.page_number if c.page_number is not None else 0,
            }
            for c in chunks
        ]

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=[c.content for c in chunks],
            metadatas=metadatas,
        )

        doc.status = "ready"
        doc.chunk_count = len(chunks)
        await db.commit()
        await db.refresh(doc)
        return doc
    except Exception as exc:
        doc.status = "failed"
        doc.error_message = str(exc)
        await db.commit()
        await db.refresh(doc)
        raise


async def answer_question(
    *,
    db: AsyncSession,
    collection: Collection,
    llm: LLMClient,
    session_id: str,
    question: str,
    document_ids: list[str] | None = None,
    settings: Settings | None = None,
) -> AskResponse:
    """Retrieve relevant chunks from ChromaDB and generate a grounded answer."""
    cfg = settings or get_settings()

    user_msg = ChatMessage(
        session_id=session_id,
        role="user",
        content=question,
    )
    db.add(user_msg)
    await db.flush()

    query_embedding = llm.embed_query(question)
    where_filter = build_session_filter(session_id, document_ids)
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=cfg.TOP_K_RESULTS,
        where=where_filter,
        include=["documents", "metadatas", "distances"],
    )

    docs_list = (results.get("documents") or [[]])[0]
    metas_list = (results.get("metadatas") or [[]])[0]
    distances_list = (results.get("distances") or [[]])[0]

    if not docs_list:
        answer_text = (
            "I couldn't find any uploaded document content for this session. "
            "Please upload at least one document first."
        )
        citations: list[Citation] = []
    else:
        context_chunks: list[dict] = []
        citations = []
        for text, meta, distance in zip(docs_list, metas_list, distances_list):
            page_num = meta.get("page_number") or None
            if page_num == 0:
                page_num = None
            score = max(0.0, round(1.0 - float(distance), 4))
            context_chunks.append(
                {
                    "content": text,
                    "filename": meta.get("filename", "unknown"),
                    "page_number": page_num,
                }
            )
            citations.append(
                Citation(
                    document_id=meta.get("document_id", ""),
                    filename=meta.get("filename", "unknown"),
                    page_number=page_num,
                    snippet=text[:280] + ("..." if len(text) > 280 else ""),
                    score=score,
                )
            )

        history_rows = (
            await db.execute(
                select(ChatMessage)
                .where(ChatMessage.session_id == session_id, ChatMessage.id != user_msg.id)
                .order_by(ChatMessage.created_at.asc())
            )
        ).scalars().all()
        history = [{"role": m.role, "content": m.content} for m in history_rows]

        answer_text = llm.generate_answer(
            question=question,
            context_chunks=context_chunks,
            history=history,
        )

    assistant_msg = ChatMessage(
        session_id=session_id,
        role="assistant",
        content=answer_text,
        citations=[c.model_dump() for c in citations],
    )
    db.add(assistant_msg)
    await db.commit()
    await db.refresh(assistant_msg)

    return AskResponse(
        answer=answer_text,
        citations=citations,
        message_id=assistant_msg.id,
    )


async def delete_document_data(
    *,
    db: AsyncSession,
    collection: Collection,
    session_id: str,
    document_id: str,
) -> bool:
    """Delete a single document from PostgreSQL and its vectors from ChromaDB."""
    result = await db.execute(
        select(Document).where(Document.id == document_id, Document.session_id == session_id)
    )
    doc = result.scalar_one_or_none()
    if doc is None:
        return False

    collection.delete(
        where={
            "$and": [
                {"session_id": {"$eq": session_id}},
                {"document_id": {"$eq": document_id}},
            ]
        }
    )
    await db.delete(doc)
    await db.commit()
    return True


async def clear_session_data(
    *,
    db: AsyncSession,
    collection: Collection,
    session_id: str,
) -> None:
    """Delete all documents, chat messages, and ChromaDB vectors for a session."""
    collection.delete(where={"session_id": {"$eq": session_id}})
    await db.execute(delete(Document).where(Document.session_id == session_id))
    await db.execute(delete(ChatMessage).where(ChatMessage.session_id == session_id))
    await db.commit()
