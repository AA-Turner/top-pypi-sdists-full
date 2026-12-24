"""Git LFS files: git holds a pointer of a few lines, the file itself is stored elsewhere."""

from __future__ import annotations

import re

from ..repository import RepositoryReader
from .large_files import KnownContent

_HEAD = b"version https://git-lfs.github.com/spec/"
_POINTER = re.compile(rb"^oid sha256:([0-9a-f]{64})\nsize (\d+)$", re.M)


def is_lfs_pointer(full: str, size: int) -> bool:
    """A file never downloaded here: its pointer, which git holds as it is."""
    if size > 1024:
        return False
    try:
        with open(full, "rb") as fh:
            return fh.read(len(_HEAD)) == _HEAD
    except OSError:
        return False


def read_lfs_content(reader: RepositoryReader, path: str) -> KnownContent | None:
    """What the pointer in the index says the file holds; None when the index has no pointer there."""
    match = _POINTER.search(reader.run("cat-file", "blob", f":0:{path}", ok=(0, 128)))
    return KnownContent(match.group(1).decode(), int(match.group(2)), is_blob=False) if match is not None else None
