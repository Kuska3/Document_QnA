from typing import Protocol

from google import genai
from google.genai import types

from app.core.config import Settings, get_settings


class LLMClient(Protocol):
    """Interface for embedding and chat generation providers."""

    def embed_texts(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, query: str) -> list[float]: ...

    def generate_answer(
        self,
        question: str,
        context_chunks: list[dict],
        history: list[dict] | None = None,
    ) -> str: ...


class GeminiLLMService:
    """Google Gemini implementation of embedding and grounded Q&A generation."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._client: genai.Client | None = None

    def _get_client(self) -> genai.Client:
        if not self.settings.GEMINI_API_KEY:
            raise RuntimeError(
                "GEMINI_API_KEY is not configured. Set it in your .env file to enable embeddings and Q&A."
            )
        if self._client is None:
            self._client = genai.Client(api_key=self.settings.GEMINI_API_KEY)
        return self._client

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        client = self._get_client()
        embeddings: list[list[float]] = []
        batch_size = 50
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            response = client.models.embed_content(
                model=self.settings.GEMINI_EMBED_MODEL,
                contents=batch,
                config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT"),
            )
            for emb in response.embeddings:
                embeddings.append(list(emb.values))
        return embeddings

    def embed_query(self, query: str) -> list[float]:
        client = self._get_client()
        response = client.models.embed_content(
            model=self.settings.GEMINI_EMBED_MODEL,
            contents=query,
            config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY"),
        )
        return list(response.embeddings[0].values)

    def generate_answer(
        self,
        question: str,
        context_chunks: list[dict],
        history: list[dict] | None = None,
    ) -> str:
        client = self._get_client()

        context_blocks: list[str] = []
        for idx, chunk in enumerate(context_chunks, start=1):
            page_info = f", page {chunk['page_number']}" if chunk.get("page_number") else ""
            context_blocks.append(
                f"[{idx}] ({chunk['filename']}{page_info}):\n{chunk['content']}"
            )
        context_text = "\n\n".join(context_blocks)

        history_text = ""
        if history:
            recent = history[-6:]
            history_lines = [f"{msg['role'].capitalize()}: {msg['content']}" for msg in recent]
            history_text = "Recent conversation:\n" + "\n".join(history_lines) + "\n\n"

        system_instruction = (
            "You are a helpful Document Q&A assistant. Answer the user's question using ONLY the "
            "provided document excerpts. Cite sources inline using [1], [2], etc. matching the "
            "excerpt numbers. If the provided excerpts do not contain enough information to answer "
            "the question, clearly state that the uploaded documents do not contain that information."
        )

        prompt = (
            f"{history_text}"
            f"Document excerpts:\n{context_text}\n\n"
            f"Question: {question}"
        )

        response = client.models.generate_content(
            model=self.settings.GEMINI_CHAT_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.2,
            ),
        )
        return (response.text or "").strip()
