import asyncio
import logging
import threading
from pathlib import Path

from rich.text import Text
from textual.widgets import DirectoryTree, Input, Label, Static

from modules import tui
from modules.tui import (
    FileBrowserScreen,
    FilteredDirectoryTree,
    SoapApp,
    filter_entries,
    matches_mode,
    output_paths,
    start_directory,
    validate_selection,
)


def widget_text(widget) -> str:
    content = widget.content
    return content.plain if isinstance(content, Text) else str(content)


def status_text(app: SoapApp) -> str:
    return widget_text(app.query_one("#status", Label))


async def wait_for(pilot, condition, timeout: float = 3.0) -> None:
    attempts = int(timeout / 0.02)
    for _ in range(attempts):
        if condition():
            return
        await pilot.pause(0.02)
    assert condition()


def make_files(tmp_path: Path) -> tuple[Path, Path]:
    video = tmp_path / "movie.mp4"
    srt = tmp_path / "movie.srt"
    video.write_text("video")
    srt.write_text("subtitle")
    return video, srt


# Pure helpers


def test_matches_mode():
    assert matches_mode(Path("movie.MKV"), "video")
    assert not matches_mode(Path("movie.srt"), "video")
    assert matches_mode(Path("movie.srt"), "srt")
    assert not matches_mode(Path("movie.mp4"), "srt")


def test_output_paths_matches_soap_naming():
    video, srt = output_paths(
        "/home/user.name/clip.tar.gz", "/home/user.name/subs.srt"
    )
    assert video == Path("/home/user.name/clip.tar-clean.mp4")
    assert srt == Path("/home/user.name/subs-clean.srt")


def test_start_directory_uses_current_file_parent(tmp_path):
    video, _ = make_files(tmp_path)
    assert start_directory(str(video)) == tmp_path


def test_start_directory_uses_existing_directory(tmp_path):
    assert start_directory(str(tmp_path)) == tmp_path


def test_start_directory_walks_up_missing_path(tmp_path):
    nested = tmp_path / "a" / "b" / "movie.mp4"
    assert start_directory(str(nested)) == tmp_path


def test_start_directory_defaults_to_cwd():
    assert start_directory("   ") == Path.cwd()


def test_validate_selection_empty():
    assert validate_selection("", "") == [
        "Choose a video file.",
        "Choose an SRT file.",
    ]


def test_validate_selection_rejects_missing_files(tmp_path):
    errors = validate_selection(
        str(tmp_path / "a.mp4"), str(tmp_path / "a.srt")
    )
    assert len(errors) == 2
    assert "Video file not found" in errors[0]
    assert "SRT file not found" in errors[1]


def test_validate_selection_rejects_wrong_extensions(tmp_path):
    video = tmp_path / "movie.txt"
    srt = tmp_path / "movie.mp4"
    video.write_text("x")
    srt.write_text("x")

    errors = validate_selection(str(video), str(srt))

    assert errors[0].startswith("Video must be one of:")
    assert errors[1] == "SRT file must end with .srt"


def test_validate_selection_accepts_valid_files(tmp_path):
    video = tmp_path / "Movie.MP4"
    srt = tmp_path / "Movie.SRT"
    video.write_text("x")
    srt.write_text("x")

    assert validate_selection(str(video), str(srt)) == []


def test_log_handler_formats_message():
    messages = []
    handler = tui._AppLogHandler(messages.append)
    logger = logging.getLogger("test_soap_tui_handler")
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)

    try:
        logger.info("step one")
    finally:
        logger.removeHandler(handler)

    assert messages == ["step one"]


def test_filter_entries_filters_by_mode(tmp_path):
    video, srt = make_files(tmp_path)
    note = tmp_path / "notes.txt"
    note.write_text("x")
    folder = tmp_path / "folder"
    folder.mkdir()
    entries = [folder, video, srt, note]

    assert list(filter_entries(entries, "video")) == [folder, video]
    assert list(filter_entries(entries, "srt")) == [folder, srt]


# App UI


def test_app_starts_with_form():
    async def scenario():
        app = SoapApp()
        async with app.run_test() as pilot:
            assert app.query_one("#video-input", Input)
            assert app.query_one("#srt-input", Input)
            assert app.query_one("#browse-video")
            assert app.query_one("#browse-srt")
            assert app.query_one("#start")
            assert app.query_one("#quit")
            assert app.query_one("#log")
            assert "overwritten" in widget_text(
                app.query_one("#output-hint", Static)
            )
            await pilot.pause()

    asyncio.run(scenario())


def test_browse_video_and_srt_updates_inputs_and_hint(tmp_path):
    video, srt = make_files(tmp_path)

    async def scenario():
        app = SoapApp()
        async with app.run_test() as pilot:
            await pilot.click("#browse-video")
            await pilot.pause()
            assert isinstance(app.screen, FileBrowserScreen)
            app.screen.query_one("#browser-input", Input).value = str(video)
            await pilot.click("#browser-open")
            await pilot.pause()
            assert not isinstance(app.screen, FileBrowserScreen)
            assert app.query_one("#video-input", Input).value == str(video)

            await pilot.click("#browse-srt")
            await pilot.pause()
            assert isinstance(app.screen, FileBrowserScreen)
            app.screen.query_one("#browser-input", Input).value = str(srt)
            await pilot.click("#browser-open")
            await pilot.pause()

            assert app.query_one("#srt-input", Input).value == str(srt)
            hint = widget_text(app.query_one("#output-hint", Static))
            assert "movie-clean.mp4" in hint
            assert "movie-clean.srt" in hint

    asyncio.run(scenario())


def test_browser_cancel_keeps_input_empty(tmp_path):
    async def scenario():
        app = SoapApp()
        async with app.run_test() as pilot:
            await pilot.click("#browse-video")
            await pilot.pause()
            assert isinstance(app.screen, FileBrowserScreen)
            await pilot.click("#browser-cancel")
            await pilot.pause()
            assert not isinstance(app.screen, FileBrowserScreen)
            assert app.query_one("#video-input", Input).value == ""

    asyncio.run(scenario())


def test_browser_escape_cancels(tmp_path):
    async def scenario():
        app = SoapApp()
        async with app.run_test() as pilot:
            await pilot.click("#browse-video")
            await pilot.pause()
            assert isinstance(app.screen, FileBrowserScreen)
            await pilot.press("escape")
            await pilot.pause()
            assert not isinstance(app.screen, FileBrowserScreen)

    asyncio.run(scenario())


def test_browser_shows_error_for_wrong_file_type(tmp_path):
    video, _ = make_files(tmp_path)

    async def scenario():
        app = SoapApp()
        async with app.run_test() as pilot:
            await pilot.click("#browse-srt")
            await pilot.pause()
            browser = app.screen
            browser.query_one("#browser-input", Input).value = str(video)
            await pilot.click("#browser-open")
            await pilot.pause()

            assert isinstance(app.screen, FileBrowserScreen)
            error = widget_text(browser.query_one("#browser-error", Label))
            assert "not valid here" in error

    asyncio.run(scenario())


def test_browser_shows_error_for_missing_path(tmp_path):
    async def scenario():
        app = SoapApp()
        async with app.run_test() as pilot:
            await pilot.click("#browse-video")
            await pilot.pause()
            browser = app.screen
            browser.query_one("#browser-input", Input).value = str(
                tmp_path / "missing"
            )
            await pilot.click("#browser-open")
            await pilot.pause()

            assert isinstance(app.screen, FileBrowserScreen)
            error = widget_text(browser.query_one("#browser-error", Label))
            assert "Path not found" in error

    asyncio.run(scenario())


def test_browser_navigates_to_directory(tmp_path):
    sub = tmp_path / "sub"
    sub.mkdir()

    async def scenario():
        app = SoapApp()
        async with app.run_test() as pilot:
            await pilot.click("#browse-video")
            await pilot.pause()
            browser = app.screen
            browser.query_one("#browser-input", Input).value = str(sub)
            await pilot.click("#browser-open")
            await pilot.pause()

            tree = browser.query_one("#browser-tree", FilteredDirectoryTree)
            assert tree.path == sub
            root_label = widget_text(
                browser.query_one("#browser-root", Label)
            )
            assert str(sub) in root_label

    asyncio.run(scenario())


def test_browser_file_selected_message_updates_input(tmp_path):
    video, _ = make_files(tmp_path)

    async def scenario():
        app = SoapApp()
        async with app.run_test() as pilot:
            await pilot.click("#browse-video")
            await pilot.pause()
            browser = app.screen
            browser.post_message(DirectoryTree.FileSelected(None, video))
            await pilot.pause()
            await pilot.pause()

            assert not isinstance(app.screen, FileBrowserScreen)
            assert app.query_one("#video-input", Input).value == str(video)

    asyncio.run(scenario())


def test_start_with_invalid_paths_shows_error(monkeypatch):
    calls = []
    monkeypatch.setattr(
        tui,
        "start_soap",
        lambda videofilepath, srtfilepath: calls.append(
            (videofilepath, srtfilepath)
        ),
    )

    async def scenario():
        app = SoapApp()
        async with app.run_test() as pilot:
            await pilot.click("#start")
            await pilot.pause()
            assert calls == []
            status = status_text(app)
            assert "Choose a video file." in status
            assert "Choose an SRT file." in status

    asyncio.run(scenario())


def test_start_with_valid_files_runs_processing(monkeypatch, tmp_path):
    video, srt = make_files(tmp_path)
    calls = []

    def fake_start_soap(videofilepath, srtfilepath):
        logging.getLogger("modules.soap").info("Cleaning audio")
        calls.append((videofilepath, srtfilepath))

    monkeypatch.setattr(tui, "start_soap", fake_start_soap)

    async def scenario():
        app = SoapApp()
        async with app.run_test() as pilot:
            app.query_one("#video-input", Input).value = str(video)
            app.query_one("#srt-input", Input).value = str(srt)
            await pilot.pause()
            await pilot.click("#start")
            await wait_for(pilot, lambda: "Done." in status_text(app))

            assert calls == [(str(video), str(srt))]
            status = status_text(app)
            assert "movie-clean.mp4" in status
            assert "movie-clean.srt" in status
            assert "Cleaning audio" in app.log_messages
            assert app.query_one("#start").disabled is False

    asyncio.run(scenario())


def test_controls_disabled_while_processing(monkeypatch, tmp_path):
    video, srt = make_files(tmp_path)
    started = threading.Event()
    release = threading.Event()

    def fake_start_soap(videofilepath, srtfilepath):
        started.set()
        release.wait(timeout=5)

    monkeypatch.setattr(tui, "start_soap", fake_start_soap)

    async def scenario():
        app = SoapApp()
        async with app.run_test() as pilot:
            app.query_one("#video-input", Input).value = str(video)
            app.query_one("#srt-input", Input).value = str(srt)
            await pilot.pause()
            try:
                await pilot.click("#start")
                await wait_for(pilot, started.is_set)
                assert app.processing is True
                assert app.query_one("#start").disabled is True
                assert app.query_one("#video-input", Input).disabled is True
                assert app.query_one("#browse-video").disabled is True
            finally:
                release.set()
            await wait_for(pilot, lambda: app.processing is False)
            assert app.query_one("#start").disabled is False

    asyncio.run(scenario())


def test_processing_error_shows_message(monkeypatch, tmp_path):
    video, srt = make_files(tmp_path)

    def fake_start_soap(videofilepath, srtfilepath):
        raise RuntimeError("ffmpeg is not installed")

    monkeypatch.setattr(tui, "start_soap", fake_start_soap)

    async def scenario():
        app = SoapApp()
        async with app.run_test() as pilot:
            app.query_one("#video-input", Input).value = str(video)
            app.query_one("#srt-input", Input).value = str(srt)
            await pilot.pause()
            await pilot.click("#start")
            await wait_for(
                pilot, lambda: "Processing failed" in status_text(app)
            )

            status = status_text(app)
            assert "ffmpeg is not installed" in status
            assert app.processing is False
            assert app.query_one("#start").disabled is False

    asyncio.run(scenario())
