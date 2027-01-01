import subprocess

import pytest

from modules import audio_video
from modules.audio_video import (
    build_mute_filter,
    clean_video,
    merge_timestamps,
    no_ext,
)


def test_no_ext_keeps_dots_in_directories():
    assert no_ext("/home/user.name/video.mp4") == "/home/user.name/video"


def test_no_ext_removes_only_last_extension():
    assert no_ext("clip.tar.gz") == "clip.tar"


def test_merge_timestamps_sorts_and_merges():
    assert merge_timestamps([(5, 6), (1, 2), (1.5, 3), (4, 5)]) == [
        (1, 3),
        (4, 6),
    ]


def test_merge_timestamps_drops_empty_ranges():
    assert merge_timestamps([(2, 2), (3, 1)]) == []


def test_merge_timestamps_empty_list():
    assert merge_timestamps([]) == []


def test_build_mute_filter_formats_ranges():
    result = build_mute_filter([(3, 4), (1, 2)])
    assert result == (
        "volume=0:enable='between(t,1.000,2.000)+between(t,3.000,4.000)'"
    )


def test_build_mute_filter_requires_timestamps():
    with pytest.raises(ValueError):
        build_mute_filter([])


def test_clean_video_runs_single_ffmpeg_pass(monkeypatch, tmp_path):
    video = tmp_path / "my.movie.mp4"
    video.write_bytes(b"fake")
    calls = []

    def fake_run(command, check):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(audio_video.subprocess, "run", fake_run)

    output = clean_video(str(video), [(1, 2)])

    assert output == str(tmp_path / "my.movie-clean.mp4")
    assert len(calls) == 1
    command = calls[0]
    assert command[0] == "ffmpeg"
    assert command[command.index("-c:v") + 1] == "copy"
    assert (
        "[0:a]volume=0:enable='between(t,1.000,2.000)'[a]" in command
    )


def test_clean_video_without_timestamps_copies_streams(monkeypatch, tmp_path):
    video = tmp_path / "video.mp4"
    video.write_bytes(b"fake")
    calls = []

    def fake_run(command, check):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(audio_video.subprocess, "run", fake_run)

    output = clean_video(str(video), [])

    assert output == str(tmp_path / "video-clean.mp4")
    command = calls[0]
    assert command[command.index("-c") + 1] == "copy"


def test_clean_video_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        clean_video(str(tmp_path / "missing.mp4"), [])
