"""The public read model and the writer lock kept beside a Session's JSON-file journal."""

import asyncio
import contextlib
import errno
import json
import os
import shutil
import sys
import time
from collections.abc import Collection
from pathlib import Path
from typing import Protocol

from pydantic import ConfigDict, Field

from ...runtime.agents.control_plane import (
    SESSION_IN_USE,
    SESSION_UNREADABLE,
    STORE_REQUIRES_NEWER_READER,
    SessionControlPlaneError,
)
from ...runtime.hosts.local.journal import (
    SavedByNewerBuildError,
    check_saved_versions,
    replace_file_atomically,
)
from ...runtime.logging import get_logger
from ...runtime.model import saved_state_json, validate_saved_state
from ...runtime.session.definition import SessionDefinition
from ...runtime.session.fork import ForkReceipt
from ...runtime.task_ownership import wait_for_owned_task
from .cold_history import ColdHistory, load_resident_snapshot
from .models.base import SessionModel
from .models.configuration import AgentConfig
from .models.history import MessageHistoryEntry
from .models.state import Session, SessionState
from .procedures.session import MessageSendResponse, SessionStartParams

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl

logger = get_logger(__name__)


class LocalMessageReceipt(SessionModel):
    """A `message/send` result, returned to any retry under its key, whatever its content.

    A used key compares nothing (ADR 0049).
    """

    model_config = ConfigDict(frozen=True)

    response: MessageSendResponse


# The idempotency keys a Session keeps answers for. A client retries a request soon after it was
# lost, so the latest keys are enough, and the saved read model stays bounded.
_RECEIPT_RETENTION = 256
_INTERRUPTED_TURN_RETENTION = 32
# Each rewind receipt holds a whole user message, attachments included, in a record saved on
# every change: rewinds are rare, and a client retries one at once.
_REWIND_RECEIPT_RETENTION = 16
# A client retries a fork at once, and each one creates a Session: few keys are enough.
_FORK_RECEIPT_RETENTION = 16


class LocalSessionReceipts(SessionModel):
    """The latest idempotency keys a Session answered, oldest first, within a budget.

    Kept with the Session's record, so a retry after the worker reloads, or after a restart
    once saved, gets the first answer instead of running again.
    """

    # The answer to each `message/send` key. A `turn/start` key needs none: the Runtime's command
    # receipts return its first Turn.
    messages: dict[str, LocalMessageReceipt] = Field(default_factory=dict)
    # The latest Turns this host interrupted, so a retried interrupt stays accepted after the
    # Turn ends, as a served session replays its accepted command.
    interrupted_turn_ids: list[str] = Field(default_factory=list)
    # The user message each `branching/rewind` key removed. Older saves have none. A receipt is
    # kept before its rewind commits; `committed_rewinds` holds the keys known to have committed.
    rewinds: dict[str, MessageHistoryEntry] = Field(default_factory=dict)
    committed_rewinds: list[str] = Field(default_factory=list, exclude_if=lambda keys: not keys)
    # How far the fork each `app_server/session/fork` key of this source got. Older saves have none.
    forks: dict[str, ForkReceipt] = Field(default_factory=dict, exclude_if=lambda forks: not forks)

    def keep_message(self, key: str, receipt: LocalMessageReceipt) -> None:
        self.messages.pop(key, None)
        self.messages[key] = receipt
        _drop_oldest(self.messages, _RECEIPT_RETENTION)

    def keep_rewind(self, key: str, entry: MessageHistoryEntry) -> None:
        self.rewinds.pop(key, None)
        self.rewinds[key] = entry
        _drop_oldest(self.rewinds, _REWIND_RECEIPT_RETENTION)
        self.committed_rewinds = [kept for kept in self.committed_rewinds if kept in self.rewinds]

    def commit_rewinds_from(self, entry_id: str, among: Collection[str]) -> None:
        """Mark committed the receipt, among the keys of running rewinds, of the rewind to
        `entry_id` whose events are being saved.

        A later rewind removes this one's `rollback` checkpoint from the history, so the mark,
        saved with the events, is what tells a repeat that the rewind happened. Another key's
        receipt for the same message names a rewind that did not commit: it stays unmarked.
        """
        for key in among:
            entry = self.rewinds.get(key)
            if entry is not None and entry.id == entry_id:
                self.commit_rewind(key)

    def commit_rewind(self, key: str) -> None:
        if key in self.rewinds and key not in self.committed_rewinds:
            self.committed_rewinds.append(key)

    def forget_rewind(self, key: str) -> bool:
        if key in self.committed_rewinds:
            self.committed_rewinds.remove(key)
        return self.rewinds.pop(key, None) is not None

    def keep_fork(self, key: str, receipt: ForkReceipt) -> None:
        """Record the step the key's fork reached; a later step keeps the key's place."""
        if key not in self.forks:
            self.forks[key] = receipt
            _drop_oldest(self.forks, _FORK_RECEIPT_RETENTION)
            return
        self.forks[key] = receipt

    def keep_interrupted_turn(self, turn_id: str) -> None:
        self.interrupted_turn_ids.append(turn_id)
        del self.interrupted_turn_ids[:-_INTERRUPTED_TURN_RETENTION]


def _drop_oldest[ValueT](entries: dict[str, ValueT], retention: int) -> None:
    """Drop the oldest keys of an insertion-ordered dict beyond ``retention``."""
    for key in list(entries)[: max(0, len(entries) - retention)]:
        del entries[key]


class SavedChildLineage(SessionModel):
    """Where a saved child Session sits in its tree, so that its root's reopen restores it.

    The fields are those of the child's ``LocalSessionRecord``.
    """

    root_session_id: str
    parent_session_id: str
    name: str
    config_name: str | None = None
    agent_path: str
    operation_id: str
    initial_command_id: str


class LocalSessionSnapshot(SessionModel):
    """What a new process needs to serve and reopen a Session that another process saved."""

    session_id: str
    # Set for a child Session, which reopens only with its root.
    lineage: SavedChildLineage | None = None
    # The definition as the application assembled it at start, before a binding added its
    # sandbox. A reopen rebuilds the Session from it, with ``agent_config`` as its configuration.
    definition: SessionDefinition
    state: SessionState
    agent_config: AgentConfig
    start_params: SessionStartParams
    # The Runtime can publish a saved batch again after it restores, so the reopened record
    # must still know which batches it already folded.
    accepted_batch_ids: list[str]
    # The events the Session numbered, streaming deltas included; a reopen numbers new events
    # after them.
    event_count: int
    # The answers to retried requests, so a retry after a restart is answered again instead of
    # run twice. Older saves have none.
    receipts: LocalSessionReceipts = Field(default_factory=LocalSessionReceipts)


class LocalSessionSummary(SessionModel):
    """Lightweight listing metadata kept beside ``<stem>.record.json``."""

    session_id: str
    session: Session
    has_children: bool | None = Field(
        default=None, exclude_if=lambda has_children: has_children is None
    )
    snapshot_size: int
    snapshot_ino: int
    snapshot_mtime_ns: int
    snapshot_ctime_ns: int


class LocalSessionLock(Protocol):
    """One process's exclusive right to write a saved Session.

    ``acquire`` returns ``False`` when another process holds the Session; ``release`` follows
    each successful ``acquire``. Both run on the event loop and must not block; only the default
    ``FileSessionLock`` takes its file in a worker thread. The lock should
    be freed when its process ends, so a crashed process does not keep the Session.
    """

    def acquire(self) -> bool: ...

    def release(self) -> None: ...


# How many times a lock tries a lock file that is removed or replaced under it.
_LOCK_ATTEMPTS = 100


class FileSessionLock:
    """The default lock: an exclusive lock on ``<journal stem>.lock`` beside the journal.

    A ``flock`` on POSIX; on Windows, a lock on the file's first byte, as Windows locks byte
    ranges. The operating system releases it when the process ends, also after ``kill -9``.
    Windows cannot remove a file a process holds open, so there a removal of the Session's files
    leaves the lock file; the next lock reuses it.
    """

    def __init__(self, journal_path: Path) -> None:
        self._path = journal_path.with_name(f"{journal_path.stem}.lock")
        self._descriptor: int | None = None

    @property
    def path(self) -> Path:
        return self._path

    def acquire(self) -> bool:
        for attempt in range(_LOCK_ATTEMPTS):
            self._path.parent.mkdir(parents=True, exist_ok=True)
            try:
                descriptor = os.open(self._path, os.O_RDWR | os.O_CREAT, 0o600)
            except FileNotFoundError:
                # The holder of a Session it never saved removed the folder in between. A lock
                # path that never opens, such as a link to a missing folder, ends the retries.
                if attempt + 1 == _LOCK_ATTEMPTS:
                    raise
                continue
            try:
                _lock_file(descriptor)
            except BlockingIOError:
                os.close(descriptor)
                return False
            except BaseException:
                os.close(descriptor)
                raise
            try:
                locked = _locks_the_path(descriptor, self._path)
            except BaseException:
                _unlock_and_close(descriptor)
                raise
            if locked:
                self._descriptor = descriptor
                return True
            # The holder removed the lock file of a Session it never saved before letting go:
            # this lock is on a file no other opener finds. Lock the path again.
            _unlock_and_close(descriptor)
        raise OSError(f"The lock file {self._path} was replaced on each of {_LOCK_ATTEMPTS} tries")

    def release(self) -> None:
        descriptor, self._descriptor = self._descriptor, None
        if descriptor is not None:
            _unlock_and_close(descriptor)


# The errors Windows gives a lock on a byte another handle locked.
_WINDOWS_LOCK_CONTENTION = frozenset({errno.EACCES, errno.EAGAIN, errno.EDEADLK})


def _lock_file(descriptor: int) -> None:
    """Lock the file without waiting; raise ``BlockingIOError`` when another holder has it."""
    if sys.platform == "win32":
        # The first byte, past the end of the empty file, which Windows locks all the same. The
        # lock starts at the descriptor's position.
        os.lseek(descriptor, 0, os.SEEK_SET)
        try:
            msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
        except OSError as error:
            if error.errno not in _WINDOWS_LOCK_CONTENTION:
                raise
            raise BlockingIOError(error.errno, str(error)) from error
        return
    fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _unlock_and_close(descriptor: int) -> None:
    """Let go of the lock and close the descriptor.

    Closing releases a ``flock``. Windows asks to unlock a byte range before closing, as it may
    release a lock left on a closed handle only later; the close runs also when the unlock fails.
    """
    if sys.platform == "win32":
        try:
            os.lseek(descriptor, 0, os.SEEK_SET)
            msvcrt.locking(descriptor, msvcrt.LK_UNLCK, 1)
        finally:
            os.close(descriptor)
        return
    os.close(descriptor)


class LocalSessionFiles:
    """Save the read model and hold the one-writer lock of one Session.

    The read model is ``<stem>.record.json`` beside the journal, accompanied by a derived
    ``<stem>.summary.json`` listing sidecar. The lock is a ``FileSessionLock`` unless the
    application supplies its own.
    """

    def __init__(
        self,
        journal_path: Path,
        *,
        session_lock: LocalSessionLock | None = None,
        resident_history_bytes: int | None = None,
    ) -> None:
        self._session_lock = session_lock or FileSessionLock(journal_path)
        self._resident_history_bytes = resident_history_bytes
        # The history entries the lock's read left in the read model's file, until the record
        # takes them (``take_cold``); see ``cold_history``.
        self._cold: ColdHistory | None = None
        self._locked = False
        self._journal_path = journal_path
        self._snapshot_path = _snapshot_path(journal_path)
        self._summary_path = _summary_path(journal_path)
        self._has_children: bool | None = None
        self._last_summary_key: tuple[str, Session, bool | None] | None = None
        self._old_crash_marker_removed = False

    def set_has_children(self, has_children: bool) -> None:
        self._has_children = has_children

    def take_cold(self) -> ColdHistory | None:
        """The history entries ``lock`` left in the read model's file, for its record to keep."""
        cold, self._cold = self._cold, None
        return cold

    async def save(
        self, snapshot: LocalSessionSnapshot, *, cold: ColdHistory | None = None
    ) -> None:
        """Save ``snapshot``, whose history follows ``cold``'s entries when given."""
        summary_key = (
            snapshot.session_id,
            snapshot.state.session,
            self._has_children,
        )
        # Skip mid-turn summary rewrites when metadata did not change; idle saves always refresh
        # the sidecar so its snapshot fingerprint stays current for cold listings.
        write_summary = (
            summary_key != self._last_summary_key or snapshot.state.active_turn_id is None
        )
        snapshot_json = saved_state_json(snapshot)
        write = asyncio.create_task(
            asyncio.to_thread(
                self._save_sync,
                snapshot_json,
                summary_key if write_summary else None,
                cold,
            )
        )
        summary_written, cancellation = await wait_for_owned_task(
            write, failure_note="Writing the Session files also failed"
        )
        if cancellation is not None:
            raise cancellation
        if write_summary and summary_written:
            self._last_summary_key = summary_key

    def _save_sync(
        self,
        snapshot_json: bytes,
        summary_key: tuple[str, Session, bool | None] | None,
        cold: ColdHistory | None = None,
    ) -> bool:
        if not self._old_crash_marker_removed:
            self._old_crash_marker_removed = True
            # Before this build's state is saved: an earlier version that opens the folder later
            # would read the marker as a crash and cancel a Turn this build left running. Not at
            # the open, so an open refused before it saves keeps the folder as it was.
            _remove_old_crash_marker(self._journal_path)
        if cold is not None:
            cold.save_with(self._snapshot_path, snapshot_json)
        else:
            replace_file_atomically(self._snapshot_path, snapshot_json)
        if summary_key is None:
            return False
        session_id, session, has_children = summary_key
        try:
            snapshot_stat = self._snapshot_path.stat()
            summary = LocalSessionSummary(
                session_id=session_id,
                session=session,
                has_children=has_children,
                snapshot_size=snapshot_stat.st_size,
                snapshot_ino=snapshot_stat.st_ino,
                snapshot_mtime_ns=snapshot_stat.st_mtime_ns,
                snapshot_ctime_ns=snapshot_stat.st_ctime_ns,
            )
            replace_file_atomically(self._summary_path, summary.model_dump_json(), fsync=False)
        except OSError as error:
            # Derived sidecar only: ``session.record.json`` is already durable and readers fall
            # back to it whenever the summary is missing or stale.
            logger.warning(
                "local_session_summary_not_saved",
                session_id=session_id,
                path=str(self._summary_path),
                error=str(error),
            )
            return False
        return True

    async def lock(self, session_id: str) -> LocalSessionSnapshot | None:
        """Take the writer lock, or refuse a Session another process holds.

        Removes the temporary files of saves a killed holder left unfinished, and a delete's plan
        left beside no journal. Returns the saved read model, or ``None`` when none is saved.
        Raises the ``OSError`` of a plan that cannot be removed, once the lock is let go, so no
        new Session starts beside it.
        """
        # The application's lock may need this thread; the file work runs in a worker thread.
        if not await self._acquire():
            raise SessionControlPlaneError(
                SESSION_IN_USE, f"Local Session {session_id!r} is open in another process"
            )
        self._locked = True
        opening = asyncio.ensure_future(asyncio.to_thread(self._open_locked, session_id))
        try:
            return await asyncio.shield(opening)
        except BaseException:
            # A cancelled caller lets go only once the thread is done with the files, so it
            # never cleans up after the next holder.
            await asyncio.gather(opening, return_exceptions=True)
            self.unlock()
            raise

    async def _acquire(self) -> bool:
        """Take the writer lock: the default lock's file in a worker thread, so opening it never
        stalls the event loop's other Sessions.
        """
        if not isinstance(self._session_lock, FileSessionLock):
            return self._session_lock.acquire()
        acquiring = asyncio.create_task(asyncio.to_thread(self._session_lock.acquire))
        acquired, cancellation = await wait_for_owned_task(
            acquiring, failure_note="Taking the Session lock failed"
        )
        if cancellation is not None:
            # A cancelled caller lets go of a lock the thread took after all.
            if acquired:
                self._session_lock.release()
            raise cancellation
        return acquired

    def _open_locked(self, session_id: str) -> LocalSessionSnapshot | None:
        refuse_saved_by_newer_build(self._journal_path, session_id)
        self._last_summary_key = None
        self._old_crash_marker_removed = False
        self._remove_unfinished_saves()
        if not self._journal_path.exists():
            # Left by a delete cut off after it removed the journal: it names the subagents of
            # a Session that is gone. Raised, not ignored: a Session opened beside it would
            # list them when it is deleted.
            _delete_plan_path(self._journal_path).unlink(missing_ok=True)
        snapshot, self._cold = _load_resident(
            self._snapshot_path, session_id, self._resident_history_bytes
        )
        return snapshot

    def hold(self, session_id: str) -> None:
        """Take the writer lock without opening the Session: no file is read, written or removed.

        For a holder that removes the Session's files, so a refusal of another Session's lock
        meanwhile changes nothing. Refuses a Session another process holds.
        """
        if not self._session_lock.acquire():
            raise SessionControlPlaneError(
                SESSION_IN_USE, f"Local Session {session_id!r} is open in another process"
            )
        self._locked = True

    async def discard_unsaved_start(self) -> None:
        """Remove what an earlier start of this Session left when it saved no read model: the
        journal, a delete's plan, the uploaded files and an earlier version's crash marker. The
        lock stays.

        Only for a start that knows the earlier one was its own, such as a fork whose key
        reserved its ID, or a child whose ID its parent's spawn derived. The caller holds the
        lock. A folder with a read model, even another Session's, as in a copied folder, is
        left as it is.
        """
        removing = asyncio.ensure_future(asyncio.to_thread(self._discard_unsaved_start))
        try:
            await asyncio.shield(removing)
        except BaseException:
            # A cancelled caller lets go only once the thread is done with the files, so it
            # never removes the next holder's journal.
            await asyncio.gather(removing, return_exceptions=True)
            raise

    def _discard_unsaved_start(self) -> None:
        if self._snapshot_path.exists():
            return
        uploads = self._journal_path.with_name(f"{self._journal_path.stem}.files")
        if uploads.is_symlink():
            uploads.unlink()
        elif uploads.is_dir():
            shutil.rmtree(uploads)
        self._summary_path.unlink(missing_ok=True)
        _delete_plan_path(self._journal_path).unlink(missing_ok=True)
        _remove_old_crash_marker(self._journal_path)
        self._journal_path.unlink(missing_ok=True)

    def unlock(self) -> None:
        locked, self._locked = self._locked, False
        if not locked:
            return
        self._session_lock.release()

    def discard_unsaved(self, session_id: str) -> None:
        """Let go of a Session that was never saved, and remove what holding it left: the lock
        file of the default lock, an earlier version's crash marker, any orphan summary
        sidecar, and the folder once it is empty and named after ``session_id``.

        A Session whose journal or read model exists is only let go.
        """
        if not self._locked or self._journal_path.exists() or self._snapshot_path.exists():
            self.unlock()
            return
        # Removed while the lock is held, so no other process opens the Session in between; one
        # that waited on the removed lock file finds it gone and locks the path again.
        _remove_old_crash_marker(self._journal_path)
        left = [self._summary_path]
        if isinstance(self._session_lock, FileSessionLock):
            left.append(self._session_lock.path)
        try:
            for path in left:
                path.unlink(missing_ok=True)
        except OSError:
            # A file that cannot be removed holds no Session, as no journal is saved.
            pass
        self._locked = False
        self._session_lock.release()
        folder = self._journal_path.parent
        if folder.name != session_id:
            # A folder that Sessions share stays, also when it is empty.
            return
        with contextlib.suppress(OSError):
            # Fails while another opener's files share the folder.
            folder.rmdir()

    def _remove_unfinished_saves(self) -> None:
        """Remove temporary files that a killed process left from this Session's saves.

        Only the lock holder saves, so none belongs to a save in progress. Other Sessions'
        files in the same folder are left alone.
        """
        for saved in (
            self._journal_path,
            self._snapshot_path,
            self._summary_path,
            _delete_plan_path(self._journal_path),
        ):
            for path in saved.parent.glob(f".{saved.name}.*"):
                with contextlib.suppress(OSError):
                    path.unlink()


async def load_saved_snapshot(journal_path: Path, session_id: str) -> LocalSessionSnapshot | None:
    """Read the read model saved beside ``journal_path``, without taking its lock."""
    return await asyncio.to_thread(load_snapshot, journal_path, session_id)


def _locks_the_path(descriptor: int, path: Path) -> bool:
    """Whether the open file ``descriptor`` is still the file at ``path``."""
    try:
        at_path = path.stat()
    except FileNotFoundError:
        return False
    locked = os.fstat(descriptor)
    return (locked.st_dev, locked.st_ino) == (at_path.st_dev, at_path.st_ino)


def _snapshot_path(journal_path: Path) -> Path:
    return journal_path.with_name(f"{journal_path.stem}.record.json")


def _summary_path(journal_path: Path) -> Path:
    return journal_path.with_name(f"{journal_path.stem}.summary.json")


def write_delete_plan(journal_path: Path, tree: list[str]) -> None:
    """Save the Sessions a delete of the root at ``journal_path`` removes, before it removes any.

    A delete cut off after a subagent's journal is gone can then still list that subagent's own
    subagents. ``remove_saved_files`` removes the plan just after the root's journal.

    Blocking: call it from a worker thread.
    """
    replace_file_atomically(_delete_plan_path(journal_path), json.dumps(tree))


def read_delete_plan(journal_path: Path) -> list[str] | None:
    """The Sessions an earlier delete of this root planned to remove, or ``None``. Blocking."""
    try:
        plan = json.loads(_delete_plan_path(journal_path).read_text())
    except (FileNotFoundError, ValueError):
        return None
    if not isinstance(plan, list) or not all(isinstance(item, str) for item in plan):
        return None
    return plan


def _delete_plan_path(journal_path: Path) -> Path:
    return journal_path.with_name(f"{journal_path.stem}.deleting.json")


def _old_crash_marker_path(journal_path: Path) -> Path:
    # Earlier versions kept ``<stem>.open`` while a process held the Session, to end the Turn a
    # crash cut off. No longer read: the first save after an open, a delete or a discard
    # removes it.
    # TODO(old-crash-marker): remove this function and its calls in the release after Vibe's
    # target runtime leaves experimental: by then only folders no build since this change
    # saved to still hold one.
    return journal_path.with_name(f"{journal_path.stem}.open")


def _remove_old_crash_marker(journal_path: Path) -> None:
    marker = _old_crash_marker_path(journal_path)
    try:
        marker.unlink(missing_ok=True)
    except OSError as error:
        # A marker left behind only makes an earlier version end a Turn as cancelled; it must
        # not fail the save, discard or delete that removes it.
        logger.warning(
            "local_session_old_crash_marker_not_removed", path=str(marker), error=str(error)
        )


def remove_saved_files(journal_path: Path, session_id: str) -> None:
    """Remove every file saved for one Session beside ``journal_path``, then its own folder.

    That is the listing summary sidecar, the read model, an earlier version's crash marker, the
    uploaded files a host keeps in ``<stem>.files``, the temporary files of unfinished saves,
    the journal, a delete's plan and the lock file.
    The journal goes last but for the lock file, so a removal cut off by an error before it
    leaves the Session saved, and another removal finishes it. Once the journal is gone, the
    Session is: a lock file or folder left behind is logged, not raised. The folder goes only
    when it is named after the Session and holds nothing else. A Session folder that is a link
    goes as a link, and nothing it points to is touched but the plan a delete wrote there. The
    caller holds the Session's lock, where it has one.

    Blocking: call it from a worker thread.
    """
    folder = journal_path.parent
    if folder.name == session_id and folder.is_symlink():
        _delete_plan_path(journal_path).unlink(missing_ok=True)
        folder.unlink()
        return
    uploads = journal_path.with_name(f"{journal_path.stem}.files")
    # A link is removed, not followed: ``rmtree`` refuses one, which would fail every retry.
    if uploads.is_symlink():
        uploads.unlink()
    elif uploads.is_dir():
        shutil.rmtree(uploads)
    snapshot_path = _snapshot_path(journal_path)
    summary_path = _summary_path(journal_path)
    for saved in (journal_path, snapshot_path, summary_path, _delete_plan_path(journal_path)):
        for unfinished in saved.parent.glob(f".{saved.name}.*"):
            unfinished.unlink(missing_ok=True)
    summary_path.unlink(missing_ok=True)
    snapshot_path.unlink(missing_ok=True)
    _remove_old_crash_marker(journal_path)
    journal_path.unlink(missing_ok=True)
    try:
        _delete_plan_path(journal_path).unlink(missing_ok=True)
        journal_path.with_name(f"{journal_path.stem}.lock").unlink(missing_ok=True)
        if folder.name == session_id and folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    except OSError as error:
        logger.warning(
            "local_session_files_left_after_delete",
            session_id=session_id,
            folder=str(folder),
            error=str(error),
        )


type SnapshotVersion = tuple[int, int, int, int]

# How long after a change a read model file's version may still be shared by a newer save.
_SNAPSHOT_SETTLE_NS = 2_000_000_000


def saved_snapshot_stat(journal_path: Path) -> os.stat_result | None:
    """Stat the read model beside ``journal_path``, or ``None`` when absent/inaccessible."""
    try:
        return _snapshot_path(journal_path).stat()
    except OSError:
        return None


def snapshot_version_from_stat(stat: os.stat_result) -> SnapshotVersion | None:
    """Derive a cacheable version from ``stat``, or ``None`` during the settle window.

    A save replaces the file, so its inode, times or size change. A file changed in the last
    two seconds has no version: on a coarse-clock filesystem, a newer save may look the same.
    """
    if time.time_ns() - stat.st_mtime_ns < _SNAPSHOT_SETTLE_NS:
        return None
    return (stat.st_ino, stat.st_ctime_ns, stat.st_mtime_ns, stat.st_size)


def load_fresh_summary(
    journal_path: Path, session_id: str, snapshot_stat: os.stat_result
) -> LocalSessionSummary | None:
    """Read ``<stem>.summary.json`` if it still matches ``snapshot_stat``, else ``None``.

    Blocking: call it from a worker thread.
    """
    summary_path = _summary_path(journal_path)
    try:
        summary = validate_saved_state(LocalSessionSummary, summary_path.read_bytes())
    except (OSError, ValueError):
        return None
    if summary.session_id != session_id:
        return None
    if summary.snapshot_size != snapshot_stat.st_size:
        return None
    if snapshot_stat.st_ino != 0 and summary.snapshot_ino != snapshot_stat.st_ino:
        return None
    if snapshot_stat.st_mtime_ns != summary.snapshot_mtime_ns:
        return None
    if snapshot_stat.st_ctime_ns != summary.snapshot_ctime_ns:
        return None
    return summary


def refuse_saved_by_newer_build(journal_path: Path, session_id: str) -> None:
    """Refuse the Session whose journal at ``journal_path`` a newer build saved in a version this
    build does not read, before any other saved field is read.

    A journal that cannot be read is left to the full read, which refuses it as before.
    Blocking: call it from a worker thread.
    """
    try:
        saved = journal_path.read_bytes()
    except OSError:
        return
    try:
        check_saved_versions(saved)
    except SavedByNewerBuildError as error:
        raise saved_by_newer_build(session_id) from error


def saved_by_newer_build(session_id: str) -> SessionControlPlaneError:
    """The refusal of a saved Session that a newer build saved.

    Raise it from the ``SavedByNewerBuildError`` that names the versions: the message only tells
    the user what to do.
    """
    return SessionControlPlaneError(
        STORE_REQUIRES_NEWER_READER,
        f"The saved local Session {session_id!r} was saved by a newer version: update to open it",
    )


def load_snapshot(journal_path: Path, session_id: str) -> LocalSessionSnapshot | None:
    """Read the read model saved beside ``journal_path``, without taking its lock.

    Blocking: call it from a worker thread.
    """
    return _load_snapshot(_snapshot_path(journal_path), session_id)


async def load_saved_resident_snapshot(
    journal_path: Path, session_id: str, resident_history_bytes: int
) -> tuple[LocalSessionSnapshot | None, ColdHistory | None]:
    """``load_saved_snapshot`` with only the newest history entries within
    ``resident_history_bytes``, and the entries it left in the file, if any."""
    return await asyncio.to_thread(
        _load_resident, _snapshot_path(journal_path), session_id, resident_history_bytes
    )


def _load_resident(
    path: Path, session_id: str, resident_history_bytes: int | None
) -> tuple[LocalSessionSnapshot | None, ColdHistory | None]:
    if resident_history_bytes is None or not path.exists():
        return _load_snapshot(path, session_id), None
    try:
        loaded = load_resident_snapshot(LocalSessionSnapshot, path, resident_history_bytes)
    except (OSError, ValueError) as error:
        raise SessionControlPlaneError(
            SESSION_UNREADABLE, f"The saved local Session {session_id!r} cannot be read"
        ) from error
    if loaded is None:
        return _load_snapshot(path, session_id), None
    snapshot, cold = loaded
    # A copied Session folder holds its source's read model, which is not this Session.
    return (snapshot, cold) if snapshot.session_id == session_id else (None, None)


def _load_snapshot(path: Path, session_id: str) -> LocalSessionSnapshot | None:
    """The read model of ``session_id``; ``None`` when none is saved, or it is another's."""
    if not path.exists():
        return None
    try:
        # Another build may have saved it: keep what this build does not know (ADR 0050).
        snapshot = validate_saved_state(LocalSessionSnapshot, path.read_bytes())
    except ValueError as error:
        raise SessionControlPlaneError(
            SESSION_UNREADABLE, f"The saved local Session {session_id!r} cannot be read"
        ) from error
    # A copied Session folder holds its source's read model, which is not this Session.
    return snapshot if snapshot.session_id == session_id else None


__all__ = [
    "LocalMessageReceipt",
    "FileSessionLock",
    "LocalSessionFiles",
    "LocalSessionLock",
    "LocalSessionReceipts",
    "LocalSessionSnapshot",
    "LocalSessionSummary",
    "load_fresh_summary",
    "load_saved_resident_snapshot",
    "load_saved_snapshot",
    "load_snapshot",
    "refuse_saved_by_newer_build",
    "remove_saved_files",
    "saved_by_newer_build",
    "SnapshotVersion",
    "saved_snapshot_stat",
    "snapshot_version_from_stat",
]
