"""A child that ended and is not reaped yet: its `/proc` entry still says which cgroup it died in, and goes with the
reaping. Linux; elsewhere nothing here knows."""

from __future__ import annotations

import os
from pathlib import Path


def has_child_ended(pid: int, *, should_wait: bool = False) -> bool | None:
    """Whether this process's child ``pid`` ended, left for its parent to reap. ``should_wait``: once it has. None where
    that cannot be told (no `waitid`, reaped already)."""
    if not hasattr(os, "waitid"):
        return None
    try:
        return os.waitid(os.P_PID, pid, os.WEXITED | os.WNOWAIT | (0 if should_wait else os.WNOHANG)) is not None
    except OSError:
        return None


def load_cgroup(pid: int | str) -> str | None:
    """`/proc/<pid>/cgroup` (``"self"``: this process's); None when there is none to read."""
    try:
        return Path(f"/proc/{pid}/cgroup").read_text()
    except (OSError, ValueError):
        return None
