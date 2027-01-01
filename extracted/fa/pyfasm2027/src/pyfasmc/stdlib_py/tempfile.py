"""Pure-FASM compiled `tempfile` stdlib module."""

from __future__ import annotations

import os
import random
import shutil
import time


def gettempdir() -> str:
    """Return the system temporary directory path."""
    for var in ("TEMP", "TMP", "TMPDIR"):
        val: str = os.getenv(var, "")
        if len(val) > 0 and os.path.isdir(val):
            return val
    if os.name == "nt":
        return "."
    if os.path.isdir("/tmp"):
        return "/tmp"
    return "."


def _rand_token(length: int = 8) -> str:
    alphabet: str = "abcdefghijklmnopqrstuvwxyz0123456789"
    parts: list[str] = []
    i: int = 0
    while i < length:
        parts.append(alphabet[random.randint(0, 35)])
        i += 1
    return "".join(parts)


def mkdtemp(suffix: str = "", prefix: str = "tmp", dir: str = "") -> str:
    """Create and return a unique temporary directory path."""
    base: str = dir if len(dir) > 0 else gettempdir()
    attempt: int = 0
    while attempt < 64:
        tag: str = str(time.time_ns() & 0xFFFF) + "_" + _rand_token(6)
        cand: str = os.path.join(base, prefix + tag + suffix)
        if not os.path.exists(cand):
            os.mkdir(cand)
            return cand
        attempt += 1
    raise OSError("No usable temporary directory name found")


class TemporaryDirectory:
    """Context manager creating a temporary directory and removing it on exit."""

    name: str
    _cleaned: bool

    def __init__(self, suffix: str = "", prefix: str = "tmp", dir: str = "") -> None:
        self.name = mkdtemp(suffix, prefix, dir)
        self._cleaned = False

    def __enter__(self) -> str:
        return self.name

    def cleanup(self) -> None:
        if not self._cleaned:
            self._cleaned = True
            if os.path.exists(self.name):
                shutil.rmtree(self.name)

    def __exit__(self) -> None:
        self.cleanup()
