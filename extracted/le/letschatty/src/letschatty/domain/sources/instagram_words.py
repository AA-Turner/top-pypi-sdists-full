"""The words of an Instagram comment or story source. Pure rules, no I/O."""
from __future__ import annotations

import re
import unicodedata
from typing import Iterable, Optional, Tuple

from ...models.analytics.sources.instagram_interaction_sources import InstagramCommentSource

_COMBINING_TILDE = "\u0303"


def normalize_words(text: str) -> str:
    """Lowercase, without accents and with single spaces. The «ñ» is a letter, not an accented «n»: it stays."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    kept = "".join(
        char for index, char in enumerate(decomposed)
        if not unicodedata.combining(char) or (char == _COMBINING_TILDE and decomposed[index - 1:index] == "n")
    )
    return " ".join(unicodedata.normalize("NFC", kept).split())


def _contains_whole(text: str, word: str) -> bool:
    """`word` in `text`, not glued to other letters or digits. An edge that is not one (an emoji, «#») needs no
    boundary."""
    before = r"(?<!\w)" if re.match(r"\w", word[0]) else ""
    after = r"(?!\w)" if re.match(r"\w", word[-1]) else ""
    return re.search(before + re.escape(word) + after, text) is not None


def matches_words(words: Iterable[str], text: str) -> bool:
    """Whether `text` has any of the words, whole, ignoring case and accents. No words: anything matches."""
    wanted = [normalize_words(word) for word in words]
    if not wanted:
        return True
    normalized = normalize_words(text)
    return any(word and _contains_whole(normalized, word) for word in wanted)


def find_repeated_word(
    source: InstagramCommentSource, others: Iterable[object],
) -> Optional[Tuple[InstagramCommentSource, str]]:
    """The first word of `source` another active comment source already has, on the same account and the same
    publication scope (the same publication, or both on all of them). `others` must not include `source` itself."""
    if not source.active:
        return None
    for other in others:
        if not (isinstance(other, InstagramCommentSource) and other.active
                and other.account_id == source.account_id and other.publication_id == source.publication_id):
            continue
        taken = {normalize_words(word) for word in other.words}
        for word in source.words:
            if normalize_words(word) in taken:
                return other, word
    return None
