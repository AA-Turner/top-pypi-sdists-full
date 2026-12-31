"""Open a recorded file only while it still is what was recorded (`open_verified_file`), and hash one."""

from __future__ import annotations
import hashlib
import os
import stat
from typing import Any

from probe.generated.units import BYTES_PER_MIB
from probe.sdk.capture.code.code import SnapshotError, is_inside_tree


def hash_file(path: str) -> tuple[str, int]:
    """``(sha256, size)``."""
    digest, size = hashlib.sha256(), 0
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(BYTES_PER_MIB), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


_HASH_CHUNK = BYTES_PER_MIB


def open_verified_file(cwd: str, entry: dict[str, Any]) -> tuple[str, Any]:
    """Open ONE manifest entry's regular file only if it still matches its
    record, and hand back the descriptor positioned at byte 0.

    Returns ``("ok", fh)`` -- the caller owns and closes ``fh`` -- or
    ``("missing", None)`` / ``("changed", None)``. The file is opened with
    ``O_NOFOLLOW | O_NONBLOCK`` so a symlink or FIFO swapped in since the
    manifest is refused on the descriptor instead of followed or blocked on;
    ``fstat`` re-checks "regular file of the recorded size"; the bytes are hashed
    (bounded to the recorded size) BEFORE anything reads them again, so a
    consumer that streams the same descriptor sends exactly the bytes that were
    verified.
    Raises SnapshotError for a malformed entry or a path that leaves the tree.
    """
    path = entry.get("path")
    if not isinstance(path, str) or not is_inside_tree(path):
        raise SnapshotError(f"manifest entry path {path!r} is not a relative path inside the tree")
    full = os.path.join(cwd, path)
    expected_sha = entry.get("sha256")
    size = entry.get("size")
    if not isinstance(expected_sha, str) or not expected_sha or isinstance(size, bool):
        raise SnapshotError(f"manifest entry {path!r} has no sha256/size; the record is malformed")
    try:
        expected_size = int(size)
    except (TypeError, ValueError):
        raise SnapshotError(f"manifest entry {path!r} has no sha256/size; the record is malformed") from None
    if expected_size < 0:
        raise SnapshotError(f"manifest entry {path!r} has a negative size; the record is malformed")

    try:
        st = os.lstat(full)
    except FileNotFoundError:
        return "missing", None
    except OSError:
        return "changed", None
    if not stat.S_ISREG(st.st_mode) or st.st_size != expected_size:
        return "changed", None
    # Every flag guarded: Windows has neither O_NONBLOCK nor O_NOFOLLOW, and an
    # AttributeError here would escape the fail-open handler.
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_BINARY", 0)
    )
    try:
        fd = os.open(full, flags)
    except FileNotFoundError:
        return "missing", None
    except OSError:
        return "changed", None  # ELOOP (a symlink now), ENXIO, EACCES, ...
    fh = os.fdopen(fd, "rb")
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size != expected_size:
            fh.close()
            return "changed", None
        _clear_nonblock(fd)
        digest, remaining = hashlib.sha256(), expected_size
        while remaining:
            chunk = fh.read(min(_HASH_CHUNK, remaining))
            if not chunk:
                break
            digest.update(chunk)
            remaining -= len(chunk)
        if remaining or digest.hexdigest() != expected_sha:
            fh.close()
            return "changed", None
        fh.seek(0)
    except OSError:
        fh.close()
        return "changed", None
    return "ok", fh


def _clear_nonblock(fd: int) -> None:
    """Drop O_NONBLOCK after the descriptor proved to be a regular file (it was
    only there so a swapped-in FIFO could not block the open). No-op where the
    flag or fcntl does not exist (Windows)."""
    nonblock = getattr(os, "O_NONBLOCK", 0)
    if not nonblock:
        return
    try:
        import fcntl
    except ImportError:
        return
    fcntl.fcntl(fd, fcntl.F_SETFL, fcntl.fcntl(fd, fcntl.F_GETFL) & ~nonblock)
