from modules.profanity import (
    compile_profanity_pattern,
    find_profanity_srt,
    load_profanity,
)


def test_load_profanity_strips_whitespace():
    words = load_profanity()
    assert "ass" in words
    assert "bastard" in words
    assert "bastard " not in words
    assert "" not in words


def test_find_profanity_is_case_insensitive():
    pattern = compile_profanity_pattern(["fuck"])
    assert find_profanity_srt(["Fuck this"], pattern=pattern) == [
        "******** this"
    ]


def test_find_profanity_matches_whole_words_only():
    pattern = compile_profanity_pattern(["ass"])
    assert find_profanity_srt(["Go to class"], pattern=pattern) == [
        "Go to class"
    ]
    assert find_profanity_srt(["You ass!"], pattern=pattern) == [
        "You ********!"
    ]


def test_find_profanity_replaces_each_occurrence():
    pattern = compile_profanity_pattern(["fuck", "shit"])
    result = find_profanity_srt(["fuck this shit"], pattern=pattern)
    assert result == ["******** this ********"]


def test_find_profanity_keeps_clean_captions():
    pattern = compile_profanity_pattern(["fuck"])
    captions = ["Hello", "How are you"]
    assert find_profanity_srt(captions, pattern=pattern) == captions


def test_find_profanity_prefers_longer_words():
    pattern = compile_profanity_pattern(["ass", "asshole"])
    assert find_profanity_srt(["asshole"], pattern=pattern) == ["********"]


def test_find_profanity_accepts_profanity_list():
    assert find_profanity_srt(["damn it"], profanities=["damn"]) == [
        "******** it"
    ]


def test_empty_profanity_list_matches_nothing():
    pattern = compile_profanity_pattern([])
    assert find_profanity_srt(["damn it"], pattern=pattern) == ["damn it"]
