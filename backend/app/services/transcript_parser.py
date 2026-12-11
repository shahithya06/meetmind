import re
from dataclasses import dataclass


_SEGMENT_LINE = re.compile(r"^\[(?P<timestamp>\d{2}:\d{2}:\d{2})\]\s*(?P<speaker>[^:\r\n]{1,120}):\s*(?P<content>.*\S)\s*$")


@dataclass(frozen=True)
class ParsedSegment:
    speaker: str
    timestamp: str
    content: str
    segment_index: int


@dataclass(frozen=True)
class ParseResult:
    segments: list[ParsedSegment]
    warnings: list[str]


def parse_transcript(text: str) -> ParseResult:
    """Parse timestamped speaker lines while retaining malformed-line warnings.

    Non-empty lines that do not begin a segment are appended to the preceding
    segment as continuation text. Unattached lines are skipped with a warning.
    """
    segments: list[ParsedSegment] = []
    warnings: list[str] = []
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        match = _SEGMENT_LINE.match(line)
        if match:
            if not _valid_timestamp(match.group("timestamp")):
                warnings.append(f"Line {line_number}: invalid timestamp; skipped.")
                continue
            speaker = match.group("speaker").strip()
            content = match.group("content").strip()
            if not speaker or not content:
                warnings.append(f"Line {line_number}: missing speaker or transcript text; skipped.")
                continue
            segments.append(ParsedSegment(speaker, match.group("timestamp"), content, len(segments)))
            continue
        if line.startswith("["):
            warnings.append(f"Line {line_number}: malformed timestamped line; skipped.")
            continue
        if segments:
            previous = segments[-1]
            segments[-1] = ParsedSegment(previous.speaker, previous.timestamp, f"{previous.content}\n{line}", previous.segment_index)
            warnings.append(f"Line {line_number}: treated as continuation text for the previous segment.")
        else:
            warnings.append(f"Line {line_number}: malformed line before the first segment; skipped.")
    return ParseResult(segments=segments, warnings=warnings)


def timestamp_to_seconds(timestamp: str) -> int:
    hours, minutes, seconds = (int(part) for part in timestamp.split(":"))
    if minutes >= 60 or seconds >= 60:
        raise ValueError(f"Invalid transcript timestamp: {timestamp}")
    return hours * 3600 + minutes * 60 + seconds


def _valid_timestamp(timestamp: str) -> bool:
    try:
        timestamp_to_seconds(timestamp)
    except ValueError:
        return False
    return True
