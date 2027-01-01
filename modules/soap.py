import logging

from modules.audio_video import clean_video
from modules.profanity import (
    compile_profanity_pattern,
    find_profanity_srt,
    load_profanity,
)
from modules.srt import (
    find_profanity_timestamps,
    load_srt,
    map_srt_file,
    write_srt_to_file,
)

logger = logging.getLogger(__name__)


def start_soap(videofilepath: str, srtfilepath: str) -> None:
    logger.info("Loading srt file")
    srt_file = load_srt(filepath=srtfilepath)

    logger.info("Mapping srt file to object")
    srt_map = map_srt_file(srt_file=srt_file)

    logger.info("Removing profanity from srt map")
    pattern = compile_profanity_pattern(load_profanity())
    for srt in srt_map:
        srt["captions"] = find_profanity_srt(
            captions=srt["captions"], pattern=pattern
        )

    logger.info("Get timestamps of profanity from srt file")
    timestamps = find_profanity_timestamps(srt_file=srt_map)

    logger.info("Removing profanity from audio")
    clean_video(videofilepath=videofilepath, timestamps=timestamps)

    logger.info("Writing new srt file")
    write_srt_to_file(srt_map=srt_map, srtfilepath=srtfilepath)

    logger.info("Done!")
