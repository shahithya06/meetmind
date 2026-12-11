from app.services.chunking import chunk_segments
from app.services.transcript_parser import ParsedSegment


def segments(*contents: str) -> list[ParsedSegment]:
    return [ParsedSegment("Speaker A" if i % 2 == 0 else "Speaker B", f"00:00:{i:02d}", content, i) for i, content in enumerate(contents)]


def test_chunks_keep_segments_traceable_and_preserve_speakers() -> None:
    chunks = chunk_segments(segments("first statement", "second statement", "third statement"), max_characters=80, overlap_characters=0)

    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))
    assert chunks[0].source_segment_indices == [0, 1]
    assert chunks[0].speaker_metadata == ["Speaker A", "Speaker B"]
    assert chunks[0].start_timestamp == "00:00:00"
    assert chunks[0].end_timestamp == "00:00:01"


def test_overlap_reuses_whole_segments_without_splitting() -> None:
    chunks = chunk_segments(segments("alpha beta gamma", "delta epsilon zeta", "eta theta iota"), max_characters=80, overlap_characters=15)
    assert len(chunks) >= 2
    assert set(chunks[0].source_segment_indices) & set(chunks[1].source_segment_indices)
    assert all("Speaker" in chunk.content for chunk in chunks)


def test_only_oversized_segments_are_split_and_remain_traceable() -> None:
    content = "one-long-segment " * 30
    chunks = chunk_segments(segments(content), max_characters=70, overlap_characters=0)
    assert len(chunks) > 1
    assert all(chunk.source_segment_indices == [0] for chunk in chunks)
    assert all(len(chunk.content) <= 70 for chunk in chunks)


def test_short_segment_is_kept_intact() -> None:
    content = "A short sentence stays together."
    chunks = chunk_segments(segments(content), max_characters=120, overlap_characters=0)
    assert len(chunks) == 1
    assert content in chunks[0].content
