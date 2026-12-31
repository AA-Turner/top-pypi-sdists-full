"""StrEnum, on Python 3.10 too: the CLI wheel vendors this package and still runs on it."""

from __future__ import annotations

import sys
from collections.abc import Mapping

if sys.version_info >= (3, 11):
    from enum import StrEnum
else:  # pragma: no cover - exercised only on 3.10
    from enum import Enum

    class StrEnum(str, Enum):
        """3.11's StrEnum: `str(member)` is its value, never `Class.MEMBER`."""

        def __str__(self) -> str:
            return str(self.value)


def make_word_enum(module: str, name: str, doc: str, words: Mapping[str, str]) -> type[StrEnum]:
    """A StrEnum of words a JSON list holds, for a record's field: member -> value."""
    enum = StrEnum(name, dict(words), module=module)
    enum.__doc__ = doc
    return enum


__all__ = ["StrEnum", "make_word_enum"]
