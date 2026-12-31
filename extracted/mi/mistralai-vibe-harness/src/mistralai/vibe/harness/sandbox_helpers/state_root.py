"""The sandbox helpers' private state directories of the effective user.

Background processes and the records of running `bash` calls each keep one; a host that
gives background processes a root of its own moves only theirs. The sandbox drivers' host
folders follow the same rule for a private directory: `open_private_directory`.
"""

import contextlib
import errno
import os
import stat
import tempfile
import time
from pathlib import Path

STATE_ROOT_NAME = "mistralai-vibe-harness"


class PrivateDirectoryError(PermissionError):
    """A directory left as it was: it is not private to the effective user, and cannot be made so.

    `filename` is the directory, and `strerror` says what is wrong with it.
    """

    def __init__(self, path: Path, problem: str) -> None:
        super().__init__(errno.EACCES, problem, str(path))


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
    return open_private_directory(path)


def make_private_directory(path: Path) -> None:
    """`open_private_directory`, for a caller that needs the directory but not its descriptor."""

    descriptor = open_private_directory(path)
    if descriptor is not None:
        os.close(descriptor)


def open_private_directory(path: Path) -> int | None:
    """Create the directory `path` private to the effective user, or make the user's existing
    directory private; return its open descriptor, or None on Windows.

    On POSIX, an existing directory is checked and changed through that descriptor, so it cannot
    be swapped in between. `PrivateDirectoryError` refuses, unchanged, a link, a file, a
    directory the user cannot open or that another user owns, and a directory group or others
    can write to, where files could have been planted. On Windows, `mkdir` would turn a POSIX
    mode into an access list for the token's default owner, the Administrators group in an
    elevated process, which the same user cannot open unelevated: the directory gets the
    default access list, then an owner and an access list that name the user alone, and
    `PrivateDirectoryError` refuses a file, a reparse point, and a directory the user cannot make
    private, such as one whose access list the user may not change.
    """

    if os.name == "nt":
        try:
            path.mkdir(exist_ok=True)
        except FileExistsError as error:
            raise PrivateDirectoryError(path, "is not a folder") from error
        # Here, not at the top: `processes` imports this module through its store, and a `bash`
        # call would load the whole process client for its record.
        from .processes.windows import protect_state_directory  # noqa: PLC0415

        try:
            protect_state_directory(path)
        except PermissionError as error:
            raise PrivateDirectoryError(path, "cannot be made private by this user") from error
        except OSError as error:
            if error.errno != errno.ELOOP:
                raise
            raise PrivateDirectoryError(path, "is a reparse point, not a folder") from error
        return None

    with contextlib.suppress(FileExistsError):
        os.mkdir(path, mode=0o700)
    try:
        descriptor = os.open(
            path,
            os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
        )
    except PermissionError as error:
        raise PrivateDirectoryError(path, "cannot be opened by this user") from error
    except OSError as error:
        if error.errno not in (errno.ELOOP, errno.ENOTDIR):
            raise
        raise PrivateDirectoryError(path, "is not a folder") from error
    try:
        secure_posix_directory(descriptor, path)
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor


def secure_posix_directory(descriptor: int, path: Path) -> None:
    """Make the directory open as `descriptor` private to the effective user, or refuse it.

    `PrivateDirectoryError` refuses it unchanged when it is not a directory, when another user
    owns it, when group or others can write to it, or when this user cannot change its mode. One
    they could only read or enter is made private.
    """

    status = os.fstat(descriptor)
    if not stat.S_ISDIR(status.st_mode):
        raise PrivateDirectoryError(path, "is not a folder")
    if status.st_uid != os.geteuid():
        raise PrivateDirectoryError(path, f"belongs to user id {status.st_uid}, not to this user")
    mode = stat.S_IMODE(status.st_mode)
    if mode & 0o022:
        raise PrivateDirectoryError(path, f"is writable by group or others (mode {mode:#o})")
    try:
        os.fchmod(descriptor, 0o700)
    except PermissionError as error:
        raise PrivateDirectoryError(path, "cannot be made private by this user") from error
    mode = stat.S_IMODE(os.fstat(descriptor).st_mode)
    if mode != 0o700:
        raise PrivateDirectoryError(path, f"cannot be made private (mode {mode:#o})")


_WINDOWS_TRANSIENT_REPLACE_ERRORS = frozenset({5, 32})
_WINDOWS_REPLACE_ATTEMPTS = 6
_WINDOWS_REPLACE_BASE_DELAY_SECONDS = 0.05


def replace_file(source: str | os.PathLike[str], target: str | os.PathLike[str]) -> None:
    """Replace ``target`` with ``source``, retrying transient Windows file-sharing locks."""
    if os.name != "nt":
        os.replace(source, target)
        return
    for attempt in range(_WINDOWS_REPLACE_ATTEMPTS):
        try:
            os.replace(source, target)
            return
        except OSError as error:
            if (
                getattr(error, "winerror", None) not in _WINDOWS_TRANSIENT_REPLACE_ERRORS
                or attempt == _WINDOWS_REPLACE_ATTEMPTS - 1
            ):
                raise
            time.sleep(_WINDOWS_REPLACE_BASE_DELAY_SECONDS * (2**attempt))
