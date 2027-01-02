"""AppendHelper: one thread per outbox runs `log()`'s append, so an outbox that stopped answering costs the caller
`PROBE_OUTBOX_LOCK_TIMEOUT_SEC`, never forever (T2, OV3). A thread stuck in the kernel stays stuck; the caller moves on."""

from __future__ import annotations

import _thread
import contextvars
import os
import queue
import threading
import time
from typing import Any, Callable

from probe.foundation.compat.compat import StrEnum
from probe.foundation.durable.durable import AppendLockBusy
from probe.foundation.signal_safe import run_uninterrupted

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
    #: Past its first write that cannot be undone: the caller no longer drops it.
    CLAIMED = "claimed"
    #: The work came to its end.
    DONE = "done"
    #: Its caller gave up before the claim: it never writes.
    ABANDONED = "abandoned"
    #: Its caller returned while it ran (a claimed write still landing): the helper counts as stuck.
    LEFT = "left"
    #: Its caller was interrupted (Ctrl-C) while it ran: a failure is told as for LEFT, but no bound has passed, so the
    #: helper is not stuck and the job's last `log()` is taken.
    INTERRUPTED = "interrupted"


class _Job:
    __slots__ = ("work", "context", "bound", "result", "error", "queued_at", "on_late_error", "done", "is_look",
                 "is_released", "_fate", "_end")

    def __init__(self, work: Callable[[], Any], bound: float,
                 on_late_error: Callable[[BaseException], None] | None = None) -> None:
        self.work = work
        #: Told when a write its caller did not wait for fails after all: that caller counted it landed, or nothing.
        self.on_late_error = on_late_error
        self.context = contextvars.copy_context()  # the caller's run, session and call-writes scope
        self.bound = bound
        self.result: Any = None
        self.error: BaseException | None = None
        self.queued_at = time.monotonic()
        #: Free once the helper is done with it. A bare lock: its caller is woken once, by this and nothing else.
        self.done = threading.Lock()
        self.done.acquire()
        #: A look at the home, which its caller may go without (`can_skip`), never a write.
        self.is_look = False
        #: Its caller was released before the work's end (`release_caller`).
        self.is_released = False
        #: What the caller and the helper may both decide, the first to say it wins: one C call (`setdefault`), never a
        #: lock. A signal handler that logs waits for the helper while the caller it interrupted keeps what it holds.
        self._fate: dict[str, JobState] = {}
        self._end: dict[str, JobState] = {}

    def settle_fate(self, state: JobState) -> JobState:
        """CLAIMED, ABANDONED, or DONE for work that ended with no claim: whichever was said first."""
        return self._fate.setdefault("state", state)

    def settle_end(self, state: JobState) -> JobState:
        """How a claimed write and its caller part, DONE, LEFT or INTERRUPTED: whichever was said first."""
        return self._end.setdefault("state", state)

    def release_caller(self) -> None:
        """On the helper, as the work meets what it will not get past in time: its caller gives up now, not at the
        bound. The work goes on, as it does when its caller gave up by itself."""
        if not self.is_released:
            self.is_released = True
            self.done.release()

    def report_late_error(self) -> None:
        """A claimed write failed with no caller to raise it to. Never raises: counting a loss stops nobody."""
        if self.error is None or isinstance(self.error, WriteAbandoned) or self.on_late_error is None:
            return
        try:
            self.on_late_error(self.error)
        except BaseException:  # noqa: BLE001
            pass

    @property
    def is_abandoned(self) -> bool:
        return self._fate.get("state") is JobState.ABANDONED

    @property
    def is_left(self) -> bool:
        return self._end.get("state") is JobState.LEFT

    def get_give_up_at(self) -> float:
        """When its caller stops waiting for it: one bound from the call, however long it queued."""
        return self.queued_at + self.bound + HAND_BACK_SECONDS


_current = threading.local()


def claim_write() -> None:
    """Right before an append's first write that cannot be undone (a sequence, a spill): from here its caller keeps
    it. Raises `WriteAbandoned` when the caller already dropped it. A no-op off the helper thread."""
    job = getattr(_current, "job", None)
    if job is not None:
        if job.settle_fate(JobState.CLAIMED) is not JobState.CLAIMED:
            raise WriteAbandoned()


def get_time_left() -> float | None:
    """What is left of the running append's bound, for its lock wait (the bound is shared); None off the helper."""
    job = getattr(_current, "job", None)
    if job is None:
        return None
    return max(0.0, job.queued_at + job.bound - time.monotonic())


class AppendHelper:
    """The helper thread of one outbox: appends run on it one at a time, in order. While one runs past its caller's
    patience (stuck), every new append is dropped at once (the circuit is open) rather than starting more threads.
    Every `log()` pays for this hand-off, so it costs one wake-up each way: a C queue there, the job's own lock back."""

    def __init__(self, directory: Any) -> None:
        self.directory = directory
        self._jobs: queue.SimpleQueue[_Job] = queue.SimpleQueue()
        self._running: _Job | None = None
        #: The ident of the thread that runs the jobs, under "thread": it takes and leaves the seat itself, in one C call
        #: each and with no lock, for a signal handler that logs may interrupt a caller anywhere here and wait for it.
        self._seat: dict[str, int] = {}

    def run(self, work: Callable[[], Any], *, bound: float, landing: Any,
            on_late_error: Callable[[BaseException], None] | None = None, can_skip: bool = False) -> Any:
        """``work()`` on the helper: its answer, or its error raised here. ``landing`` when the caller gave up after
        the write was claimed (it lands when the outbox answers; ``on_late_error`` hears if it fails after all).
        `OutboxNotAnswering` when nothing was claimed in ``bound`` + `HAND_BACK_SECONDS`, or at once while the
        helper is stuck."""
        job = _Job(work, bound, on_late_error)
        job.is_look = can_skip
        if self._is_stuck():
            raise OutboxNotAnswering(self.directory, bound)
        self._jobs.put(job)  # before the thread is looked for: one that leaves looks here again after it left
        if not self._start() and job.settle_fate(JobState.ABANDONED) is JobState.ABANDONED:
            if can_skip:  # work its caller may go without never blocks this thread (`sink.run_on_home`)
                raise OutboxNotAnswering(self.directory, bound)
            return work()  # no thread could start (the interpreter is exiting): as before, on this thread
        return self._wait_for(job, landing)

    def _wait_for(self, job: _Job, landing: Any) -> Any:
        try:
            is_done = job.done.acquire(True, max(0.0, job.get_give_up_at() - time.monotonic()))
        except BaseException:
            # Ctrl-C while waiting: it never lands behind the caller's back, nor fails there untold once claimed.
            if (job.settle_fate(JobState.ABANDONED) is JobState.CLAIMED
                    and job.settle_end(JobState.INTERRUPTED) is JobState.DONE):
                job.report_late_error()  # it failed as the Ctrl-C came: the helper saw a caller still there to raise to
            raise
        if not is_done or job.is_released:
            fate = job.settle_fate(JobState.ABANDONED)
            if fate is JobState.ABANDONED:
                raise OutboxNotAnswering(self.directory, job.bound)
            if fate is JobState.CLAIMED and job.settle_end(JobState.LEFT) is JobState.LEFT:
                return landing
        if job.error is not None:
            raise job.error
        return job.result

    def _is_stuck(self) -> bool:
        running = self._running
        return running is not None and (running.is_left or running.is_abandoned
                                        or time.monotonic() >= running.get_give_up_at())

    def is_stuck_on_another(self, job: _Job) -> bool:
        """Is this helper stuck, and on work that is not ``job``, which its own thread runs now?"""
        return self._running is not job and self._is_stuck()

    def _start(self) -> bool:
        """A thread for the queued work, unless one runs; False when none can start. Not a `threading.Thread`: starting
        one takes a lock of `threading`'s, which a signal handler may have interrupted."""
        if "thread" in self._seat:
            return True
        try:
            _thread.start_new_thread(self._run_jobs, ())
        except RuntimeError:  # interpreter shutdown, a thread limit
            return False
        return True

    def _run_jobs(self) -> None:
        me = threading.get_ident()
        while not self._jobs.empty() and self._seat.setdefault("thread", me) == me:  # else another one has it
            try:
                self._run_until_idle()
            finally:
                self._seat.pop("thread", None)

    def _run_until_idle(self) -> None:
        while True:
            job = None  # the last one's work holds its client, which must not wait here for the next
            try:
                job = self._jobs.get(timeout=IDLE_EXIT_SECONDS)
            except queue.Empty:
                return
            self._running = job
            if job.is_abandoned:
                self._running = None
                continue
            _current.job = job
            try:
                job.result = job.context.run(job.work)
            except BaseException as exc:  # noqa: BLE001 -- handed to its caller
                job.error = exc
            finally:
                _current.job = None
            job.settle_fate(JobState.DONE)
            has_caller = job.settle_end(JobState.DONE) is JobState.DONE
            self._running = None
            if not job.is_released:
                job.done.release()
            if not has_caller:
                job.report_late_error()


_HELPERS: dict[str, AppendHelper] = {}


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_HELPERS.clear)


def get_append_helper(directory: Any) -> AppendHelper:
    """This process's helper for the outbox at ``directory`` (a forked child gets its own: the thread is not in it)."""
    key = f"{os.getpid()}:{directory}"
    return _HELPERS.get(key) or _HELPERS.setdefault(key, AppendHelper(directory))


def run_bounded(directory: Any, work: Callable[[], Any], *, bound: float | None, landing: Any,
                on_late_error: Callable[[BaseException], None] | None = None, can_skip: bool = False) -> Any:
    """``work()`` within ``bound`` seconds on the outbox's helper (`AppendHelper.run`); on this thread when this already
    is a helper, and for as long as it takes, out of a signal handler's way, when there is no bound (None:
    `PROBE_OUTBOX_LOCK_TIMEOUT_SEC` of 0). A bound of 0 still runs on the
    helper: its caller waits `HAND_BACK_SECONDS` (`sink.run_on_home`). ``can_skip``: when no helper thread can start,
    `OutboxNotAnswering` rather than ``work()`` on this thread. A look inside another folder's look runs in place for
    its true answer; where its own folder's helper is stuck, that other look's caller waits for it no longer."""
    if (job := getattr(_current, "job", None)) is not None:
        own = _HELPERS.get(f"{os.getpid()}:{directory}")
        if can_skip and job.is_look and own is not None and own.is_stuck_on_another(job):
            job.release_caller()
        return work()
    if bound is None:
        return run_uninterrupted(work)
    return get_append_helper(directory).run(work, bound=bound, landing=landing, on_late_error=on_late_error,
                                            can_skip=can_skip)
