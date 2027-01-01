"""Directories several processes may write at once."""

from __future__ import annotations

import tempfile
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path


@contextmanager
def built_beside(dest: Path, replace: bool = False) -> Iterator[Path]:
    """A path to build a directory at, moved to `dest` whole once the block ends. A `dest` another process placed meanwhile stays; with `replace`, the one there before goes."""
    dest.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(
        prefix=f".{dest.name}-", dir=dest.parent, ignore_cleanup_errors=True
    ) as beside:
        built = Path(beside) / "built"

        yield built

        if replace:
            with suppress(FileNotFoundError):
                dest.rename(Path(beside) / "replaced")

        try:
            built.rename(dest)
        except OSError:
            if not dest.exists():
                raise
