"""Path checks shared by the steps that read files out of quarantine."""

from __future__ import annotations

from pathlib import Path, PurePosixPath


def linked_part(base: Path, relative: str) -> str | None:
    """The first part of ``base/relative`` below ``base`` that is a link, or None.

    Checking only the last part misses a linked folder: ``a/b.bin`` can be a plain file
    inside a folder ``a`` that links elsewhere.
    """
    path = base
    parts: list[str] = []
    for part in PurePosixPath(relative).parts:
        path = path / part
        parts.append(part)
        if path.is_symlink():
            return "/".join(parts)
    return None
