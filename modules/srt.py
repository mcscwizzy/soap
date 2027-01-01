from modules.audio_video import no_ext


def load_srt(filepath: str) -> list:
    """Loads srt file and splits lines into list

    Args:
        filepath (str): filepath to srt

    Returns:
        list
    """
    with open(filepath, mode="r", encoding="utf-8-sig") as subtitles:
        return subtitles.read().splitlines()


def map_srt_file(srt_file: list) -> list:
    """Maps srt file to a workable list of dictionaries

    Args:
        srt_file (list): srt lines

    Returns:
        list: list of subtitle dictionaries
    """
    srt_map = []
    srt_captions = {}

    for srt in srt_file:
        if srt == "":
            if srt_captions:
                srt_map.append(srt_captions)
                srt_captions = {}
            continue
        if srt.isdigit():
            srt_captions["caption_index"] = srt
            continue
        if "-->" in srt:
            srt_captions["timestamp"] = srt
            continue
        else:
            srt_captions.setdefault("captions", []).append(srt)

    if srt_captions:
        srt_map.append(srt_captions)

    return srt_map


def convert_timestamp_to_seconds(timestamp: str) -> float:
    """Converts timestamp to seconds

    Args:
        timestamp (str): timestamp as HH:MM:SS,mmm

    Returns:
        float: seconds
    """
    hours, minutes, seconds = timestamp.strip().split(":")
    return (
        int(hours) * 3600
        + int(minutes) * 60
        + float(seconds.replace(",", "."))
    )


def find_profanity_timestamps(srt_file: list) -> list:
    """Finds profanity at timestamps and adds to a list for muting

    Args:
        srt_file (list): mapped subtitles

    Returns:
        list: list of (start, end) tuples in seconds
    """
    profanity_timestamps = []
    for srt in srt_file:
        captions = srt.get("captions", [])
        if not any("********" in caption for caption in captions):
            continue
        timestamp_start, timestamp_end = str(srt["timestamp"]).split(" --> ")
        profanity_timestamps.append(
            (
                convert_timestamp_to_seconds(timestamp_start),
                convert_timestamp_to_seconds(timestamp_end),
            )
        )

    return profanity_timestamps


def write_srt_to_file(srt_map: list, srtfilepath: str) -> None:
    """Writes new srt file based on the clean srt map

    Args:
        srt_map (list): mapped subtitles
        srtfilepath (str): path to the source srt
    """
    clean_path = f"{no_ext(srtfilepath)}-clean.srt"
    with open(clean_path, mode="w", encoding="utf-8-sig") as file:
        for srt in srt_map:
            file.write(f"{srt['caption_index']}\n")
            file.write(f"{srt['timestamp']}\n")
            for caption in srt.get("captions", []):
                file.write(f"{caption}\n")

            file.write("\n")
