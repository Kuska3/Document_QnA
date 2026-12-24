from dataclasses import dataclass

from app.services.parser import ExtractedSegment


@dataclass(frozen=True)
class TextChunk:
    """An indexed chunk of text ready for embedding."""

    content: str
    page_number: int | None
    chunk_index: int


def _split_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Split text into overlapping chunks, preferring paragraph or word boundaries."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    step_back = min(chunk_overlap, max(chunk_size - 1, 0))

    while start < len(cleaned):
        end = min(start + chunk_size, len(cleaned))
        if end < len(cleaned):
            # Try to break at a sentence or word boundary near the end.
            boundary = cleaned.rfind(". ", start + chunk_size // 2, end)
            if boundary != -1:
                end = boundary + 1
            else:
                space_idx = cleaned.rfind(" ", start + chunk_size // 2, end)
                if space_idx != -1:
                    end = space_idx

        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)

        if end >= len(cleaned):
            break
        start = max(end - step_back, start + 1)

    return chunks


def chunk_segments(
    segments: list[ExtractedSegment],
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> list[TextChunk]:
    """Chunk extracted document segments while preserving page numbers."""
    result: list[TextChunk] = []
    chunk_index = 0
    for segment in segments:
        for piece in _split_text(segment.text, chunk_size=chunk_size, chunk_overlap=chunk_overlap):
            result.append(
                TextChunk(
                    content=piece,
                    page_number=segment.page_number,
                    chunk_index=chunk_index,
                )
            )
            chunk_index += 1
    return result
