"""Name host-backed sandboxes and read their files without escaping the mounted workspace."""

import errno
import os
import stat
import sys
import uuid
from pathlib import Path
from typing import BinaryIO

from .port import SandboxFileNotFoundError

# Linux locates each name with O_PATH, which opens nothing: a FIFO or a device node made in the
# sandbox is never opened, and a folder needs no read permission. Elsewhere the file is opened
# without blocking or taking a terminal, so a socket fails with OSError. macOS opens each folder
# with O_SEARCH, which needs only search permission, as a path lookup does; O_NOFOLLOW_ANY makes a
# link there fail with ELOOP rather than ENOTDIR. Other hosts open folders as the file, so each
# folder needs read permission.
_O_PATH: int | None = getattr(os, "O_PATH", None)
# Require both O_PATH and /proc/self/fd, and keep one module-level decision for locating and
# reading so a later sys.platform change cannot mismatch O_PATH flags with os.fdopen or /proc.
_USE_O_PATH = sys.platform == "linux" and _O_PATH is not None and os.path.isdir("/proc/self/fd")
if _USE_O_PATH and _O_PATH is not None:
    _LOCATE_FLAGS: int = _O_PATH | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
    _LOCATE_FOLDER_FLAGS: int = _LOCATE_FLAGS
else:
    _LOCATE_FLAGS = (
        os.O_RDONLY
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_NOCTTY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    _LOCATE_FOLDER_FLAGS = _LOCATE_FLAGS
    # typeshed has no O_SEARCH for macOS, which Python does define there.
    _O_SEARCH: int | None = getattr(os, "O_SEARCH", None)
    _O_NOFOLLOW_ANY: int | None = getattr(os, "O_NOFOLLOW_ANY", None)
    if _O_SEARCH is not None and _O_NOFOLLOW_ANY is not None:
        _LOCATE_FOLDER_FLAGS = _O_SEARCH | _O_NOFOLLOW_ANY | getattr(os, "O_CLOEXEC", 0)


def new_local_sandbox_id(
    prefix: str, execution_id: str | None, stable_id: str | None = None
) -> str:
    """Name a new local sandbox after the run that owns it, else its stable ID, else randomly.

    The ID names the sandbox's host workspace, so two live sandboxes must never share one. Sessions
    started together, in one process or several, can read the same clock value, so the ID with no
    run and no stable ID is random rather than time-based.
    """

    if execution_id is not None:
        return f"{prefix}{execution_id}"
    if stable_id is not None:
        return f"{prefix}{stable_id}"
    return f"{prefix}{uuid.uuid4().hex[:20]}"


def read_host_workspace_file(
    host_workspace: str | Path,
    sandbox_workspace: str,
    requested_path: str,
    max_bytes: int,
    *,
    tail: bool = False,
) -> bytes:
    """Read one sandbox file beneath its trusted host workspace, at most `max_bytes + 1` bytes so
    the caller can tell a file over its limit, or with `tail` its last `max_bytes` bytes.

    A process in the sandbox can swap a checked name for a link before the read opens it. So the
    path is resolved and checked first, then located one name at a time from the workspace without
    following a link: a link that appears after the check is refused, not followed.
    """

    try:
        relative = Path(requested_path).relative_to(sandbox_workspace)
    except ValueError as error:
        raise ValueError(
            f"sandbox path {requested_path!r} escapes workspace {sandbox_workspace!r}"
        ) from error

    escapes = f"sandbox path {requested_path!r} escapes host workspace {sandbox_workspace!r}"
    root = Path(host_workspace).resolve(strict=True)
    try:
        resolved = (root / relative).resolve(strict=False)
    except FileNotFoundError:
        raise SandboxFileNotFoundError(requested_path) from None
    except RuntimeError as error:
        # Python 3.12 reports a link loop the sandbox made this way; later versions give ELOOP
        # in the walk below. Its message would name the host workspace.
        raise ValueError(escapes) from error
    except OSError as error:
        # `resolve` read a link that the sandbox swapped for a file meanwhile.
        if error.errno == errno.EINVAL:
            raise ValueError(escapes) from error
        raise
    if not resolved.is_relative_to(root):
        raise ValueError(escapes)
    try:
        if os.open not in os.supports_dir_fd:
            # shortcut: Windows has no directory-relative open, so a link swapped in after the
            # check is still followed there; walk the path with handles if a Windows host must
            # resist it.
            with resolved.open("rb") as file:
                return _read(file, max_bytes, tail)
        located = _locate(root, resolved.relative_to(root).parts)
    except (FileNotFoundError, NotADirectoryError):
        raise SandboxFileNotFoundError(requested_path) from None
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise ValueError(escapes) from error
        raise

    try:
        if not stat.S_ISREG(os.fstat(located).st_mode):
            raise RuntimeError(f"Path is not a file: {requested_path}")
        if _USE_O_PATH:
            # Opening the located file through its descriptor opens that same file.
            with open(f"/proc/self/fd/{located}", "rb") as file:
                return _read(file, max_bytes, tail)
        with os.fdopen(located, "rb", closefd=False) as file:
            return _read(file, max_bytes, tail)
    finally:
        os.close(located)


def _read(file: BinaryIO, max_bytes: int, tail: bool) -> bytes:
    if tail:
        file.seek(max(0, os.fstat(file.fileno()).st_size - max_bytes))
    return file.read(max_bytes + 1)


def _locate(root: Path, names: tuple[str, ...]) -> int:
    """Locate `names` beneath `root` one at a time and return the last one's descriptor. A link
    among them raises ELOOP."""

    descriptor = os.open(root, _LOCATE_FOLDER_FLAGS)
    try:
        for index, name in enumerate(names):
            flags = _LOCATE_FLAGS if index == len(names) - 1 else _LOCATE_FOLDER_FLAGS
            child = os.open(name, flags, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
            # O_PATH with O_NOFOLLOW locates a link instead of refusing it.
            if stat.S_ISLNK(os.fstat(descriptor).st_mode):
                raise OSError(errno.ELOOP, "Path holds a link", name)
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor
