import re
from pathlib import Path

DEFAULT_PROFANITY_PATH = (
    Path(__file__).resolve().parent.parent / "config" / "profanity.txt"
)


def load_profanity(filepath: str | Path = DEFAULT_PROFANITY_PATH) -> list:
    """Loads profanity file

    Args:
        filepath (str | Path): path to the word list

    Returns:
        list
    """
    with open(filepath, mode="r", encoding="utf-8-sig") as file:
        return [line.strip() for line in file if line.strip()]


def compile_profanity_pattern(profanities: list) -> re.Pattern:
    """Compiles a case-insensitive pattern that matches whole words

    Args:
        profanities (list): list of words

    Returns:
        re.Pattern
    """
    words = sorted(
        {word.lower() for word in profanities if word.strip()},
        key=len,
        reverse=True,
    )
    if not words:
        return re.compile(r"(?!x)x")

    escaped = "|".join(re.escape(word) for word in words)
    return re.compile(rf"(?<!\w)(?:{escaped})(?!\w)", re.IGNORECASE)


def find_profanity_srt(
    captions: list,
    profanities: list | None = None,
    pattern: re.Pattern | None = None,
) -> list:
    """Finds profanity on passed in caption and replaces it with stars

    Args:
        captions (list): caption lines from srt
        profanities (list | None): word list, loaded from config if None
        pattern (re.Pattern | None): precompiled pattern for reuse

    Returns:
        list
    """
    if pattern is None:
        if profanities is None:
            profanities = load_profanity()
        pattern = compile_profanity_pattern(profanities)

    return [pattern.sub("********", caption) for caption in captions]
