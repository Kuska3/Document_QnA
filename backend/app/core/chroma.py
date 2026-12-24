from pathlib import Path
from typing import Any

import chromadb
from chromadb.api import ClientAPI
from chromadb.api.models.Collection import Collection

from app.core.config import Settings, get_settings

_client: ClientAPI | None = None


def get_chroma_client(settings: Settings | None = None) -> ClientAPI:
    """Return a singleton ChromaDB client configured for http or persistent mode."""
    global _client
    if _client is not None:
        return _client

    cfg = settings or get_settings()
    if cfg.CHROMA_MODE.lower() == "http":
        _client = chromadb.HttpClient(host=cfg.CHROMA_HOST, port=cfg.CHROMA_PORT)
    else:
        persist_path = Path(cfg.CHROMA_PERSIST_DIR)
        persist_path.mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(path=str(persist_path))
    return _client


def get_chunks_collection(settings: Settings | None = None) -> Collection:
    """Return (and create if needed) the ChromaDB collection for document chunks."""
    cfg = settings or get_settings()
    client = get_chroma_client(cfg)
    return client.get_or_create_collection(
        name=cfg.CHROMA_COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )


def reset_chroma_client() -> None:
    """Reset cached client (useful in tests)."""
    global _client
    _client = None


def build_session_filter(session_id: str, document_ids: list[str] | None = None) -> dict[str, Any]:
    """Build a ChromaDB metadata filter scoped to a session and optional document IDs."""
    if document_ids:
        return {
            "$and": [
                {"session_id": {"$eq": session_id}},
                {"document_id": {"$in": document_ids}},
            ]
        }
    return {"session_id": {"$eq": session_id}}
