from __future__ import annotations

import logging
import threading
from pathlib import Path

from rich.text import Text
from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import (
    Button,
    DirectoryTree,
    Footer,
    Header,
    Input,
    Label,
    RichLog,
    Static,
)

from modules.soap import start_soap

VIDEO_EXTENSIONS = frozenset(
    {
        ".mp4",
        ".m4v",
        ".mkv",
        ".mov",
        ".avi",
        ".webm",
        ".mpg",
        ".mpeg",
        ".wmv",
        ".flv",
        ".ts",
        ".3gp",
    }
)
SRT_EXTENSIONS = frozenset({".srt"})
SOAP_LOGGER_NAME = "modules.soap"


def expand_path(value: str) -> Path:
    """Expands ~ and returns a Path for a typed path."""
    return Path(value.strip()).expanduser()


def supported_extensions(mode: str) -> frozenset[str]:
    """Returns the allowed file extensions for a browser mode."""
    return VIDEO_EXTENSIONS if mode == "video" else SRT_EXTENSIONS


def matches_mode(path: Path, mode: str) -> bool:
    """Checks that a file extension is allowed for the given mode."""
    return path.suffix.lower() in supported_extensions(mode)


def filter_entries(paths, mode: str):
    """Keeps folders and files that are valid for the browser mode."""
    for path in paths:
        try:
            is_dir = path.is_dir()
        except OSError:
            is_dir = False
        if is_dir or matches_mode(path, mode):
            yield path


def start_directory(current_value: str) -> Path:
    """Picks the folder where the file browser should open."""
    if current_value.strip():
        path = expand_path(current_value)
        if path.is_dir():
            return path
        if path.is_file():
            return path.parent
        for parent in path.parents:
            if parent.is_dir():
                return parent
    return Path.cwd()


def output_paths(video_path: str, srt_path: str) -> tuple[Path, Path]:
    """Returns the clean video and clean SRT paths that Soap will write."""
    video = expand_path(video_path)
    srt = expand_path(srt_path)
    return (
        video.with_name(f"{video.stem}-clean.mp4"),
        srt.with_name(f"{srt.stem}-clean.srt"),
    )


def validate_selection(video_path: str, srt_path: str) -> list[str]:
    """Checks the selected video and SRT paths and returns error messages."""
    errors: list[str] = []

    if not video_path.strip():
        errors.append("Choose a video file.")
    else:
        video = expand_path(video_path)
        if not video.is_file():
            errors.append(f"Video file not found: {video}")
        elif video.suffix.lower() not in VIDEO_EXTENSIONS:
            allowed = ", ".join(sorted(VIDEO_EXTENSIONS))
            errors.append(f"Video must be one of: {allowed}")

    if not srt_path.strip():
        errors.append("Choose an SRT file.")
    else:
        srt = expand_path(srt_path)
        if not srt.is_file():
            errors.append(f"SRT file not found: {srt}")
        elif srt.suffix.lower() not in SRT_EXTENSIONS:
            errors.append("SRT file must end with .srt")

    return errors


class _AppLogHandler(logging.Handler):
    """Sends log messages from the worker thread to the app."""

    def __init__(self, write) -> None:
        super().__init__()
        self._write = write
        self.setFormatter(logging.Formatter("%(message)s"))

    def emit(self, record: logging.LogRecord) -> None:
        self._write(self.format(record))


class FilteredDirectoryTree(DirectoryTree):
    """Directory tree that shows folders and files for one mode only."""

    def __init__(self, path: str | Path, *, mode: str, **kwargs) -> None:
        self.mode = mode
        super().__init__(path, **kwargs)

    def filter_paths(self, paths):
        yield from filter_entries(paths, self.mode)


class FileBrowserScreen(ModalScreen[Path | None]):
    """Modal file browser for picking a video or an SRT file."""

    BINDINGS = [Binding("escape", "cancel", "Cancel")]

    def __init__(self, start_path: Path, mode: str) -> None:
        super().__init__()
        self.start_path = start_path
        self.mode = mode

    @property
    def heading(self) -> str:
        if self.mode == "video":
            return "Choose a video file"
        return "Choose an SRT file"

    def compose(self) -> ComposeResult:
        yield Vertical(
            Label(Text(self.heading, style="bold"), id="browser-title"),
            Label(Text(f"Showing: {self.start_path}"), id="browser-root"),
            Horizontal(
                Input(
                    value=str(self.start_path),
                    placeholder="Folder or file path",
                    id="browser-input",
                ),
                Button("Open", id="browser-open", variant="primary"),
                id="browser-path-row",
            ),
            FilteredDirectoryTree(
                str(self.start_path),
                mode=self.mode,
                id="browser-tree",
            ),
            Label("", id="browser-error"),
            Horizontal(
                Button("Cancel", id="browser-cancel"),
                classes="buttons",
            ),
            id="browser-dialog",
        )

    def on_mount(self) -> None:
        self.query_one("#browser-tree", FilteredDirectoryTree).focus()

    def show_error(self, message: str) -> None:
        self.query_one("#browser-error", Label).update(
            Text(message, style="red")
        )

    def wrong_type_message(self, path: Path) -> str:
        allowed = ", ".join(sorted(supported_extensions(self.mode)))
        return f"{path.name} is not valid here. Choose one of: {allowed}"

    def open_path(self) -> None:
        raw = self.query_one("#browser-input", Input).value
        if not raw.strip():
            self.show_error("Enter a folder or file path.")
            return

        path = expand_path(raw)
        if path.is_dir():
            tree = self.query_one("#browser-tree", FilteredDirectoryTree)
            tree.path = path
            self.query_one("#browser-root", Label).update(
                Text(f"Showing: {path}")
            )
            self.show_error("")
            return

        if path.is_file():
            if matches_mode(path, self.mode):
                self.dismiss(path)
            else:
                self.show_error(self.wrong_type_message(path))
            return

        self.show_error(f"Path not found: {path}")

    @on(Button.Pressed, "#browser-open")
    def handle_open_click(self) -> None:
        self.open_path()

    @on(Input.Submitted, "#browser-input")
    def handle_open_submit(self) -> None:
        self.open_path()

    @on(Button.Pressed, "#browser-cancel")
    def handle_cancel_click(self) -> None:
        self.dismiss(None)

    def action_cancel(self) -> None:
        self.dismiss(None)

    def on_directory_tree_file_selected(
        self, event: DirectoryTree.FileSelected
    ) -> None:
        event.stop()
        if matches_mode(event.path, self.mode):
            self.dismiss(event.path)
        else:
            self.show_error(self.wrong_type_message(event.path))


class SoapApp(App):
    """Interactive interface for choosing files and cleaning a video."""

    TITLE = "SOAP"
    SUB_TITLE = "Clean profanity from videos with an SRT file"

    CSS = """
    #main {
        height: 1fr;
        padding: 1 2;
    }
    .row {
        height: auto;
        margin-bottom: 1;
    }
    .path-input {
        width: 1fr;
    }
    .buttons {
        height: auto;
        margin-top: 1;
    }
    #output-hint {
        height: auto;
        color: $text-muted;
        margin-bottom: 1;
    }
    #status {
        height: auto;
        margin-top: 1;
    }
    #log {
        height: 1fr;
        margin-top: 1;
        border: round $accent;
    }
    #browser-dialog {
        width: 85%;
        height: 85%;
        padding: 1 2;
        border: round $accent;
        background: $surface;
    }
    #browser-path-row {
        height: auto;
    }
    #browser-input {
        width: 1fr;
    }
    #browser-tree {
        height: 1fr;
        margin-top: 1;
    }
    #browser-error {
        height: auto;
        margin-top: 1;
    }
    """

    BINDINGS = [Binding("ctrl+q", "quit", "Quit")]

    def __init__(self) -> None:
        super().__init__()
        self.processing = False
        self.log_messages: list[str] = []
        self._log_handler: _AppLogHandler | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        yield Vertical(
            Label("Video file"),
            Horizontal(
                Input(
                    placeholder="Path to video (.mp4, .mkv, .mov, ...)",
                    id="video-input",
                    classes="path-input",
                ),
                Button("Browse", id="browse-video"),
                classes="row",
            ),
            Label("SRT subtitle file"),
            Horizontal(
                Input(
                    placeholder="Path to subtitle (.srt)",
                    id="srt-input",
                    classes="path-input",
                ),
                Button("Browse", id="browse-srt"),
                classes="row",
            ),
            Static(
                Text(
                    "Clean files are written next to the source files. "
                    "Existing clean files will be overwritten."
                ),
                id="output-hint",
            ),
            Horizontal(
                Button("Process", id="start", variant="primary"),
                Button("Quit", id="quit"),
                classes="buttons",
            ),
            Label("", id="status"),
            RichLog(id="log", wrap=True),
            id="main",
        )
        yield Footer()

    def on_mount(self) -> None:
        self._log_handler = _AppLogHandler(self._write_log)
        logger = logging.getLogger(SOAP_LOGGER_NAME)
        logger.setLevel(logging.INFO)
        logger.addHandler(self._log_handler)
        self.query_one("#video-input", Input).focus()

    def on_unmount(self) -> None:
        if self._log_handler is not None:
            logging.getLogger(SOAP_LOGGER_NAME).removeHandler(
                self._log_handler
            )

    def _write_log(self, message: str) -> None:
        if threading.current_thread() is threading.main_thread():
            self._append_log(message)
        else:
            self.call_from_thread(self._append_log, message)

    def _append_log(self, message: str) -> None:
        if not self.is_mounted:
            return
        self.log_messages.append(message)
        self.query_one("#log", RichLog).write(message)

    def _set_status(self, message: str, style: str = "bold") -> None:
        self.query_one("#status", Label).update(Text(message, style=style))

    def _set_controls_disabled(self, disabled: bool) -> None:
        for selector in (
            "#video-input",
            "#srt-input",
            "#browse-video",
            "#browse-srt",
            "#start",
        ):
            self.query_one(selector).disabled = disabled

    def _update_output_hint(self) -> None:
        video = self.query_one("#video-input", Input).value.strip()
        srt = self.query_one("#srt-input", Input).value.strip()
        hint = self.query_one("#output-hint", Static)
        if video and srt:
            video_out, srt_out = output_paths(video, srt)
            hint.update(
                Text(
                    f"Output: {video_out} | {srt_out} "
                    "(existing clean files will be overwritten)"
                )
            )
        else:
            hint.update(
                Text(
                    "Clean files are written next to the source files. "
                    "Existing clean files will be overwritten."
                )
            )

    @on(Input.Changed)
    def handle_input_changed(self, event: Input.Changed) -> None:
        if event.input.id in ("video-input", "srt-input"):
            self._update_output_hint()

    @on(Button.Pressed, "#quit")
    def handle_quit(self) -> None:
        self.exit()

    @on(Button.Pressed, "#browse-video")
    def browse_video(self) -> None:
        self._open_browser("video", "#video-input")

    @on(Button.Pressed, "#browse-srt")
    def browse_srt(self) -> None:
        self._open_browser("srt", "#srt-input")

    def _open_browser(self, mode: str, input_id: str) -> None:
        if self.processing:
            return
        current = self.query_one(input_id, Input).value
        start = start_directory(current)

        def set_value(path: Path | None) -> None:
            if path is None:
                return
            self.query_one(input_id, Input).value = str(path)
            self._update_output_hint()

        self.push_screen(FileBrowserScreen(start, mode), set_value)

    @on(Button.Pressed, "#start")
    def handle_start(self) -> None:
        if self.processing:
            return

        video_value = self.query_one("#video-input", Input).value
        srt_value = self.query_one("#srt-input", Input).value
        errors = validate_selection(video_value, srt_value)
        if errors:
            self._set_status(" ".join(errors), style="bold red")
            return

        video = str(expand_path(video_value))
        srt = str(expand_path(srt_value))
        self.processing = True
        self._set_controls_disabled(True)
        self.query_one("#log", RichLog).clear()
        self._set_status("Processing...", style="bold yellow")
        self._run_processing(video, srt)

    @work(thread=True, exclusive=True)
    def _run_processing(self, video_path: str, srt_path: str) -> None:
        try:
            start_soap(videofilepath=video_path, srtfilepath=srt_path)
        except Exception as error:
            self.call_from_thread(self._on_processing_failed, str(error))
        else:
            self.call_from_thread(
                self._on_processing_done, video_path, srt_path
            )

    def _on_processing_done(self, video_path: str, srt_path: str) -> None:
        self.processing = False
        self._set_controls_disabled(False)
        video_out, srt_out = output_paths(video_path, srt_path)
        self._set_status(
            f"Done. Clean video: {video_out}. Clean subtitles: {srt_out}.",
            style="bold green",
        )

    def _on_processing_failed(self, message: str) -> None:
        self.processing = False
        self._set_controls_disabled(False)
        self._set_status(f"Processing failed: {message}", style="bold red")


def run() -> None:
    SoapApp().run()


if __name__ == "__main__":
    run()
