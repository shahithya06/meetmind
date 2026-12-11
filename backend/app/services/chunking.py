from dataclasses import dataclass

from app.services.transcript_parser import ParsedSegment

MAX_EMBEDDING_CHUNK_CHARACTERS = 3000


@dataclass(frozen=True)
class TranscriptChunkData:
    chunk_index: int
    content: str
    start_timestamp: str
    end_timestamp: str
    speaker_metadata: list[str]
    source_segment_indices: list[int]


def chunk_segments(segments: list[ParsedSegment], max_characters: int, overlap_characters: int) -> list[TranscriptChunkData]:
    """Group transcript segments into traceable, overlapping embedding chunks.

    Complete segments stay intact when they fit. Only a segment larger than the
    chunk budget is split at word boundaries; every fragment retains its source
    segment index, speaker, and timestamp. Overlap is measured in whole pieces.
    """
    if max_characters < 1:
        raise ValueError("max_characters must be at least 1")
    if overlap_characters < 0:
        raise ValueError("overlap_characters cannot be negative")
    if not segments:
        return []

    budget = min(max_characters, MAX_EMBEDDING_CHUNK_CHARACTERS)
    expanded: list[ParsedSegment] = []
    for segment in segments:
        prefix = f"[{segment.timestamp}] {segment.speaker}: "
        text_budget = max(1, budget - len(prefix))
        if len(prefix) + len(segment.content) <= budget:
            expanded.append(segment)
            continue
        expanded.extend(_split_segment(segment, text_budget))

    segments = expanded
    rendered = [f"[{segment.timestamp}] {segment.speaker}: {segment.content}" for segment in segments]
    lengths = [len(text) + 1 for text in rendered]
    chunks: list[TranscriptChunkData] = []
    start = 0
    while start < len(segments):
        end = start
        used = 0
        while end < len(segments):
            if end > start and used + lengths[end] > max_characters:
                break
            used += lengths[end]
            end += 1

        selected = segments[start:end]
        speakers = list(dict.fromkeys(segment.speaker for segment in selected))
        chunks.append(TranscriptChunkData(
            chunk_index=len(chunks),
            content="\n".join(rendered[start:end]),
            start_timestamp=selected[0].timestamp,
            end_timestamp=selected[-1].timestamp,
            speaker_metadata=speakers,
            source_segment_indices=list(dict.fromkeys(segment.segment_index for segment in selected)),
        ))
        if end >= len(segments):
            break

        next_start = end
        overlap_size = 0
        while next_start > start and overlap_size < overlap_characters:
            next_start -= 1
            overlap_size += lengths[next_start]
        start = next_start if next_start > start else end
    return chunks


def _split_segment(segment: ParsedSegment, text_budget: int) -> list[ParsedSegment]:
    words = segment.content.split()
    pieces: list[str] = []
    current = ""
    for word in words:
        if len(word) > text_budget:
            if current:
                pieces.append(current)
                current = ""
            pieces.extend(word[offset : offset + text_budget] for offset in range(0, len(word), text_budget))
            continue
        candidate = f"{current} {word}" if current else word
        if len(candidate) > text_budget:
            pieces.append(current)
            current = word
        else:
            current = candidate
    if current:
        pieces.append(current)
    return [ParsedSegment(segment.speaker, segment.timestamp, piece, segment.segment_index) for piece in pieces]
