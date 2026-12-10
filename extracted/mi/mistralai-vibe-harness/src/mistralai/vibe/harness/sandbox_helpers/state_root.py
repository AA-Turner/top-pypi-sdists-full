"""The sandbox helpers' private state directories of the effective user.

Background processes and the records of running `bash` calls each keep one; a host that
gives background processes a root of its own moves only theirs.
"""

import contextlib
import errno
import os
import stat
import tempfile
from pathlib import Path

STATE_ROOT_NAME = "mistralai-vibe-harness"


def open_user_state_root(name: str) -> tuple[Path, int | None, bool]:
    """Open the helpers' state directory `name` of the effective user, creating it private.

    It is under `$XDG_STATE_HOME` when that is set, else under `~/.local/state`; when that folder
    cannot be used, or the user has no home folder, under the temporary directory, which is the
    degraded case. Returns the directory, its open descriptor (None on Windows) and whether it is
    degraded.
    """

    xdg_state_home = os.environ.get("XDG_STATE_HOME")
    try:
        # `Path.home()` raises RuntimeError for a user with no `HOME` and no passwd entry.
        preferred_base = (
            Path(xdg_state_home) if xdg_state_home else Path.home() / ".local" / "state"
        )
        managed_root = preferred_base / STATE_ROOT_NAME / name
        return managed_root, open_managed_state_root(managed_root), False
    except (OSError, RuntimeError):
        managed_root = Path(tempfile.gettempdir()) / f"{STATE_ROOT_NAME}-{name}"
        return managed_root, open_managed_state_root(managed_root), True


def open_managed_state_root(path: Path) -> int | None:
    """Create the private directory `path` and its parents; return its open descriptor, or None
    on Windows, where the directory's access list is restricted instead."""

    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name == "nt":
        path.mkdir(exist_ok=True, mode=0o700)
        # Here, not at the top: `processes` imports this module through its store, and a `bash`
        # call would load the whole process client for its record.
        from .processes.windows import protect_state_directory  # noqa: PLC0415

        protect_state_directory(path)
        return None

    with contextlib.suppress(FileExistsError):
        os.mkdir(path, mode=0o700)
    descriptor = os.open(
        path,
        os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
    )
    try:
        secure_posix_directory(descriptor, path)
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor


def secure_posix_directory(descriptor: int, path: Path) -> None:
    """Check that the directory open as `descriptor` is owned by the effective user, and make it
    private to that user."""

    status = os.fstat(descriptor)
    if not stat.S_ISDIR(status.st_mode) or status.st_uid != os.geteuid():
        raise PermissionError(
            errno.EACCES,
            "helper state directory must be owned by the effective user",
            path,
        )
    os.fchmod(descriptor, 0o700)
    if stat.S_IMODE(os.fstat(descriptor).st_mode) != 0o700:
        raise PermissionError(errno.EACCES, "helper state directory is not private", path)
