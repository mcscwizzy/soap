from modules.srt import (
    convert_timestamp_to_seconds,
    find_profanity_timestamps,
    load_srt,
    map_srt_file,
    write_srt_to_file,
)

SAMPLE_LINES = [
    "1",
    "00:00:01,000 --> 00:00:02,500",
    "Hello there",
    "",
    "2",
    "00:01:00,000 --> 00:01:01,000",
    "What the ********",
    "second line",
    "",
]


def test_convert_timestamp_to_seconds():
    assert convert_timestamp_to_seconds("00:00:01,500") == 1.5
    assert convert_timestamp_to_seconds("01:02:03,250") == 3723.25
    assert convert_timestamp_to_seconds(" 00:00:00,000 ") == 0.0


def test_map_srt_file_builds_entries():
    srt_map = map_srt_file(SAMPLE_LINES)
    assert srt_map == [
        {
            "caption_index": "1",
            "timestamp": "00:00:01,000 --> 00:00:02,500",
            "captions": ["Hello there"],
        },
        {
            "caption_index": "2",
            "timestamp": "00:01:00,000 --> 00:01:01,000",
            "captions": ["What the ********", "second line"],
        },
    ]


def test_map_srt_file_keeps_last_entry_without_blank_line():
    srt_map = map_srt_file(SAMPLE_LINES[:-1])
    assert len(srt_map) == 2


def test_map_srt_file_ignores_extra_blank_lines():
    srt_map = map_srt_file(["", *SAMPLE_LINES])
    assert len(srt_map) == 2


def test_find_profanity_timestamps_returns_masked_entries():
    srt_map = map_srt_file(SAMPLE_LINES)
    assert find_profanity_timestamps(srt_map) == [(60.0, 61.0)]


def test_find_profanity_timestamps_skips_clean_entries():
    srt_map = map_srt_file(SAMPLE_LINES[:4])
    assert find_profanity_timestamps(srt_map) == []


def test_load_srt_handles_bom(tmp_path):
    path = tmp_path / "movie.srt"
    path.write_text("\ufeff" + "\n".join(SAMPLE_LINES), encoding="utf-8")
    lines = load_srt(str(path))
    assert lines[0] == "1"


def test_write_srt_to_file_overwrites_clean_file(tmp_path):
    srt_path = tmp_path / "movie.srt"
    srt_map = map_srt_file(SAMPLE_LINES)

    write_srt_to_file(srt_map, str(srt_path))
    write_srt_to_file(srt_map[:1], str(srt_path))

    clean_path = tmp_path / "movie-clean.srt"
    assert clean_path.is_file()
    content = clean_path.read_text(encoding="utf-8-sig")
    assert content.count("Hello there") == 1
    assert "What the" not in content
