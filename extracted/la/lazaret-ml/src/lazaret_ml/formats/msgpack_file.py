"""Structure of a Flax ``.msgpack`` file, read in the worker. No value is built.

A msgpack map of 2, 3 or 4 entries starts with the byte ``0x82``, ``0x83`` or ``0x84``.
Read as a pickle, those are EXT1, EXT2 and EXT4: look up an extension number in Python's
registry, which is empty unless a program filled it, so unpickling stops there. A scanner
that takes the file for a pickle reports an opaque extension call. :func:`validate` shows
that the file is what its name says, from the first byte to the last.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import BinaryIO

FIRST = frozenset({0x82, 0x83, 0x84})
MAX_ITEMS = 5_000_000
MAX_DEPTH = 64
# Leading byte -> bytes of the value itself.
FIXED = {
    **dict.fromkeys((0xC0, 0xC2, 0xC3), 0),
    **dict.fromkeys((0xCC, 0xD0), 1),
    **dict.fromkeys((0xCD, 0xD1), 2),
    **dict.fromkeys((0xCA, 0xCE, 0xD2), 4),
    **dict.fromkeys((0xCB, 0xCF, 0xD3), 8),
    # fixext 1 to 16: a type byte and the data
    **{0xD4 + i: 1 + 2**i for i in range(5)},
}
# Leading byte -> (bytes of the length field, extra bytes after it).
SIZED = {
    **{0xC4 + i: (2**i, 0) for i in range(3)},  # bin
    **{0xC7 + i: (2**i, 1) for i in range(3)},  # ext, with a type byte
    **{0xD9 + i: (2**i, 0) for i in range(3)},  # str
}
# Leading byte -> (bytes of the count field, values per entry).
NESTED = {0xDC: (2, 1), 0xDD: (4, 1), 0xDE: (2, 2), 0xDF: (4, 2)}


class MsgpackError(ValueError):
    pass


def _number(handle: BinaryIO, size: int) -> int:
    raw = handle.read(size)
    if len(raw) != size:
        raise MsgpackError("file is cut short")
    return int.from_bytes(raw, "big")


def _next(handle: BinaryIO) -> tuple[int, int]:
    """Read one value's head: (bytes of data to skip, number of values nested in it)."""
    lead = _number(handle, 1)
    if lead <= 0x7F or lead >= 0xE0:  # small integer
        return 0, 0
    if lead <= 0x8F:
        return 0, 2 * (lead & 0x0F)
    if lead <= 0x9F:
        return 0, lead & 0x0F
    if lead <= 0xBF:
        return lead & 0x1F, 0
    if lead in FIXED:
        return FIXED[lead], 0
    if lead in SIZED:
        width, extra = SIZED[lead]
        return _number(handle, width) + extra, 0
    if lead in NESTED:
        width, each = NESTED[lead]
        return 0, each * _number(handle, width)
    raise MsgpackError(f"byte {lead:#04x} is not used in msgpack")


def check(path: Path) -> None:
    """Raise MsgpackError unless the whole file is one map of 2 to 4 entries."""
    size = path.stat().st_size
    with path.open("rb") as handle:
        first = handle.read(1)
        if not first or first[0] not in FIRST:
            raise MsgpackError("does not start with a map of 2 to 4 entries")
        handle.seek(0)
        waiting = [1]  # values still to read at each level
        items = 0
        while waiting:
            if waiting[-1] == 0:
                waiting.pop()
                continue
            waiting[-1] -= 1
            items += 1
            if items > MAX_ITEMS:
                raise MsgpackError(f"more than {MAX_ITEMS} values")
            skip, nested = _next(handle)
            if skip:
                if handle.tell() + skip > size:
                    raise MsgpackError("a value runs past the end of the file")
                handle.seek(skip, os.SEEK_CUR)
            if nested:
                if len(waiting) >= MAX_DEPTH:
                    raise MsgpackError(f"nested deeper than {MAX_DEPTH} levels")
                waiting.append(nested)
        if handle.tell() != size:
            raise MsgpackError(f"{size - handle.tell()} byte(s) after the map")


def validate(root: Path, files: list[str]) -> dict[str, str]:
    """path -> what is wrong with it, or an empty string."""
    found = {}
    for name in files:
        try:
            check(root / name)
            found[name] = ""
        except (MsgpackError, OSError) as exc:
            found[name] = str(exc)[:200] or type(exc).__name__
    return found
