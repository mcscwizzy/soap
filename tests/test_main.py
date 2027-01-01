import sys

import pytest

import main as main_module
from modules import tui


def test_main_without_args_starts_tui(monkeypatch):
    called = []
    monkeypatch.setattr(tui, "run", lambda: called.append(True))
    monkeypatch.setattr(sys, "argv", ["main.py"])

    main_module.main()

    assert called == [True]


def test_main_tui_flag_starts_tui(monkeypatch):
    called = []
    monkeypatch.setattr(tui, "run", lambda: called.append(True))
    monkeypatch.setattr(sys, "argv", ["main.py", "--tui"])

    main_module.main()

    assert called == [True]


def test_main_requires_both_paths(monkeypatch, tmp_path):
    video = tmp_path / "movie.mp4"
    video.write_text("x")
    monkeypatch.setattr(
        sys, "argv", ["main.py", "--pathToVideo", str(video)]
    )

    with pytest.raises(SystemExit) as exc:
        main_module.main()

    assert exc.value.code == 2


def test_main_rejects_missing_file(monkeypatch, tmp_path):
    srt = tmp_path / "movie.srt"
    srt.write_text("x")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "--pathToVideo",
            str(tmp_path / "missing.mp4"),
            "--pathToSrt",
            str(srt),
        ],
    )

    with pytest.raises(SystemExit) as exc:
        main_module.main()

    assert exc.value.code == 2


def test_main_runs_cli_with_valid_paths(monkeypatch, tmp_path):
    video = tmp_path / "movie.mp4"
    srt = tmp_path / "movie.srt"
    video.write_text("x")
    srt.write_text("x")
    calls = []
    monkeypatch.setattr(
        main_module,
        "start_soap",
        lambda videofilepath, srtfilepath: calls.append(
            (videofilepath, srtfilepath)
        ),
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "--pathToVideo",
            str(video),
            "--pathToSrt",
            str(srt),
        ],
    )

    main_module.main()

    assert calls == [(str(video), str(srt))]
