from app.services.chunker import chunk_segments
from app.services.parser import ExtractedSegment, extract_segments


def test_extract_txt_and_markdown():
    txt_segments = extract_segments(b"Hello world.\nLine two.", "txt")
    assert len(txt_segments) == 1
    assert "Hello world." in txt_segments[0].text
    assert txt_segments[0].page_number is None

    md_segments = extract_segments(b"# Title\n\nSome markdown content.", "md")
    assert len(md_segments) == 1
    assert "# Title" in md_segments[0].text


def test_chunk_segments_preserves_pages_and_overlaps():
    long_text = " ".join(f"word{i}" for i in range(250))
    segments = [
        ExtractedSegment(text=long_text, page_number=1),
        ExtractedSegment(text="Second page short text.", page_number=2),
    ]
    chunks = chunk_segments(segments, chunk_size=200, chunk_overlap=40)
    assert len(chunks) >= 3
    assert chunks[0].page_number == 1
    assert chunks[-1].page_number == 2
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
