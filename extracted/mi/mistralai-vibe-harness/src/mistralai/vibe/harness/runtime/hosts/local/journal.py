"""Atomic JSON-file persistence for one locally owned Runtime Session."""

import asyncio
import os
import tempfile
from collections.abc import Callable
from pathlib import Path

from ...model import validate_saved_state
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
        await write_file_atomically(self._path, saved.model_dump_json())

    def _load_sync(self) -> RuntimeSessionState | None:
        if not self._path.exists():
            return None
        # An older SDK may have saved it: ignore what this build no longer has.
        return validate_saved_state(RuntimeSessionState, self._path.read_text(encoding="utf-8"))


async def write_file_atomically(path: Path, value: str) -> None:
    """``replace_file_atomically`` in a thread, which returns, even when cancelled, only once
    the thread is done.

    A cancellation does not stop the thread: returning earlier would let the file change after
    its owner closed, or delete its folder while the thread still writes into it.
    """
    write = asyncio.create_task(asyncio.to_thread(replace_file_atomically, path, value))
    _, cancellation = await wait_for_owned_task(write, failure_note="Writing the file also failed")
    if cancellation is not None:
        raise cancellation


def replace_file_atomically(path: Path, value: str, *, fsync: bool = True) -> None:
    """Replace ``path`` with ``value``, fsyncing before replace when ``fsync`` holds."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            delete=False,
        ) as handle:
            temporary_path = handle.name
            handle.write(value)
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
    "in_memory_journal",
    "replace_file_atomically",
    "write_file_atomically",
]
