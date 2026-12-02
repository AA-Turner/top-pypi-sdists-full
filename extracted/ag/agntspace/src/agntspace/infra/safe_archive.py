"""Bounded reads from UNTRUSTED zip archives (threat-model §9.20).

A zip entry can declare a tiny compressed size and decompress to gigabytes (a
zip bomb). The inbox watcher caps the *compressed* file at 10 MB, but a single
entry inside it — a ``.docx``'s ``word/document.xml``, an ``.epub``'s
``content.opf`` — can still expand unbounded, and ``zipfile.ZipFile.read(name)``
decompresses the whole entry into memory with no ceiling.

``read_zip_member_safely`` reads one entry with a hard cap, checking BOTH the
declared uncompressed size (cheap, catches an honest bomb) AND the actual
decompressed byte count (defeats a lying central-directory size).
"""

from __future__ import annotations

import zipfile

__all__ = ["DecompressedTooLarge", "read_zip_member_safely"]

# 50 MB decompressed per entry. Document XML / metadata parts are KBs; 50 MB is
# generous headroom for a legitimately large slide/spreadsheet part while
# bounding a bomb to a survivable allocation.
_DEFAULT_MAX_DECOMPRESSED = 50 * 1024 * 1024


class DecompressedTooLarge(ValueError):
    """An untrusted zip entry decompresses beyond the allowed ceiling.

    Subclasses ``ValueError`` so the ``except Exception`` / ``except ValueError``
    blocks already wrapping the current call sites keep degrading gracefully.
    """


def read_zip_member_safely(
    zf: zipfile.ZipFile,
    name: str,
    *,
    max_decompressed: int = _DEFAULT_MAX_DECOMPRESSED,
) -> bytes:
    """Read one zip entry into memory, refusing a zip-bomb.

    Raises ``KeyError`` if ``name`` is not in the archive (identical to
    ``zf.read``, so existing ``except KeyError`` handlers still fire), and
    ``DecompressedTooLarge`` when the entry exceeds ``max_decompressed`` — by
    its declared size or by its actual decompressed bytes.
    """
    # 1. Cheap reject on the declared uncompressed size.
    info = zf.getinfo(name)  # KeyError if absent — caller handles, like zf.read
    if info.file_size > max_decompressed:
        raise DecompressedTooLarge(
            f"zip entry {name!r} declares {info.file_size} bytes uncompressed "
            f"(> {max_decompressed} cap) - refused (zip bomb)"
        )
    # 2. Bounded actual read — defeats a lying declared size. Read one byte past
    # the cap so "exactly at cap" is distinguishable from "over".
    with zf.open(name) as fh:
        data = fh.read(max_decompressed + 1)
    if len(data) > max_decompressed:
        raise DecompressedTooLarge(
            f"zip entry {name!r} decompressed past the {max_decompressed}-byte "
            f"cap - refused (zip bomb)"
        )
    return data
