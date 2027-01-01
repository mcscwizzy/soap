import subprocess
from pathlib import Path


def no_ext(filepath: str) -> str:
    """Removes the file extension from a filepath

    Args:
        filepath (str): path to a file

    Returns:
        str: filepath without the extension
    """
    return str(Path(filepath).with_suffix(""))


def merge_timestamps(timestamps: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Sorts timestamp ranges and merges overlaps

    Args:
        timestamps (list): list of (start, end) tuples in seconds

    Returns:
        list: sorted, non-overlapping (start, end) tuples
    """
    ordered = sorted(
        (start, end) for start, end in timestamps if end > start
    )
    if not ordered:
        return []

    merged = [ordered[0]]
    for start, end in ordered[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))
    return merged


def build_mute_filter(timestamps: list[tuple[float, float]]) -> str:
    """Builds an ffmpeg volume filter that mutes the given ranges

    Args:
        timestamps (list): list of (start, end) tuples in seconds

    Returns:
        str: ffmpeg audio filter
    """
    ranges = merge_timestamps(timestamps)
    if not ranges:
        raise ValueError("No timestamps to mute")

    expression = "+".join(
        f"between(t,{start:.3f},{end:.3f})" for start, end in ranges
    )
    return f"volume=0:enable='{expression}'"


def clean_video(videofilepath: str, timestamps: list[tuple[float, float]]) -> str:
    """Mutes profanity ranges in the video audio and writes a clean copy

    The video stream is copied without re-encoding. Only the audio is encoded.

    Args:
        videofilepath (str): path to the source video
        timestamps (list): list of (start, end) tuples in seconds

    Returns:
        str: path to the clean video
    """
    input_path = Path(videofilepath)
    if not input_path.is_file():
        raise FileNotFoundError(f"Video file not found: {videofilepath}")

    output_path = f"{no_ext(videofilepath)}-clean.mp4"
    ranges = merge_timestamps(timestamps)

    if ranges:
        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(input_path),
            "-filter_complex",
            f"[0:a]{build_mute_filter(ranges)}[a]",
            "-map",
            "0:v",
            "-map",
            "[a]",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            output_path,
        ]
    else:
        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(input_path),
            "-map",
            "0:v",
            "-map",
            "0:a?",
            "-c",
            "copy",
            output_path,
        ]

    subprocess.run(command, check=True)
    return output_path
