"""Atomic file writes and reads that survive Windows' brief refusals.

On Windows, renaming a file over one that another handle holds open, or
opening a file another process is replacing at that instant, fails with
``PermissionError``: WinError 5 ("Access is denied") or 32 ("being used by
another process"). The holder is usually a reader in another thread or
process, or a virus scanner or indexer looking at a file just written. The
window is milliseconds, so a short bounded back-off clears it, and a refusal
that outlasts the bound is a real one: it is raised, never swallowed.

``DefaultsSync._save_json`` (``skills/sync.py``) shipped this back-off first
(2026-09-06); it moved here on 2026-12-27 so the reviewed-lessons store of
``agent_runs/continuous.py`` could use the same loop instead of a third copy.
``skills/usage.py`` keeps its own one-retry, fail-soft writer on purpose: a
lost usage increment is allowed there, and its contract is never to raise.
"""

from __future__ import annotations

import os
import threading
import time
from pathlib import Path

#: Six attempts with a doubling back-off from 25 ms: about 0.8 s of waiting
#: before a refusal that has not cleared is raised.
REPLACE_ATTEMPTS = 6  # arch:deterministic — structural retry bound for an OS sharing window, not tunable strategy
REPLACE_BACKOFF_S = 0.025  # arch:deterministic — structural retry bound for an OS sharing window, not tunable strategy


def replace_retrying(
    tmp: Path,
    path: Path,
    *,
    attempts: int = REPLACE_ATTEMPTS,
    backoff_s: float = REPLACE_BACKOFF_S,
) -> None:
    """``os.replace(tmp, path)``, retried through a sharing refusal.

    Raises the last ``PermissionError`` when ``attempts`` are used up. Any
    other error (a missing source, a full disk) is raised at once.
    """
    for attempt in range(attempts):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(backoff_s * (2**attempt))


def write_text_atomic(
    path: Path,
    text: str,
    *,
    attempts: int = REPLACE_ATTEMPTS,
    backoff_s: float = REPLACE_BACKOFF_S,
) -> None:
    """Write ``text`` to ``path`` so a reader sees the old file or the new
    one, never half of either.

    The temporary file's name is unique per writer (process and thread), so
    two writers never truncate each other's, and it never outlives the call:
    on success the rename consumed it, on failure it is removed before the
    error propagates.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}-{threading.get_ident()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    try:
        replace_retrying(tmp, path, attempts=attempts, backoff_s=backoff_s)
    finally:
        tmp.unlink(missing_ok=True)


def read_text_retrying(
    path: Path,
    *,
    attempts: int = REPLACE_ATTEMPTS,
    backoff_s: float = REPLACE_BACKOFF_S,
) -> str:
    """``path.read_text(encoding="utf-8")``, retried through a sharing refusal
    (the file being renamed over at that instant). ``FileNotFoundError`` is
    raised at once: a missing file is an answer, not a refusal."""
    for attempt in range(attempts):
        try:
            return path.read_text(encoding="utf-8")
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(backoff_s * (2**attempt))
    raise AssertionError("unreachable")  # pragma: no cover — the loop returns or raises
