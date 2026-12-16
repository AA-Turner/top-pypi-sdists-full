"""AppendHelper: one thread per outbox runs `log()`'s append, so an outbox that stopped answering costs the caller
`PROBE_OUTBOX_LOCK_TIMEOUT_SEC`, never forever (T2, OV3). A thread stuck in the kernel stays stuck; the caller moves on."""

from __future__ import annotations

from collections import deque
import contextvars
import os
import threading
import time
from typing import Any, Callable

from probe.foundation.compat.compat import StrEnum
from probe.foundation.durable.durable import AppendLockBusy

#: How long a caller waits past the bound for the helper's answer: a write the busy lock turned away is spilled then.
HAND_BACK_SECONDS = 1.0
#: An idle helper thread ends after this long; the next append starts it again.
IDLE_EXIT_SECONDS = 30.0


class OutboxNotAnswering(AppendLockBusy):
    """The outbox did not take a `log()` write within the bound, or a helper is still stuck on an earlier one: the
    write is dropped. An `AppendLockBusy`, so nothing records a gap for it (that would touch the same outbox)."""

    def __init__(self, path: Any, timeout: float) -> None:
        super().__init__(
            path, timeout,
            f"the outbox did not answer within {timeout:g} s: set PROBE_OUTBOX_DIR to a local disk (is {path} on a "
            "network filesystem that stopped answering?)",
        )


class WriteAbandoned(BaseException):
    """Raised in the helper by `claim_write` once its caller gave up: nothing of the write lands. A BaseException,
    so no `except Exception` on the way out counts it a second time (its caller already counted the drop)."""


class JobState(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    #: Past its first write that cannot be undone: the caller no longer drops it.
    CLAIMED = "claimed"
    DONE = "done"
    #: Its caller gave up before the claim: it never writes.
    ABANDONED = "abandoned"


class _Job:
    __slots__ = ("work", "context", "bound", "state", "result", "error", "queued_at", "started_at", "is_left",
                 "on_late_error")

    def __init__(self, work: Callable[[], Any], bound: float,
                 on_late_error: Callable[[BaseException], None] | None = None) -> None:
        self.work = work
        #: Told when a write its caller left landing (`is_left`) fails after all: that caller counted it landed.
        self.on_late_error = on_late_error
        self.context = contextvars.copy_context()  # the caller's run, session and call-writes scope
        self.bound = bound
        self.state = JobState.PENDING
        self.result: Any = None
        self.error: BaseException | None = None
        self.queued_at = time.monotonic()
        self.started_at: float | None = None
        #: Its caller returned while it ran (a claimed write still landing): the helper counts as stuck.
        self.is_left = False

    def get_give_up_at(self) -> float:
        """When its caller stops waiting for it: one bound from the call, however long it queued."""
        return self.queued_at + self.bound + HAND_BACK_SECONDS


_current = threading.local()


def claim_write() -> None:
    """Right before an append's first write that cannot be undone (a sequence, a spill): from here its caller keeps
    it. Raises `WriteAbandoned` when the caller already dropped it. A no-op off the helper thread."""
    job = getattr(_current, "job", None)
    if job is not None:
        _current.helper._claim(job)


def get_time_left() -> float | None:
    """What is left of the running append's bound, for its lock wait (the bound is shared); None off the helper."""
    job = getattr(_current, "job", None)
    if job is None:
        return None
    return max(0.0, job.queued_at + job.bound - time.monotonic())


class AppendHelper:
    """The helper thread of one outbox: appends run on it one at a time, in order. While one runs past its caller's
    patience (stuck), every new append is dropped at once (the circuit is open) rather than starting more threads."""

    def __init__(self, directory: Any) -> None:
        self.directory = directory
        self._changed = threading.Condition()
        self._jobs: deque[_Job] = deque()
        self._running: _Job | None = None
        self._thread: threading.Thread | None = None

    def run(self, work: Callable[[], Any], *, bound: float, landing: Any,
            on_late_error: Callable[[BaseException], None] | None = None, can_skip: bool = False) -> Any:
        """``work()`` on the helper: its answer, or its error raised here. ``landing`` when the caller gave up after
        the write was claimed (it lands when the outbox answers; ``on_late_error`` hears if it fails after all).
        `OutboxNotAnswering` when nothing was claimed in ``bound`` + `HAND_BACK_SECONDS`, or at once while the
        helper is stuck."""
        job = _Job(work, bound, on_late_error)
        with self._changed:
            if self._is_stuck():
                raise OutboxNotAnswering(self.directory, bound)
            if not self._start():
                job = None
            else:
                self._jobs.append(job)
                self._changed.notify_all()
        if job is None:
            if can_skip:  # work its caller may go without never blocks this thread (`sink.run_on_home`)
                raise OutboxNotAnswering(self.directory, bound)
            return work()  # no thread could start (the interpreter is exiting): as before, on this thread
        return self._wait_for(job, landing)

    def _wait_for(self, job: _Job, landing: Any) -> Any:
        with self._changed:
            try:
                while job.state not in (JobState.DONE, JobState.ABANDONED):
                    give_up_at = job.get_give_up_at()
                    now = time.monotonic()
                    if now < give_up_at:
                        self._changed.wait(give_up_at - now)
                        continue
                    if job.state == JobState.CLAIMED:
                        job.is_left = True
                        return landing
                    job.state = JobState.ABANDONED
            except BaseException:
                # Ctrl-C while waiting: an unclaimed write never lands behind the caller's back.
                if job.state in (JobState.PENDING, JobState.RUNNING):
                    job.state = JobState.ABANDONED
                raise
        if job.state == JobState.ABANDONED:
            raise OutboxNotAnswering(self.directory, job.bound)
        if job.error is not None:
            raise job.error
        return job.result

    def _is_stuck(self) -> bool:
        running = self._running
        return running is not None and (running.is_left or running.state == JobState.ABANDONED
                                        or time.monotonic() >= running.get_give_up_at())

    def _claim(self, job: _Job) -> None:
        with self._changed:
            if job.state == JobState.ABANDONED:
                raise WriteAbandoned()
            job.state = JobState.CLAIMED

    def _start(self) -> bool:
        """The thread, started once (the caller holds `_changed`); False when none can start. A thread that died
        is replaced: queued work never waits on a dead one."""
        if self._thread is not None and self._thread.is_alive():
            return True
        try:
            thread = threading.Thread(target=self._run_jobs, name="probe-outbox-append", daemon=True)
            thread.start()
        except RuntimeError:  # interpreter shutdown, a thread limit
            return False
        self._thread = thread
        return True

    def _run_jobs(self) -> None:
        _current.helper = self
        while True:
            with self._changed:
                if not self._jobs:
                    self._changed.wait(IDLE_EXIT_SECONDS)
                if not self._jobs:
                    self._thread = None  # `run` starts another under this lock when work comes
                    return
                job = self._jobs.popleft()
                if job.state == JobState.ABANDONED:
                    continue
                job.state, job.started_at = JobState.RUNNING, time.monotonic()
                self._running = job
                self._changed.notify_all()  # a caller queued behind the last one waits on this one now
            _current.job = job
            try:
                job.result = job.context.run(job.work)
            except BaseException as exc:  # noqa: BLE001 -- handed to its caller
                job.error = exc
            finally:
                _current.job = None
            with self._changed:
                if job.state != JobState.ABANDONED:
                    job.state = JobState.DONE
                self._running = None
                self._changed.notify_all()
                is_lost_late = job.is_left and job.error is not None and not isinstance(job.error, WriteAbandoned)
            if is_lost_late and job.on_late_error is not None:
                try:
                    job.on_late_error(job.error)
                except BaseException:  # noqa: BLE001 -- counting a loss never stops the helper
                    pass


_HELPERS: dict[str, AppendHelper] = {}
_HELPERS_LOCK = threading.Lock()


def _reset_after_fork() -> None:
    """A forked child starts with no helpers and a free lock: another thread may have held it at the fork."""
    global _HELPERS_LOCK
    _HELPERS_LOCK = threading.Lock()
    _HELPERS.clear()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_reset_after_fork)


def get_append_helper(directory: Any) -> AppendHelper:
    """This process's helper for the outbox at ``directory`` (a forked child gets its own: the thread is not in it)."""
    key = f"{os.getpid()}:{directory}"
    helper = _HELPERS.get(key)
    if helper is None:
        with _HELPERS_LOCK:
            helper = _HELPERS.setdefault(key, AppendHelper(directory))
    return helper


def run_bounded(directory: Any, work: Callable[[], Any], *, bound: float | None, landing: Any,
                on_late_error: Callable[[BaseException], None] | None = None, can_skip: bool = False) -> Any:
    """``work()`` within ``bound`` seconds on the outbox's helper (`AppendHelper.run`); on this thread when there is
    no bound (None: `PROBE_OUTBOX_LOCK_TIMEOUT_SEC` of 0) or this already is a helper. A bound of 0 still runs on the
    helper: its caller waits `HAND_BACK_SECONDS` (`sink.run_on_home`). ``can_skip``: when no helper thread can start,
    `OutboxNotAnswering` rather than ``work()`` on this thread."""
    if bound is None or getattr(_current, "job", None) is not None:
        return work()
    return get_append_helper(directory).run(work, bound=bound, landing=landing, on_late_error=on_late_error,
                                            can_skip=can_skip)
