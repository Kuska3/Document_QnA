from pathlib import Path

from chromadb.api.models.Collection import Collection
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_collection, get_llm_service, get_session_id
from app.core.config import get_settings
from app.core.database import get_db
from app.models.document import Document
from app.schemas.document import DocumentListResponse, DocumentResponse
from app.services.llm import LLMClient
from app.services.parser import SUPPORTED_EXTENSIONS
from app.services.rag import delete_document_data, ingest_document

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    session_id: str = Depends(get_session_id),
    db: AsyncSession = Depends(get_db),
    collection: Collection = Depends(get_collection),
    llm: LLMClient = Depends(get_llm_service),
) -> DocumentResponse:
    """Upload a PDF, DOCX, TXT, or Markdown file and index it in ChromaDB."""
    settings = get_settings()
    filename = Path(file.filename or "untitled").name
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '.{ext}'. Allowed: {', '.join(sorted(SUPPORTED_EXTENSIONS))}.",
        )

    file_bytes = await file.read()
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(file_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {settings.MAX_FILE_SIZE_MB} MB limit.",
        )

    try:
        doc = await ingest_document(
            db=db,
            collection=collection,
            llm=llm,
            session_id=session_id,
            filename=filename,
            file_type=ext,
            file_bytes=file_bytes,
            settings=settings,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return DocumentResponse.model_validate(doc)


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    session_id: str = Depends(get_session_id),
    db: AsyncSession = Depends(get_db),
) -> DocumentListResponse:
    """List all documents uploaded in the current anonymous session."""
    rows = (
        await db.execute(
            select(Document)
            .where(Document.session_id == session_id)
            .order_by(Document.created_at.desc())
        )
    ).scalars().all()
    return DocumentListResponse(documents=[DocumentResponse.model_validate(d) for d in rows])


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: str,
    session_id: str = Depends(get_session_id),
    db: AsyncSession = Depends(get_db),
    collection: Collection = Depends(get_collection),
) -> None:
    """Delete a document and its vectors from the current session."""
    deleted = await delete_document_data(
        db=db,
        collection=collection,
        session_id=session_id,
        document_id=document_id,
    )
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
