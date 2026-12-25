from __future__ import annotations

import re

_TAG_NAME = r"[A-Za-z][\w:.-]*"
_TAG_ATTRIBUTE = r"""\s+[\w:.-]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'<>/=]+)"""
_BARE_TAGS = "speak|emphasis|prosody|say-as|sub|phoneme|p|s|lang|voice|spell|w"
_MARKUP_TAG = re.compile(
    rf"</{_TAG_NAME}\s*>"
    rf"|<{_TAG_NAME}(?:{_TAG_ATTRIBUTE})+\s*/?>"
    rf"|<{_TAG_NAME}\s*/>"
    rf"|<(?i:{_BARE_TAGS})\s*>"
)
_SPACES = re.compile(r"[ \t]{2,}")
_SPACE_BEFORE_PUNCTUATION = re.compile(r" +([,.!?;:])")


def strip_tts_markup(text: str) -> str:
    stripped = _MARKUP_TAG.sub(" ", text)
    stripped = _SPACES.sub(" ", stripped)
    stripped = _SPACE_BEFORE_PUNCTUATION.sub(r"\1", stripped)
    return "\n".join(line.strip() for line in stripped.splitlines()).strip()
