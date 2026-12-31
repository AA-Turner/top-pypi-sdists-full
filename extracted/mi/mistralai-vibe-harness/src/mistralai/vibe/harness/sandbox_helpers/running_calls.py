"""Records of the `bash` calls a helper runs, so a later helper run can stop one by its key.

A host that started a call may be gone before the call ends, an app server killed during it for
example: the helper then keeps running the command, and nobody reads its result. When the host
answers that call as interrupted, it stops it with `stop`.

While a call runs, its helper holds an exclusive `flock` on the call's record, a file named after
the SHA-256 of the machine's name and the call's key, in the user's private state directory
`running-calls`. Only the
helper takes that lock (the descriptor is not inherited); a reader takes a shared one, which it
gets only once no helper holds the record. So a lock a reader cannot get proves that the helper the
record names still runs; a record whose lock is free is left by a helper that was killed, and its
process may be another one by now, so nothing is signalled, and the next call removes the record.
The helper here is the command's guard (`command_guard`), which outlives a killed helper.

POSIX only: on Windows no record is written, and `stop` finds none.
"""

import contextlib
import errno
import hashlib
import json
import os
import signal
import time
from collections.abc import Iterator
from typing import Literal

from .state_root import open_user_state_root

if os.name != "nt":
    import fcntl

type StopOutcome = Literal["stopped", "killed", "not_running"]

STOP_GRACE_SECONDS = 5
"""How long `stop` waits for a helper told to stop to end its command, before it kills both."""

_KILLED_HELPER_EXIT_SECONDS = 1
"""How long `stop` waits for a killed helper to exit, to remove its record."""

STOP_MAX_SECONDS = STOP_GRACE_SECONDS + _KILLED_HELPER_EXIT_SECONDS
"""The longest `stop` waits for a call to end, past which a caller may give up on it."""

_LOCK_CHECK_INTERVAL_SECONDS = 0.05

_LEFTOVER_TEMPORARY_SECONDS = 60.0
"""The age past which a temporary record file is left by a helper killed while writing it."""

_STATE_NAME = "running-calls"


@contextlib.contextmanager
def recorded(call_key: str | None, group: int) -> Iterator[None]:
    """Record the call `call_key`, run by this process in the process group `group`, for as long as
    the block runs.

    A record that cannot be written leaves the call unrecorded: it still runs, and a stop finds
    nothing to stop, as before records existed.
    """

    record = None
    if call_key is not None and os.name != "nt":
        with contextlib.suppress(OSError):
            record = _write_record(call_key, group)
    try:
        yield
    finally:
        if record is not None:
            _remove_record(*record)


def stop(call_key: str) -> StopOutcome:
    """Stop the recorded call `call_key` and its command, if it still runs.

    Tells its helper to stop with SIGCONT and SIGTERM, on which the helper stops the command's
    processes and exits; a helper still running after `STOP_GRACE_SECONDS` is killed with the
    command's process group. Never runs anything again. Raises `OSError` when the records cannot
    be read, and `ValueError` or `KeyError` when the call's record is malformed.
    """

    if os.name == "nt":
        return "not_running"
    directory = _open_directory()
    try:
        name = _record_name(call_key)
        try:
            descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=directory)
        except FileNotFoundError:
            return "not_running"
        try:
            if _helper_gone(descriptor):
                _unlink_if_same(directory, name, descriptor)
                return "not_running"
            helper, group = _read_record(descriptor)
            with contextlib.suppress(ProcessLookupError):
                os.kill(helper, signal.SIGCONT)
                os.kill(helper, signal.SIGTERM)
            if _wait_helper_gone(descriptor, STOP_GRACE_SECONDS):
                return "stopped"
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(group, signal.SIGKILL)
            # Checked again before each signal: once the helper is gone, its pid may be another
            # process's.
            if _helper_gone(descriptor):
                return "killed"
            with contextlib.suppress(ProcessLookupError):
                os.kill(helper, signal.SIGKILL)
            if _wait_helper_gone(descriptor, _KILLED_HELPER_EXIT_SECONDS):
                _unlink_if_same(directory, name, descriptor)
            return "killed"
        finally:
            os.close(descriptor)
    finally:
        os.close(directory)


def _write_record(call_key: str, group: int) -> tuple[int, int, str]:
    """Write and lock the record of `call_key`; return the open directory, record and name."""

    directory = _open_directory()
    try:
        _remove_leftovers(directory)
        name = _record_name(call_key)
        descriptor, temporary = _create_temporary(directory)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            os.write(
                descriptor,
                json.dumps({"helper": os.getpid(), "group": group}).encode("ascii"),
            )
            # Visible only once locked and complete: a stop never takes a starting call for one
            # whose helper is gone.
            os.replace(temporary, name, src_dir_fd=directory, dst_dir_fd=directory)
        except BaseException:
            os.close(descriptor)
            with contextlib.suppress(FileNotFoundError):
                os.unlink(temporary, dir_fd=directory)
            raise
    except BaseException:
        os.close(directory)
        raise
    return directory, descriptor, name


def _remove_record(directory: int, descriptor: int, name: str) -> None:
    try:
        _unlink_if_same(directory, name, descriptor)
    finally:
        os.close(descriptor)
        os.close(directory)


def _remove_leftovers(directory: int) -> None:
    """Remove the records and temporary files of helpers that were killed."""

    now = time.time()
    for name in os.listdir(directory):
        with contextlib.suppress(OSError):
            if name.endswith(".tmp"):
                status = os.stat(name, dir_fd=directory, follow_symlinks=False)
                if now - status.st_mtime > _LEFTOVER_TEMPORARY_SECONDS:
                    os.unlink(name, dir_fd=directory)
                continue
            descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=directory)
            try:
                if _helper_gone(descriptor):
                    _unlink_if_same(directory, name, descriptor)
            finally:
                os.close(descriptor)


def _unlink_if_same(directory: int, name: str, descriptor: int) -> None:
    # The name may hold a newer call's record by now, with the same key: that one stays.
    with contextlib.suppress(OSError):
        if (
            os.stat(name, dir_fd=directory, follow_symlinks=False).st_ino
            == os.fstat(descriptor).st_ino
        ):
            os.unlink(name, dir_fd=directory)


def _helper_gone(descriptor: int) -> bool:
    """Whether no helper holds the record any more. A shared lock: readers never block each
    other, so one reader is never taken for a helper by another."""

    try:
        fcntl.flock(descriptor, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    return True


def _wait_helper_gone(descriptor: int, seconds: float) -> bool:
    deadline = time.monotonic() + seconds
    while not _helper_gone(descriptor):
        if time.monotonic() >= deadline:
            return False
        time.sleep(_LOCK_CHECK_INTERVAL_SECONDS)
    return True


def _read_record(descriptor: int) -> tuple[int, int]:
    data = json.loads(os.pread(descriptor, 4096, 0))
    helper, group = data["helper"], data["group"]
    # 0, 1 and negative values would signal far more than the call's processes.
    if not (isinstance(helper, int) and isinstance(group, int) and helper > 1 and group > 1):
        raise ValueError("call record names no process of its own")
    return helper, group


def _record_name(call_key: str) -> str:
    # The machine's name too: a state folder shared over the network shows other machines'
    # records, and the process a record names exists only on the machine that wrote it.
    named = f"{os.uname().nodename}\0{call_key}"
    return f"{hashlib.sha256(named.encode('utf-8')).hexdigest()}.json"


def _create_temporary(directory: int) -> tuple[int, str]:
    for _ in range(100):
        name = f".{os.urandom(8).hex()}.tmp"
        try:
            return (
                os.open(
                    name,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                    0o600,
                    dir_fd=directory,
                ),
                name,
            )
        except FileExistsError:
            continue
    raise FileExistsError(errno.EEXIST, "could not create a call record")


def _open_directory() -> int:
    """Open the user's private directory of call records, creating it if needed."""

    _, descriptor, _ = open_user_state_root(_STATE_NAME)
    # Callers return before this on Windows, the only system with no descriptor.
    assert descriptor is not None
    return descriptor
