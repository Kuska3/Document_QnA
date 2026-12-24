import io
from dataclasses import dataclass

from docx import Document as DocxDocument
from pypdf import PdfReader

SUPPORTED_EXTENSIONS = {"pdf", "docx", "txt", "md"}


@dataclass(frozen=True)
class ExtractedSegment:
    """A piece of extracted text with optional 1-based page number."""

    text: str
    page_number: int | None = None


def extract_segments(file_bytes: bytes, file_type: str) -> list[ExtractedSegment]:
    """Extract text segments from PDF, DOCX, TXT, or Markdown bytes."""
    ext = file_type.lower().lstrip(".")
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {file_type}")

    if ext == "pdf":
        reader = PdfReader(io.BytesIO(file_bytes))
        segments: list[ExtractedSegment] = []
        for idx, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                segments.append(ExtractedSegment(text=text, page_number=idx))
        return segments

    if ext == "docx":
        doc = DocxDocument(io.BytesIO(file_bytes))
        parts: list[str] = []
        for para in doc.paragraphs:
            if para.text.strip():
                parts.append(para.text.strip())
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        joined = "\n\n".join(parts).strip()
        return [ExtractedSegment(text=joined)] if joined else []

    # txt or md
    text = file_bytes.decode("utf-8", errors="replace").strip()
    return [ExtractedSegment(text=text)] if text else []
