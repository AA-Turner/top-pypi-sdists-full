"""Text every store and encoder takes: one rule for the SDK and the server (D19, harbor-turns-durable PR5).
Stdlib only; the SDK gets a generated copy (`probe.generated.text`)."""

from __future__ import annotations

import re

#: A UTF-16 surrogate code point. JSON allows a lone one (`"\ud83d"`, half an emoji a JS `.slice()` cut), Python
#: keeps it, and UTF-8 cannot encode it: `orjson`, Postgres and every `.encode("utf-8")` refuse the whole string.
_SURROGATE = re.compile("[\ud800-\udfff]")
#: What stands in for each one: U+FFFD, the replacement character.
REPLACEMENT = "�"


def to_valid_text(text: str) -> str:
    """``text`` with every surrogate code point as U+FFFD, so it encodes as UTF-8; the same string when it already
    does. NUL is valid UTF-8 and is left alone (the SDK escapes it for Postgres on its own)."""
    if text.isascii() or _SURROGATE.search(text) is None:
        return text
    return _SURROGATE.sub(REPLACEMENT, text)


def to_valid_json(value: object) -> object:
    """``value`` (decoded JSON: dicts, lists, scalars) with every string and dict key through `to_valid_text`: what a
    server does to a body its encoder refused (D19), so one half-emoji never costs the request."""
    if isinstance(value, str):
        return to_valid_text(value)
    if isinstance(value, dict):
        return {to_valid_text(key) if isinstance(key, str) else key: to_valid_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):  # a tuple encodes as a list (orjson)
        return [to_valid_json(item) for item in value]
    return value


def measure_text_bytes(text: str) -> int:
    """``text``'s UTF-8 size, a surrogate counted as the 3 bytes of its U+FFFD (measuring never raises)."""
    return len(text.encode("utf-8", "surrogatepass"))


def keep_text_end(text: str, limit: int) -> str:
    """The last ``limit`` UTF-8 bytes of ``text``, cut on a character boundary; ``text`` itself when it fits."""
    if measure_text_bytes(text) <= limit:
        return text
    return to_valid_text(text).encode("utf-8")[-limit:].decode("utf-8", errors="ignore")
