"""Atomic JSON-file persistence for one locally owned Runtime Session."""

import asyncio
import contextlib
import os
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import IO

from ....sandbox_helpers.state_root import replace_file
from ...capabilities.carried_catalog import share_tool_catalog
from ...session import runtime_state
from ...session.journal import SessionJournal
from ...session.state import RuntimeSessionState
from ...task_ownership import wait_for_owned_task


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
        await write_file_atomically(self._path, runtime_state.save_json(saved))

    def _load_sync(self) -> RuntimeSessionState | None:
        if not self._path.exists():
            return None
        return share_tool_catalog(runtime_state.load(self._path.read_bytes()))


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
        replace_file(temporary_path, path)
        temporary_path = None
    finally:
        if temporary_path is not None:
            with contextlib.suppress(OSError):
                os.unlink(temporary_path)


__all__ = [
    "InMemorySessionJournal",
    "JsonFileSessionJournal",
    "in_memory_journal",
    "replace_file_atomically",
    "replace_file_with",
    "write_file_atomically",
]
