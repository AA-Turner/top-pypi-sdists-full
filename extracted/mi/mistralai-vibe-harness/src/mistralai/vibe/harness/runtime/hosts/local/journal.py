"""Atomic JSON-file persistence for one locally owned Runtime Session."""

import asyncio
import os
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import IO

from pydantic import BaseModel, JsonValue, ValidationError

from ....core import checkpoint_requires_newer_reader, saved_versions_in, saved_versions_of_bytes
from ...capabilities.carried_catalog import share_tool_catalog
from ...model import saved_state_json, validate_saved_state
from ...session.journal import SessionJournal
from ...session.state import RuntimeSessionState
from ...task_ownership import wait_for_owned_task


class SavedByNewerBuildError(ValueError):
    """A newer build saved the Runtime State in a version this build does not read.

    Nothing is wrong with the saved Session: a build that reads that version opens it.
    """


def check_saved_versions(value: str | bytes) -> None:
    """Refuse a saved Runtime State that a newer build wrote, before any other field is read.

    Raises ``SavedByNewerBuildError`` when its ``state_version``, or the ``checkpoint_version``
    of the Core checkpoint it holds, is newer than this build reads, even when its other fields
    would not parse. Core reads ``value`` in bounded memory, wherever the versions sit; a value
    it cannot decide on (damaged, nested too deep, a number of more than 1,000 digits, a
    ``state_version`` it cannot tell from a float, or text rather than bytes) is read whole, so
    the memory bound holds for the values Core decides on. Any other value, older or damaged, is
    left to the full read, which refuses it as damaged.
    """
    if isinstance(value, bytes) and _decided(
        *saved_versions_of_bytes(value, _newest_read_state_version())
    ):
        return
    _check_saved_versions_whole(value)


def check_saved_versions_in(path: Path) -> None:
    """``check_saved_versions`` of the file at ``path``, which Core reads, never Python. Raises
    ``OSError`` when it cannot be read. A file found readable is not read again while it stays
    the same version of itself (one attach checks the same journal several times). Blocking."""
    stat = path.stat()
    newest = _newest_read_state_version()
    version = _journal_version(path, stat)
    changed = max(stat.st_mtime_ns, stat.st_ctime_ns)
    # On Windows the change time is the creation time, which a rewrite in place does not move.
    settled = (
        sys.platform != "win32" and stat.st_ino != 0 and time.time_ns() - changed >= _SETTLE_NS
    )
    if settled and _readable.get(version) == newest:
        return
    if not _decided(*saved_versions_in(path, newest)):
        _check_saved_versions_whole(path.read_bytes())
    # Remembered only if the file is still the version that was stat'ed before it was read.
    if settled and _journal_version(path, path.stat()) == version:
        with _readable_lock:
            _readable[version] = newest
            while len(_readable) > _READABLE_SIZE:
                _readable.pop(next(iter(_readable)))


def _journal_version(path: Path, stat: os.stat_result) -> tuple[str, int, int, int, int, int]:
    return (
        str(path),
        stat.st_dev,
        stat.st_ino,
        stat.st_size,
        stat.st_mtime_ns,
        stat.st_ctime_ns,
    )


_SETTLE_NS = 2_000_000_000
_READABLE_SIZE = 8
_readable: dict[tuple[str, int, int, int, int, int], int] = {}
_readable_lock = threading.Lock()


def _decided(status: str, version: int) -> bool:
    """Whether Core decided on the value, raising when it found a newer version. A tag this build
    does not know is not a decision: the value is read whole."""
    if status == "newer_state":
        raise SavedByNewerBuildError(
            f"the Runtime State is version {version}; this build reads versions up "
            f"to {_newest_read_state_version()}"
        )
    if status == "newer_checkpoint":
        raise SavedByNewerBuildError(
            f"the Core checkpoint is version {version}, newer than this build reads"
        )
    return status == "not_newer"


def _check_saved_versions_whole(value: str | bytes) -> None:
    """The check of a value read whole, for what Core does not decide on."""
    try:
        saved = _SavedVersions.model_validate_json(value)
    except ValidationError:
        return
    newest_state_version = _newest_read_state_version()
    if isinstance(saved.state_version, int) and saved.state_version > newest_state_version:
        raise SavedByNewerBuildError(
            f"the Runtime State is version {saved.state_version}; this build reads versions up "
            f"to {newest_state_version}"
        )
    if not isinstance(saved.core_checkpoint, str):
        return
    checkpoint_version = checkpoint_requires_newer_reader(saved.core_checkpoint)
    if checkpoint_version is not None:
        raise SavedByNewerBuildError(
            f"the Core checkpoint is version {checkpoint_version}, newer than this build reads"
        )


def _newest_read_state_version() -> int:
    """The newest ``state_version`` of a saved Runtime State that this build reads."""
    return RuntimeSessionState.model_fields["state_version"].default


class _SavedVersions(BaseModel):
    """The version fields of a saved Runtime State, each read whatever its type."""

    state_version: JsonValue = None
    core_checkpoint: JsonValue = None


class InMemorySessionJournal(SessionJournal):
    """Copy committed Runtime state for tests and process-local Sessions."""

    def __init__(self, state: RuntimeSessionState | None = None) -> None:
        self._state = state.copy_for_commit() if state is not None else None
        self._next_failure: Exception | None = None

    async def load(self) -> RuntimeSessionState | None:
        return self._state.copy_for_commit() if self._state is not None else None

    async def save(self, state: RuntimeSessionState) -> None:
        if self._next_failure is not None:
            failure = self._next_failure
            self._next_failure = None
            raise failure
        self._state = state.copy_for_commit()

    def fail_next_save(self, failure: Exception) -> None:
        self._next_failure = failure

    def reset(self) -> None:
        self._state = None
        self._next_failure = None


def in_memory_journal(_session_id: str) -> SessionJournal:
    """Keep each Session's state in this process only; it is lost when the process stops."""
    return InMemorySessionJournal()


class JsonFileSessionJournal(SessionJournal):
    """Replace one complete Runtime checkpoint only after its bytes reach disk."""

    def __init__(self, path: Path) -> None:
        self._path = path

    @classmethod
    def in_directory(cls, directory: Path | str) -> Callable[[str], "JsonFileSessionJournal"]:
        """Return a journal factory that keeps each Session in ``directory/<session id>/``."""
        root = Path(directory)

        def journal(session_id: str) -> JsonFileSessionJournal:
            # The Session id names a directory, so it must not leave ``root``.
            if session_id in {"", ".", ".."} or Path(session_id).name != session_id:
                raise ValueError(f"Session id {session_id!r} cannot name a journal directory")
            return cls(root / session_id / "session.json")

        return journal

    @property
    def path(self) -> Path:
        return self._path

    async def load(self) -> RuntimeSessionState | None:
        return await asyncio.to_thread(self._load_sync)

    async def save(self, state: RuntimeSessionState) -> None:
        saved = state.without_model_input()
        await write_file_atomically(self._path, saved_state_json(saved))

    def _load_sync(self) -> RuntimeSessionState | None:
        if not self._path.exists():
            return None
        value = self._path.read_bytes()
        check_saved_versions(value)
        # Another build may have saved it: keep what this build does not know (ADR 0050).
        return share_tool_catalog(validate_saved_state(RuntimeSessionState, value))


async def write_file_atomically(path: Path, value: str | bytes) -> None:
    """``replace_file_atomically`` in a thread, which returns, even when cancelled, only once
    the thread is done.

    A cancellation does not stop the thread: returning earlier would let the file change after
    its owner closed, or delete its folder while the thread still writes into it.
    """
    write = asyncio.create_task(asyncio.to_thread(replace_file_atomically, path, value))
    _, cancellation = await wait_for_owned_task(write, failure_note="Writing the file also failed")
    if cancellation is not None:
        raise cancellation


def replace_file_atomically(path: Path, value: str | bytes, *, fsync: bool = True) -> None:
    """Replace ``path`` with ``value``, fsyncing before replace when ``fsync`` holds."""
    data = value if isinstance(value, bytes) else value.encode()
    replace_file_with(path, lambda handle: handle.write(data), fsync=fsync)


def replace_file_with(
    path: Path, write: Callable[[IO[bytes]], object], *, fsync: bool = True
) -> None:
    """Replace ``path`` with what ``write`` writes to a temporary file beside it, fsyncing before
    the replace when ``fsync`` holds. A failed write leaves ``path`` as it was."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=path.parent, prefix=f".{path.name}.", delete=False
        ) as handle:
            temporary_path = handle.name
            write(handle)
            if fsync:
                handle.flush()
                os.fsync(handle.fileno())
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and os.path.exists(temporary_path):
            os.unlink(temporary_path)


__all__ = [
    "InMemorySessionJournal",
    "JsonFileSessionJournal",
    "SavedByNewerBuildError",
    "check_saved_versions",
    "check_saved_versions_in",
    "in_memory_journal",
    "replace_file_atomically",
    "replace_file_with",
    "write_file_atomically",
]
