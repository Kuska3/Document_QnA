import chromadb
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.deps import get_collection, get_llm_service
from app.core.database import Base, get_db
from app.main import create_app


class FakeLLMService:
    """Deterministic offline LLM stub for testing RAG end-to-end."""

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[float((len(t) % 10) + 1), 0.5, 0.25, 0.1] for t in texts]

    def embed_query(self, query: str) -> list[float]:
        return [float((len(query) % 10) + 1), 0.5, 0.25, 0.1]

    def generate_answer(
        self,
        question: str,
        context_chunks: list[dict],
        history: list[dict] | None = None,
    ) -> str:
        first = context_chunks[0]
        return f"Based on {first['filename']} [1]: {first['content'][:80]}"


@pytest_asyncio.fixture
async def client():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    chroma_client = chromadb.EphemeralClient()
    collection = chroma_client.get_or_create_collection(
        name="test_document_chunks",
        metadata={"hnsw:space": "cosine"},
    )

    app = create_app()

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_collection] = lambda: collection
    app.dependency_overrides[get_llm_service] = lambda: FakeLLMService()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    await engine.dispose()


@pytest.mark.asyncio
async def test_upload_ask_delete_and_clear_session(client: AsyncClient):
    headers_a = {"X-Session-Id": "session-alpha"}
    headers_b = {"X-Session-Id": "session-beta"}

    # Missing session header is rejected
    bad_resp = await client.get("/api/v1/documents")
    assert bad_resp.status_code == 400

    # Upload document in session A
    upload_resp = await client.post(
        "/api/v1/documents/upload",
        headers=headers_a,
        files={"file": ("notes.txt", b"FastAPI is used for the backend API and ChromaDB stores vectors.", "text/plain")},
    )
    assert upload_resp.status_code == 201
    doc_data = upload_resp.json()
    assert doc_data["filename"] == "notes.txt"
    assert doc_data["status"] == "ready"
    assert doc_data["chunk_count"] >= 1
    doc_id = doc_data["id"]

    # Session B should not see Session A's documents
    list_b = await client.get("/api/v1/documents", headers=headers_b)
    assert list_b.status_code == 200
    assert list_b.json()["documents"] == []

    # Ask question in Session A
    ask_resp = await client.post(
        "/api/v1/chat/ask",
        headers=headers_a,
        json={"question": "What stores vectors?"},
    )
    assert ask_resp.status_code == 200
    ask_data = ask_resp.json()
    assert "notes.txt" in ask_data["answer"]
    assert len(ask_data["citations"]) >= 1
    assert ask_data["citations"][0]["document_id"] == doc_id

    # History has 2 messages (user + assistant)
    hist_resp = await client.get("/api/v1/chat/history", headers=headers_a)
    assert hist_resp.status_code == 200
    assert len(hist_resp.json()["messages"]) == 2

    # Clear session wipes docs & messages
    clear_resp = await client.delete("/api/v1/session", headers=headers_a)
    assert clear_resp.status_code == 204

    list_a_after = await client.get("/api/v1/documents", headers=headers_a)
    assert list_a_after.json()["documents"] == []
    hist_after = await client.get("/api/v1/chat/history", headers=headers_a)
    assert hist_after.json()["messages"] == []
