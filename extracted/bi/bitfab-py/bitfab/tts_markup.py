from __future__ import annotations

import re

_MARKUP_TAG = re.compile(r"</?[A-Za-z][\w:.-]*(?:\s[^<>]*)?/?>")
_SPACES = re.compile(r"[ \t]{2,}")
_SPACE_BEFORE_PUNCTUATION = re.compile(r" +([,.!?;:])")


def strip_tts_markup(text: str) -> str:
    stripped = _MARKUP_TAG.sub(" ", text)
    stripped = _SPACES.sub(" ", stripped)
    stripped = _SPACE_BEFORE_PUNCTUATION.sub(r"\1", stripped)
    return "\n".join(line.strip() for line in stripped.splitlines()).strip()
