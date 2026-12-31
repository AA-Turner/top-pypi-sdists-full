"""Which large files hold what git already has, whatever their time stamps say: `cp -r`, `touch` and a Docker `COPY` change
only those. The size first, then the hash, for `COMPARE_SECONDS` in all."""

from __future__ import annotations

import hashlib
import os
import time
from collections.abc import Iterable
from dataclasses import dataclass

from probe.generated.units import BYTES_PER_GIB, BYTES_PER_MIB

from ...changed_file import LargeFileBudget

_CHUNK_BYTES = BYTES_PER_MIB
#: No machine hashes faster than this: a file that cannot be done in the time left is not begun.
_FASTEST_BYTES_PER_SECOND = 4 * BYTES_PER_GIB


@dataclass(frozen=True)
class KnownContent:
    """What git has under a name: a blob by its id, or a Git LFS file by the sha256 in its pointer."""

    digest: str
    size: int
    is_blob: bool = True

    def start_hash(self) -> hashlib._Hash:
        name = "sha256" if len(self.digest) == 64 else "sha1"
        return hashlib.new(name, b"blob %d\0" % self.size if self.is_blob else b"", usedforsecurity=False)


@dataclass
class SameFiles:
    """The answer for a list of files; one in neither set differs from what git has."""

    same: set[str]
    #: The right size, and no time left to read them.
    not_compared: set[str]


def find_same_files(root: str, known: Iterable[tuple[str, KnownContent]], budget: LargeFileBudget) -> SameFiles:
    """The smallest first, so one huge file costs only itself."""
    out = SameFiles(set(), set())
    for path, content in sorted(known, key=lambda item: (item[1].size, item[0])):
        is_same = has_content(os.path.join(root, path), content, budget)
        if is_same:
            out.same.add(path)
        elif is_same is None:
            out.not_compared.add(path)
    return out


def has_content(full: str, content: KnownContent, budget: LargeFileBudget) -> bool | None:
    """None: the size is right and the time ran out."""
    try:
        if os.path.islink(full) or os.path.getsize(full) != content.size:
            return False
        with budget.take_compare_time() as seconds, open(full, "rb") as handle:
            if content.size > seconds * _FASTEST_BYTES_PER_SECOND:
                return None
            ends_at, digest = time.monotonic() + seconds, content.start_hash()
            while chunk := handle.read(_CHUNK_BYTES):
                if time.monotonic() > ends_at:
                    return None
                digest.update(chunk)
    except OSError:
        return False
    return digest.hexdigest() == content.digest
