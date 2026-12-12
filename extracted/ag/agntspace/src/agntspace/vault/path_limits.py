"""What a file path may be on this computer.

Two limits decide whether a file can be created or opened, and both fail
without saying so:

* one NAME (a single file or folder name) holds at most 255 bytes on every
  mainstream filesystem;
* on Windows the WHOLE path holds at most 259 characters unless long paths
  are switched on for the machine.

Past either limit the operating system answers "no such file". A reader that
asks ``is_file()`` then reports a file that is on the disk as missing.
Measured 2026-12-11 on a copy of a vault whose folder path was 28 characters
longer than the original: three item files at 260 to 282 characters were
listed in their folder, readable through an extended-length path, and
invisible to ``is_file()`` and ``open()`` (``FileNotFoundError``, errno 2).
An import reported them as "3 failed" with no reason.

This module answers two questions: how long a new name may be in a given
folder, and why a file that should be there cannot be read.
"""

from __future__ import annotations

import errno
import ntpath
import os
import posixpath
from typing import Any

MAX_NAME_BYTES = 255  # arch:deterministic - filesystem limit for one name (NTFS, ext4, APFS)
WINDOWS_MAX_PATH = 260  # arch:deterministic - MAX_PATH; it counts the closing NUL, so 259 characters are usable
_WINDOWS_NAME_TOO_LONG = 206  # arch:deterministic - ERROR_FILENAME_EXCED_RANGE

STATE_OK = "ok"
STATE_MISSING = "missing"
STATE_TOO_LONG = "path_too_long"


def _is_windows() -> bool:
    return os.name == "nt"


def _basename(text: str) -> str:
    """The last name in a path, by the same switch the limits follow.

    ``os.path.basename`` splits by the HOST's rules, so a Windows path read
    on Linux has no separator at all and its "name" is the whole path. The
    limits here follow ``_is_windows``; the name they are applied to has to
    follow it too, or a test that simulates one system on the other measures
    something no computer does.
    """
    return ntpath.basename(text) if _is_windows() else posixpath.basename(text)


def _windows_long_paths_enabled() -> bool:
    """Whether this Windows has long paths switched on (``LongPathsEnabled``).

    With it on, Python opens paths past 259 characters, so a "not found" on
    a long path means what it says. ``False`` when the setting cannot be
    read: the limit is then taken to apply.
    """
    if not _is_windows():
        return False
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\FileSystem",
        ) as key:
            value, _kind = winreg.QueryValueEx(key, "LongPathsEnabled")
        return int(value) == 1
    except (ImportError, OSError, ValueError, TypeError):
        return False


def name_room(directory: str | os.PathLike[str], extension: str = "") -> int:
    """How many characters a new file's stem may have in ``directory``.

    The answer honours the one-name limit everywhere and the whole-path
    limit on Windows. It can be zero or negative when the folder itself is
    already too deep; the caller decides what to do with that.
    """
    room = MAX_NAME_BYTES - len(extension.encode("utf-8"))
    if _is_windows():
        whole = (WINDOWS_MAX_PATH - 1) - len(str(directory)) - 1 - len(extension)
        room = min(room, whole)
    return room


def trim_slug(slug: str, limit: int) -> str:
    """``slug`` cut to at most ``limit`` characters, still a valid slug.

    Cuts at a hyphen when one is near the end, so a word is not left in
    half, and never leaves a trailing hyphen.
    """
    if limit <= 0 or len(slug) <= limit:
        return slug
    cut = slug[:limit]
    hyphen = cut.rfind("-")
    if hyphen >= limit * 3 // 4:
        cut = cut[:hyphen]
    return cut.strip("-") or slug[:limit].strip("-")


def _extended(path: str) -> str:
    """The extended-length form of a Windows path, which has no 259 limit."""
    full = os.path.abspath(path)
    if full.startswith("\\\\?\\"):
        return full
    if full.startswith("\\\\"):
        return "\\\\?\\UNC\\" + full[2:]
    return "\\\\?\\" + full


def file_state(path: str | os.PathLike[str]) -> dict[str, Any]:
    """Whether ``path`` can be read as a file here, and if not, why.

    ``{"state": "ok"}``, ``{"state": "missing"}`` or ``{"state":
    "path_too_long", "length": n, "limit": m, "counts": "path" | "name"}``.
    "Too long" is measured, never guessed from the length alone: on Windows
    the file must be visible through an extended-length path while the
    normal one cannot see it. A long path to a file that is not there is
    "missing".
    """
    text = str(path)
    name_bytes = len(_basename(text).encode("utf-8"))
    if name_bytes > MAX_NAME_BYTES:
        return {"state": STATE_TOO_LONG, "length": name_bytes,
                "limit": MAX_NAME_BYTES, "counts": "name"}
    try:
        if os.path.isfile(text):
            return {"state": STATE_OK}
    except (OSError, ValueError):
        pass
    if _is_windows() and len(os.path.abspath(text)) >= WINDOWS_MAX_PATH:
        try:
            reachable = os.path.isfile(_extended(text))
        except (OSError, ValueError):
            reachable = False
        if reachable:
            return {"state": STATE_TOO_LONG, "length": len(os.path.abspath(text)),
                    "limit": WINDOWS_MAX_PATH - 1, "counts": "path"}
    return {"state": STATE_MISSING}


def new_file_error(path: str | os.PathLike[str]) -> OSError | None:
    """The error creating a file at ``path`` would raise for its length.

    ``None`` when the length is no obstacle. For a caller that has to say,
    without writing, whether a write would work: the error is the one the
    operating system gives, so ``too_long_error`` reads it the same way
    it reads a real one. Measured on Windows 2026-12-11: creating a file
    past 259 characters raises ``FileNotFoundError`` (errno 2).
    """
    text = str(path)
    if len(_basename(text).encode("utf-8")) > MAX_NAME_BYTES:
        return OSError(errno.ENAMETOOLONG, os.strerror(errno.ENAMETOOLONG), text)
    if (_is_windows() and len(os.path.abspath(text)) >= WINDOWS_MAX_PATH
            and not _windows_long_paths_enabled()):
        return FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), text)
    return None


def too_long_error(exc: BaseException) -> dict[str, Any] | None:
    """The measurement behind an ``OSError`` raised for a path that is too long.

    ``None`` when the error is about something else. Windows reports a
    too-long path on a write as "path not found" (errno 2), so there the
    length of the path the error names decides, unless long paths are
    switched on: then a long path is not the reason.
    """
    if not isinstance(exc, OSError):
        return None
    name = os.fspath(exc.filename) if isinstance(exc.filename, (str, os.PathLike)) else ""
    if not isinstance(name, str):
        name = ""
    base_bytes = len(_basename(name).encode("utf-8")) if name else 0
    if exc.errno == errno.ENAMETOOLONG or base_bytes > MAX_NAME_BYTES:
        return {"state": STATE_TOO_LONG, "length": base_bytes or len(name),
                "limit": MAX_NAME_BYTES, "counts": "name"}
    if getattr(exc, "winerror", None) == _WINDOWS_NAME_TOO_LONG or (
            _is_windows() and name and len(os.path.abspath(name)) >= WINDOWS_MAX_PATH
            and not _windows_long_paths_enabled()):
        return {"state": STATE_TOO_LONG, "length": len(os.path.abspath(name)) if name else 0,
                "limit": WINDOWS_MAX_PATH - 1, "counts": "path"}
    return None


__all__ = [
    "MAX_NAME_BYTES",
    "STATE_MISSING",
    "STATE_OK",
    "STATE_TOO_LONG",
    "WINDOWS_MAX_PATH",
    "file_state",
    "name_room",
    "new_file_error",
    "too_long_error",
    "trim_slug",
]
