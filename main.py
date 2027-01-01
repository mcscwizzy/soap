import argparse
import logging
from pathlib import Path

from modules.soap import start_soap


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Remove profanity from a video using its SRT file."
    )
    parser.add_argument(
        "--pathToVideo",
        type=Path,
        help="Path to video e.g. ~/Documents/Video/Video.mp4",
    )
    parser.add_argument(
        "--pathToSrt",
        type=Path,
        help="Path to SRT e.g. ~/Documents/Video/Video.srt",
    )
    parser.add_argument(
        "--tui",
        action="store_true",
        help="Open the interactive interface",
    )
    args = parser.parse_args()

    if args.tui or (args.pathToVideo is None and args.pathToSrt is None):
        from modules.tui import run as run_tui

        run_tui()
        return

    if args.pathToVideo is None or args.pathToSrt is None:
        parser.error("--pathToVideo and --pathToSrt must be used together")

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    video_path = args.pathToVideo.expanduser()
    srt_path = args.pathToSrt.expanduser()

    for label, path in (("Video", video_path), ("SRT", srt_path)):
        if not path.is_file():
            parser.error(f"{label} file not found: {path}")

    start_soap(videofilepath=str(video_path), srtfilepath=str(srt_path))


if __name__ == "__main__":
    main()
