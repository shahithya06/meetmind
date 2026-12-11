from app.services.transcript_parser import parse_transcript, timestamp_to_seconds


def test_parse_speaker_timestamps_and_malformed_lines() -> None:
    parsed = parse_transcript("""bad preamble
[00:00:05] John: Welcome everyone.
unlabelled continuation
[00:00:12] Sarah: Discuss the launch.
[not-a-time] Unknown: ignored""")

    assert [(segment.timestamp, segment.speaker, segment.content) for segment in parsed.segments] == [
        ("00:00:05", "John", "Welcome everyone.\nunlabelled continuation"),
        ("00:00:12", "Sarah", "Discuss the launch."),
    ]
    assert [segment.segment_index for segment in parsed.segments] == [0, 1]
    assert len(parsed.warnings) == 3


def test_parse_blank_input_returns_no_segments() -> None:
    parsed = parse_transcript("\n  \n")
    assert parsed.segments == []
    assert parsed.warnings == []


def test_timestamp_conversion() -> None:
    assert timestamp_to_seconds("01:02:03") == 3723


def test_invalid_minute_and_second_ranges_are_skipped() -> None:
    parsed = parse_transcript("[00:60:00] Ari: bad minute\n[00:00:60] Ari: bad second\n[00:00:03] Ari: valid")
    assert len(parsed.segments) == 1
    assert parsed.segments[0].timestamp == "00:00:03"
    assert len(parsed.warnings) == 2
