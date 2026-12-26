"""JournalFlusher: fsyncs the op files `log()` wrote without one, then their folders, about every
second and at `finish()`, the SIGTERM close and exit (plan T6, D1 = A). AppendBacklog: `log()` writes the
append lock kept busy past its bound, appended in order by one thread (B-3). One of each per process."""

from __future__ import annotations

import atexit
from collections import deque
import os
import threading
import time
from typing import Any, Callable

from probe.foundation.compat.compat import StrEnum
from probe.foundation.signal_safe import keep_handlers_out

#: `each` keeps the per-op fsync (before 0.36x); `interval` (the default) leaves it to the flusher.
FSYNC_ENV = "PROBE_OUTBOX_FSYNC"
FLUSH_EVERY_SECONDS = 1.0
#: Past this many unsynced files, or this much age on the oldest, writers fsync their own op
#: again: a disk slower than the writes never builds a backlog a close must wait out (review of #3785, C2).
BACKLOG_MAX_FILES = 1_000
BACKLOG_MAX_SECONDS = FLUSH_EVERY_SECONDS + 1.0
#: How long a flush outside the flusher thread waits for a flush already running before it
#: syncs that flush's files itself: it may be the frame a SIGTERM interrupted (review of #3785, C1).
_LOCK_WAIT_SECONDS = 0.5
#: A flush at exit stops starting fsyncs after this long.
_EXIT_FLUSH_SECONDS = 5.0
#: A writer catching up for a dead flusher holds the journal's append lock (every process's
#: writes wait): it stops starting fsyncs after this long; finish() and exit get the rest.
_CATCH_UP_SECONDS = 1.0
#: A file whose fsync failed is counted at once, tried once more at the next flush, then forgotten.
_FSYNC_TRIES = 2


class FsyncMode(StrEnum):
    """When an op written by `log()` reaches the disk platter."""

    EACH = "each"  # fsync per op, before the write returns
    INTERVAL = "interval"  # the flusher, within ~2 s; a process death still loses nothing


_FSYNC_MODES = {mode.value: mode for mode in FsyncMode}


def get_fsync_mode() -> FsyncMode:
    """`PROBE_OUTBOX_FSYNC`, default `interval`. Windows stays `each`: its fsync needs a
    writable handle, and one held open would make the drain's delete of the op fail."""
    raw = (os.environ.get(FSYNC_ENV) or "").strip().lower()
    return _FSYNC_MODES.get(raw) or (FsyncMode.EACH if os.name == "nt" else FsyncMode.INTERVAL)


class JournalFlusher:
    """Op files written without an fsync, forced to disk by a daemon thread every
    `FLUSH_EVERY_SECONDS` (files first, then each folder, so their renames last too), and by
    `flush()` at a close. A writer asks `can_defer_fsync()` before skipping its own fsync: not
    once the thread has died (it catches up on what it held) nor past the backlog cap.

    Only the flusher thread ever blocks on another flush. Any other caller waits at most
    `_LOCK_WAIT_SECONDS` (never, with ``wait=False``), then syncs the running flush's files
    itself: that flush may be the main thread's, interrupted by a SIGTERM whose handler (and its
    flushes on other threads) it waits behind."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._flushing = threading.Lock()
        self._work = threading.Event()
        #: The loop's pause, an Event so a test patching `time.sleep` never sees it; set early
        #: once half the backlog cap waits, so a fast disk never trips the cap.
        self._tick = threading.Event()
        self._paths: list[str] = []
        #: Files still being written (`record_growing`) that `_paths` holds already.
        self._growing: set[str] = set()
        #: When the oldest of `_paths` was recorded (monotonic), None while empty.
        self._paths_since: float | None = None
        #: The batch a running flush took, kept until it is down so a caller that cannot wait
        #: for that flush syncs it too.
        self._in_flight: list[str] = []
        self._in_flight_since: float | None = None
        #: Files a flush left (past its deadline, a folder not synced, a failed fsync), first in
        #: line next time. Only a flush holding `_flushing` touches them: no `_lock` needed.
        self._retry: list[str] = []
        self._retry_since: float | None = None
        self._tries: dict[str, int] = {}
        self._thread: threading.Thread | None = None
        self._dead = False
        self._pid = os.getpid()
        #: Files whose fsync failed, so they may not survive a power cut.
        self.failed_fsync_count = 0
        self._has_warned = False

    def can_defer_fsync(self) -> bool:
        """Whether a write may skip its own fsync and `record` its file instead."""
        if self._dead:
            if self._retry or self._paths:
                # What a flusher that died or never started left (a failed fsync, a deadline):
                # retried by the writers it now sends to their own fsync, bounded.
                self.flush(deadline=time.monotonic() + _CATCH_UP_SECONDS)
            return False
        if get_fsync_mode() is FsyncMode.EACH:
            return False
        thread = self._thread
        if thread is not None and not thread.is_alive():
            self._dead = True
            # What it held, now, but bounded: the caller holds the journal's append lock.
            self.flush(deadline=time.monotonic() + _CATCH_UP_SECONDS)
            return False
        return not self._is_backlogged()

    def _is_backlogged(self) -> bool:
        """The disk is not keeping up: too many files wait, or the oldest waited too long."""
        if len(self._paths) + len(self._in_flight) + len(self._retry) >= BACKLOG_MAX_FILES:
            return True
        starts = [t for t in (self._retry_since, self._in_flight_since, self._paths_since) if t is not None]
        return bool(starts) and time.monotonic() - min(starts) > BACKLOG_MAX_SECONDS

    def record(self, path) -> None:
        """An op file just renamed into place without an fsync. Never raises: the op is on disk
        and queued, so a flusher that cannot start (interpreter shutdown, a thread limit) syncs
        it here, and every later write syncs its own (review of #3785, C5)."""
        try:
            with self._lock:
                if not self._paths:
                    self._paths_since = time.monotonic()
                self._paths.append(str(path))
                if self._thread is None:
                    self._start()
                self._work.set()
                if len(self._paths) >= BACKLOG_MAX_FILES // 2:
                    # A writer outrunning the cadence on a fast disk: flush now, before the
                    # cap sends every write to its own fsync (final review of #3794).
                    self._tick.set()
            return
        except Exception:  # noqa: BLE001 -- see the docstring
            self._dead = True
        try:
            self.flush(deadline=time.monotonic() + _CATCH_UP_SECONDS)  # under the append lock
        except Exception:  # noqa: BLE001 -- the write stands; only its durability is at risk
            pass

    def record_growing(self, path) -> None:
        """`record` for a file that takes many writes (a row file), after each: one fsync covers all since the last."""
        key = str(path)
        if key in self._growing:
            return  # emptied before the fsync, so the write just made is in it
        self._growing.add(key)
        self.record(key)

    def _start(self) -> None:
        # Registered first: a thread that cannot start still leaves files for exit to sync.
        atexit.register(self._flush_at_exit)
        thread = threading.Thread(target=self._loop, name="probe-journal-flusher", daemon=True)
        thread.start()
        self._thread = thread

    def _loop(self) -> None:
        while True:
            self._work.wait()
            self._tick.wait(self._get_pause())
            self._tick.clear()
            try:
                self.flush()
                self.warn_once_if_failed()
            except Exception:  # noqa: BLE001 -- a dead thread sends every write back to its own fsync
                continue

    def _get_pause(self) -> float:
        """Until the oldest waiting file is `FLUSH_EVERY_SECONDS` old, not a full period after the
        last flush: that flush's own time would count toward the backlog's age cap, which then
        sent `log()` back to its own fsync while the flusher kept up (final review of #3794)."""
        starts = [t for t in (self._retry_since, self._paths_since) if t is not None]
        if not starts:
            return FLUSH_EVERY_SECONDS
        return max(0.0, min(starts) + FLUSH_EVERY_SECONDS - time.monotonic())

    @keep_handlers_out
    def _flush_at_exit(self) -> None:
        self.flush(deadline=time.monotonic() + _EXIT_FLUSH_SECONDS)
        self.warn_once_if_failed()

    def warn_once_if_failed(self) -> None:
        """Say once that fsyncs failed (review of #3785, I8). Not from the SIGTERM handler,
        whose interrupted frame may hold stderr's lock."""
        if self.failed_fsync_count and not self._has_warned:
            self._has_warned = True
            _diagnostics.warn(
                f"probe: {self.failed_fsync_count} queued write(s) could not be forced to disk "
                "(fsync failed); they are queued, but a power cut may lose them"
            )

    def flush(self, *, deadline: float | None = None, wait: bool = True) -> int:
        """fsync every recorded file still there, then their folders; returns how many files.
        On return everything recorded before is down, unless ``deadline`` (monotonic) passed
        first: no fsync starts after it, and what it left is kept for the next flush.
        ``wait=False``: never wait for a flush already running (the SIGTERM default action)."""
        if self._pid != os.getpid():
            return 0  # a forked child: the parent's locks may be held forever here
        if deadline is not None and time.monotonic() >= deadline:
            # No fsync may start: moving the lists anyway raced a dying flush's copy of them.
            return 0
        thread = self._thread
        # `get_ident()`, not `current_thread()`: on a raw `_thread` (the dying flush) that takes
        # `threading`'s limbo lock, which the frame a SIGTERM interrupted may hold.
        if thread is not None and threading.get_ident() == thread.ident:
            got = self._flushing.acquire()
        else:
            patience = _LOCK_WAIT_SECONDS if deadline is None else min(_LOCK_WAIT_SECONDS, deadline - time.monotonic())
            got = self._flushing.acquire(timeout=patience) if wait and patience > 0 else self._flushing.acquire(False)
        try:
            # Without the lock: a copy of the running flush's batch and of what came since,
            # synced beside it (an fsync twice is harmless; one skipped is not).
            try:
                paths = self._take() if got else [*self._retry, *self._in_flight, *self._paths]
                synced, left = self._sync(paths, deadline)
                if got and left:
                    self._put_back(left)
            except BaseException:
                if got:
                    # Ctrl-C mid-flush: the batch is kept, or nobody would ever sync it (an
                    # fsync twice is harmless).
                    self._put_back(list(self._in_flight))
                raise
            return synced
        finally:
            if got:
                self._in_flight = []
                self._in_flight_since = None
                self._flushing.release()

    def _take(self) -> list[str]:
        """The files to retry and the recorded ones, as the in-flight batch (the caller holds
        `_flushing`)."""
        is_locked = self._lock.acquire(timeout=_LOCK_WAIT_SECONDS)
        try:
            # Published BEFORE either list is cleared: a SIGTERM landing in between finds every
            # file in one of the three lists `flush(wait=False)` copies (final review of #3794).
            self._growing = set()  # before the copy: a write from here on is recorded again
            self._in_flight = [*self._retry, *self._paths]
            # Its oldest file's age: a put-back file is stamped when put back, often after the
            # others were recorded.
            starts = [t for t in (self._retry_since, self._paths_since) if t is not None]
            self._in_flight_since = min(starts) if starts else None
            self._retry, self._retry_since = [], None
            if is_locked:
                self._paths, self._paths_since = [], None
                self._work.clear()
            # Else its holder was interrupted: the batch is a copy and its list stays.
        finally:
            if is_locked:
                self._lock.release()
        return self._in_flight

    def _put_back(self, left: list[str]) -> None:
        """Files this flush did not get down: first in line next time (the caller holds
        `_flushing`, so it needs no `_lock`, which an interrupted writer may hold)."""
        self._retry = [*left, *self._retry]
        if self._retry_since is None:
            # Aged from now, not from the batch: a file that fails its fsync every time would
            # otherwise keep the backlog "too old" for good (final review of #3794).
            self._retry_since = time.monotonic()
        self._work.set()

    def _note_failure(self, path: str, left: list[str]) -> None:
        """Count a failed fsync at once: Linux reports a writeback error once, so a retry that
        succeeds proves nothing ("fsyncgate"). Tried once more all the same, then forgotten."""
        tries = self._tries.get(path, 0) + 1
        if tries == 1:
            self.failed_fsync_count += 1
        if tries < _FSYNC_TRIES:
            self._tries[path] = tries
            left.append(path)
        else:
            self._tries.pop(path, None)

    def _sync(self, paths: list[str], deadline: float | None) -> tuple[int, list[str]]:
        """fsync ``paths`` then their folders; (how many files, the ones to try again). A file
        whose folder the deadline left unsynced is tried again too: its rename is not down."""
        folders: dict[str, list[str]] = {}
        synced = 0
        left: list[str] = []
        for index, path in enumerate(paths):
            if deadline is not None and time.monotonic() >= deadline:
                left.extend(paths[index:])
                break
            try:
                fd = os.open(path, os.O_RDONLY)
            except FileNotFoundError:
                self._tries.pop(path, None)
                continue  # delivered and removed meanwhile: nothing left to lose
            except OSError:
                self._note_failure(path, left)  # EMFILE, EACCES: not down, and not gone
                continue
            try:
                os.fsync(fd)
                synced += 1
                self._tries.pop(path, None)
            except OSError:
                self._note_failure(path, left)
            finally:
                try:
                    os.close(fd)
                except OSError:
                    pass  # NFS reports a deferred error here; the fsync above already answered
            folders.setdefault(os.path.dirname(path), []).append(path)
        unsynced = set(left)
        for folder in sorted(folders):
            if deadline is not None and time.monotonic() >= deadline:
                left.extend(path for path in folders[folder] if path not in unsynced)
                continue
            fsync_directory(folder)
        return synced, left


_FLUSHER: JournalFlusher | None = None
_FLUSHER_LOCK = threading.Lock()


def get_journal_flusher() -> JournalFlusher:
    """This process's flusher (a forked child gets its own: the parent's thread is not in it)."""
    global _FLUSHER
    flusher = _FLUSHER
    if flusher is None or flusher._pid != os.getpid():
        with _FLUSHER_LOCK:
            if _FLUSHER is None or _FLUSHER._pid != os.getpid():
                _FLUSHER = JournalFlusher()
            flusher = _FLUSHER
    return flusher


@keep_handlers_out
def flush_journal(*, deadline: float | None = None, wait: bool = True, warn: bool = False) -> int:
    """Force this process's unsynced op files to disk now (a close, SIGTERM), starting no fsync
    after ``deadline`` (monotonic). ``wait=False`` never waits for a flush already running;
    ``warn`` says once if fsyncs failed (never from a signal handler). Never raises. Writes still waiting for the
    append lock (`backlog`) reach the queue first, within the same deadline."""
    wait_for_backlogs(deadline if deadline is not None else time.monotonic() + _EXIT_FLUSH_SECONDS)
    flusher = _FLUSHER
    if flusher is None or flusher._pid != os.getpid():
        return 0
    try:
        synced = flusher.flush(deadline=deadline, wait=wait)
        if warn:
            flusher.warn_once_if_failed()
        return synced
    except Exception:  # noqa: BLE001 -- a close may never raise
        return 0



# -- the append backlog (B-3, T20) -----------------------------------------------------------------------------------
#: How long a process exit waits for the backlog when `PROBE_OUTBOX_LOCK_TIMEOUT_SEC` sets no bound.
_EXIT_WAIT_SECONDS = 5.0
#: A spilled write the queue could not take for a reason other than the lock (a full disk) is tried again after this.
_RETRY_PAUSE_S = 1.0

_BACKLOGS: dict[str, AppendBacklog] = {}
_appender = threading.local()


class _HeldWrite:
    """One write waiting for the lock, on disk at ``path`` (its spill file)."""

    __slots__ = ("journal", "path", "on_late_drop")

    def __init__(self, journal: Any, path: Any, on_late_drop: Callable[[BaseException], None] | None):
        self.journal, self.path, self.on_late_drop = journal, path, on_late_drop


class AppendBacklog:
    """Writes waiting for one outbox's append lock, oldest first. Each is spilled to disk (`SpillFolder`) before
    `log()` returns, so a killed process, a close or an exit loses none: what this process does not land, a drain
    lands once the process is gone (`move_orphans`). A write leaves the line only once in the queue, so every later
    write of this process waits behind it (`is_holding`) and the order holds (T20)."""

    def __init__(self) -> None:
        self._items: deque[_HeldWrite] = deque()
        self._spill: SpillFolder | None = None
        self._changed = threading.Condition()
        self._thread: threading.Thread | None = None
        #: The process this backlog belongs to: a forked child inherits its exit callback, never its thread.
        self._pid = os.getpid()
        #: Landing kept failing (a disk still full): the held writes are a drain's too, and nothing waits on them;
        #: later writes still line up behind them (`_hand_over`).
        self._is_handed_over = False

    def count_held(self) -> int:
        return len(self._items)

    def is_holding(self) -> bool:
        return bool(self._items)

    def hold(self, journal: Any, op: dict, on_late_drop: Callable[[BaseException], None] | None) -> None:
        """Spill ``op`` (durable before this returns) and line it up for the appending thread. Raises OSError when it
        cannot be written (a full disk: the caller counts the drop). ``on_late_drop(exc)``: told when the write is
        refused later (an outbox full when it lands)."""
        with self._changed:
            if self._spill is None:
                self._spill = SpillFolder(journal.dir)
            try:
                path = self._spill.write(op)
            except FileNotFoundError:  # its folder is gone (a queue pruned while idle): a new one, once
                self._spill.release()
                self._spill = SpillFolder(journal.dir)
                path = self._spill.write(op)
            self._items.append(_HeldWrite(journal, path, on_late_drop))
            if self._thread is None:
                self._start()
            self._changed.notify_all()

    def wait_until_empty(self, deadline: float | None = None) -> bool:
        """Wait until every held write is in the queue, at most until ``deadline`` (monotonic); True when it is. A
        backlog handed over to the drains (`_hand_over`) is waited on no longer: False at once."""
        if not self._items or getattr(_appender, "active", False) or self._is_handed_over:
            return not self._items
        left = None if deadline is None else deadline - time.monotonic()
        # Bounded even for the lock: a signal may have stopped its holder mid-`hold`.
        if not self._changed.acquire(timeout=-1 if left is None else max(0.0, left)):
            return False
        try:
            while self._items and not self._is_handed_over:
                left = None if deadline is None else deadline - time.monotonic()
                if left is not None and left <= 0:
                    return False
                self._changed.wait(left)
            return not self._items
        finally:
            self._changed.release()

    def release_waiting(self, deadline: float | None) -> int:
        """A close or exit: wait for the held writes until ``deadline``, then give their spill folder up, so a drain
        may land the rest; returns how many are left there. None is dropped, and this process keeps landing them."""
        if os.getpid() != self._pid:
            return 0  # a forked child's copy: the parent owns these writes and their thread
        if self.wait_until_empty(deadline) or getattr(_appender, "active", False):
            return 0
        left_s = 0.0 if deadline is None else deadline - time.monotonic()
        if not self._changed.acquire(timeout=max(0.1, left_s)):  # a stalled spill write holds it: exit anyway
            return len(self._items)
        try:
            left = len(self._items)
            if self._spill is not None:
                self._spill.release()
                self._spill = None  # a later write of this process starts a new folder, behind these in line
        finally:
            self._changed.release()
        return left

    def _start(self) -> None:
        atexit.register(self._release_at_exit)
        self._thread = threading.Thread(target=self._run_appends, name="probe-append-backlog", daemon=True)
        self._thread.start()

    def _run_appends(self) -> None:
        _appender.active = True
        failing_since: float | None = None
        while True:
            with self._changed:
                while not self._items:
                    self._changed.wait()
                held = self._items[0]
            is_done = True
            try:
                # Bounded, so a busy lock costs this thread a retry, never a close its wait.
                move_spilled(held.journal, held.path, should_bound_lock=True,
                             is_loss_owned=held.on_late_drop is not None)
            except AppendLockBusy:
                is_done = False  # still busy: tried again next turn
            except AlreadyLanded:
                pass  # a drain landed it after a close gave the folder up
            except OSError as exc:  # a full disk, EIO, a full outbox: the spilled write stays, tried again
                is_done = False
                failing_since = failing_since or time.monotonic()
                if not self._is_handed_over and time.monotonic() - failing_since >= get_lock_wait_seconds():
                    self._hand_over(exc)
                with self._changed:
                    self._changed.wait(_RETRY_PAUSE_S)
                continue
            except BaseException as exc:  # noqa: BLE001 -- refused (an unreadable op), as an append failing now would be
                self._drop(held, exc)
            failing_since = None
            with self._changed:
                if is_done and self._items and self._items[0] is held:
                    self._items.popleft()
                if not self._items:
                    self._is_handed_over = False
                self._changed.notify_all()

    def _hand_over(self, exc: OSError) -> None:
        """Landing kept failing past the bound (a disk still full): the held writes stay on disk and in line, their
        folder given up so a drain may land them too, and nothing of this process waits on them any longer (a run's
        close, an upload). This thread keeps trying; later `log()` writes still line up behind them."""
        with self._changed:
            left = len(self._items)
            self._is_handed_over = True
            if self._spill is not None:
                self._spill.release()
                self._spill = None  # later writes go to a new folder, behind these
            self._changed.notify_all()
        _diagnostics.warn(f"probe: {left} write(s) wait on disk ({exc}); they are queued once there is room")

    @staticmethod
    def _drop(held: _HeldWrite, exc: BaseException) -> None:
        report_drop(held.journal, exc, held.on_late_drop)
        try:
            held.path.unlink()
        except OSError:
            pass

    @keep_handlers_out
    def _release_at_exit(self) -> None:
        if os.getpid() != self._pid:
            return
        left = self.release_waiting(time.monotonic() + get_lock_wait_seconds())
        if left:
            _diagnostics.warn(
                f"probe: {left} write(s) wait on disk for the outbox's busy append lock; the next drain queues them"
            )


def get_lock_wait_seconds() -> float:
    """`PROBE_OUTBOX_LOCK_TIMEOUT_SEC`, or `_EXIT_WAIT_SECONDS` when it sets no bound: how long a close or exit
    waits for the backlog before giving up on it."""
    timeout = append_lock_timeout()
    return _EXIT_WAIT_SECONDS if timeout is None else timeout


def report_drop(journal: Any, exc: BaseException, on_late_drop) -> None:
    """A held write that failed for good: its owner (``on_late_drop``) settles it, gap included, in one place (O6);
    one with no owner is recorded here."""
    if on_late_drop is not None:
        try:
            on_late_drop(exc)
        except Exception:  # noqa: BLE001 -- counting a drop never stops the backlog
            pass
        return
    if not getattr(exc, "gap_recorded", False):
        _record_gap(journal, str(exc))


def _record_gap(journal: Any, reason: str) -> None:
    try:
        journal.note_capture_gap(reason)
    except Exception:  # noqa: BLE001 -- the lock is busy again: the drop stays counted
        pass


def get_backlog(directory: Any, *, should_create: bool = False) -> AppendBacklog | None:
    """This process's backlog for the outbox at ``directory`` (made with ``should_create``); a forked child starts empty."""
    key = f"{os.getpid()}:{directory}"
    backlog = _BACKLOGS.get(key)
    if backlog is None and should_create:
        backlog = _BACKLOGS.setdefault(key, AppendBacklog())
    return backlog


def wait_for_backlogs(deadline: float | None) -> bool:
    """Every backlog of this process on disk by ``deadline``; True when they are. Never raises."""
    prefix = f"{os.getpid()}:"
    try:
        return all(
            backlog.wait_until_empty(deadline)
            for key, backlog in list(_BACKLOGS.items()) if key.startswith(prefix)
        )
    except Exception:  # noqa: BLE001 -- a close may never raise
        return False


from probe.foundation.durable.durable import AppendLockBusy, fsync_directory  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.foundation.safe_warn import safe_warn as _diagnostics  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.spill.spill import AlreadyLanded, SpillFolder, move_spilled  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.append import append_lock_timeout  # noqa: E402 -- pieces need each other; the front door loads this one first
