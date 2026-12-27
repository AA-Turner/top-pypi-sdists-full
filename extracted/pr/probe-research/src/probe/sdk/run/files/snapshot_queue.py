"""What a run's start still has to learn once the program is running, each on a thread of its own: `PendingSnapshot`,
the changes git had no time for, the remote's answer (D60, D81) or the file names of a folder without git (D67);
`PendingCommit`, whether a commit somebody named may take the place of the recorded one. `BackgroundCapture` is the gate
every such thread writes through, so nothing of the start lands behind the run's terminal status."""

from __future__ import annotations

import atexit
import os
import threading
import time
import weakref
from collections.abc import Callable

from ....generated.code_state import NOT_CHECKED, NOT_PUSHED, SET_BY_HAND, is_code_warning
from ....foundation.safe_warn import safe_warn
from ...capture import owndirs
from ...capture.code import SnapshotError
from ...capture.code.diff import CodeSnapshot

#: A close waits for the start's captures only until this long after the start: a run of two seconds is recorded
#: whole, and a longer one never waits.
SETTLE_SECONDS = 3.0
#: An asked-for snapshot (`run.snapshot()`, `probe code save`) may read git this long, and so may a start's second read of
#: the changes: nothing waits for either to start.
SNAPSHOT_TIMEOUT_SECONDS = 120.0

#: Every started capture of this process, for `_settle_at_exit`.
_STARTED: weakref.WeakSet = weakref.WeakSet()
_at_exit_lock = threading.Lock()
_is_at_exit_registered = False


class BackgroundCapture:
    """One daemon thread that learns something and queues it once (`_capture_rest`), unless the run closed first."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._is_shut = False
        self._done = threading.Event()
        self._started_at = time.monotonic()
        #: A forked child has no thread to wait for, and the parent's capture is not its to close.
        self._pid = os.getpid()

    def start(self) -> None:
        _settle_at_exit_once()
        _STARTED.add(self)
        try:
            threading.Thread(target=self._run, name="probe-code-snapshot", daemon=True).start()
        except RuntimeError:  # a thread limit: what is queued already stands
            self._finish()

    def settle(self, wait_until: float | None = None) -> None:
        """Wait for the thread until `SETTLE_SECONDS` after the start (never past ``wait_until``), then shut the gate.
        Idempotent; a no-op in a forked child."""
        if os.getpid() != self._pid:
            return
        try:
            until = self._started_at + SETTLE_SECONDS
            seconds_left = (until if wait_until is None else min(until, wait_until)) - time.monotonic()
            if not self._is_shut and seconds_left > 0:
                self._done.wait(seconds_left)
        finally:
            with self._lock:  # held while something is being queued: local appends only
                self._is_shut = True

    def queue(self, write: Callable[[], None]) -> bool:
        """Run ``write`` (it queues ops, no network) unless the gate is shut; whether it ran."""
        with self._lock:
            if self._is_shut:
                return False
            write()
            return True

    def close(self) -> None:
        """Free what the capture holds on disk. Idempotent."""

    def _capture_rest(self) -> None:
        raise NotImplementedError

    def _run(self) -> None:
        try:
            self._capture_rest()
        except Exception:  # noqa: BLE001 -- what is queued already stands; capture never fails a run
            pass
        finally:
            self._finish()
        owndirs.delete_old_code_folders()

    def _finish(self) -> None:
        self.close()
        self._done.set()


class PendingSnapshot(BackgroundCapture):
    """Owns ``code`` from here on and closes it. ``queue_again(is_record_changed)`` queues what an answer changed;
    ``say`` prints the run's code warning: at once when it is known, again only when an answer changes it, and at the
    latest when the run closes. ``deliver`` sends what is
    queued, for a client nothing else sends for (a command's); None where a drainer does."""

    def __init__(
        self, code: CodeSnapshot, queue_again: Callable[[bool], None], *, say: Callable[[], None],
        note: Callable[[], None] = lambda: None, deliver: Callable[[], None] | None = None,
    ) -> None:  # fmt: skip
        super().__init__()
        self._code = code
        self._queue_again = queue_again
        self._say = say
        #: Says what is no warning, once, as soon as the changes are known: never when the run ends.
        self._note: Callable[[], None] | None = note
        self._deliver = deliver
        self._say_lock = threading.Lock()
        self._said: tuple[str, str | None] | None = None

    def start(self) -> None:
        is_waiting, state = self._code.is_waiting_for_remote, self._code.state
        # The remote may say it was pushed after all, or give the commit somebody named.
        is_open = is_waiting and state.state in (NOT_PUSHED, NOT_CHECKED) and state.is_checked is False
        if not (is_open or self._code.has_unread_changes):
            self._say_state()
        self._say_note()
        is_known = bool(self._code.repositories) and not is_waiting and not self._code.has_unread_changes
        if is_known and self._deliver is None:
            self._finish()
        else:
            super().start()

    def settle(self, wait_until: float | None = None) -> None:
        super().settle(wait_until)
        if os.getpid() == self._pid:
            self._say_state()  # a short run that ends before the remote answered
            self.close()  # nothing read from here on is queued: a read under way stops

    def close(self) -> None:
        self._code.close()

    def _say_state(self) -> None:
        """Say a state that warns, or a commit nobody checked, unless it was said already."""
        state = self._code.state
        with self._say_lock:
            said = (state.state, state.reason)
            if said == self._said or not (is_code_warning(state.state) or state.state == SET_BY_HAND):
                return
            self._said = said
        self._say()

    def _say_note(self) -> None:
        if self._note is not None and not self._code.has_unread_changes:
            note, self._note = self._note, None
            note()

    def _capture_rest(self) -> None:
        code = self._code
        if self._deliver is not None:
            self._deliver()
        if code.has_unread_changes and os.name != "nt":  # there no file says when it last changed (`LateFiles`)
            self._read_again()
        if self._is_shut:
            return
        self._say_note()
        if not code.repositories:
            self._run_question(lambda: code.list_files(should_stop=lambda: self._is_shut))
        if code.is_waiting_for_remote:
            self._run_question(code.ask_remotes)
        if not self._is_shut:
            self._say_state()

    def _read_again(self) -> None:
        """The changes git had no time for at the start. The snapshot takes them only as they are queued: what a run that
        ended first is told is what its record says."""
        if self._is_shut:
            return
        try:
            again = self._code.read_again(SNAPSHOT_TIMEOUT_SECONDS)
        except (SnapshotError, OSError):
            return  # the commit alone stands
        if not self.queue(lambda: self._take_over(again)):
            again.close()
        elif self._deliver is not None:
            self._deliver()

    def _take_over(self, again: CodeSnapshot) -> None:
        self._code.take_over(again)
        self._queue_again(True)

    def _run_question(self, ask: Callable[[], object]) -> None:
        """Run ``ask`` and queue what it changed, before the next question: a process killed during that one keeps it."""
        code = self._code
        before, state = code.build_record_code(), code.state
        ask()
        record = code.build_record_code()
        if (record, code.state) == (before, state):
            return
        self.queue(lambda: self._queue_again(record != before))
        if self._deliver is not None:
            self._deliver()


class PendingCommit(BackgroundCapture):
    """A commit somebody named for a run that recorded one of its own. Its repository is asked first: ``queue_code``
    queues it once it is known to hold what ran, else the recorded commit and its changes stand, and that is said."""

    def __init__(self, code: CodeSnapshot, queue_code: Callable[[], None], *, deliver: Callable[[], None] | None = None) -> None:
        super().__init__()
        self._code, self._queue_code, self._deliver = code, queue_code, deliver
        self._say_lock = threading.Lock()
        self._is_answered = False

    def settle(self, wait_until: float | None = None) -> None:
        super().settle(wait_until)
        if os.getpid() == self._pid:
            self._answer("its repository did not answer in time. Nothing was changed")

    def close(self) -> None:
        self._code.close()

    def _capture_rest(self) -> None:
        try:
            self._code.ask_remotes()
        except SnapshotError as exc:
            self._answer(str(exc))
            return
        if self.queue(self._queue_and_answer) and self._deliver is not None:
            self._deliver()

    def _queue_and_answer(self) -> None:
        self._queue_code()
        self._answer(None)

    def _answer(self, problem: str | None) -> None:
        with self._say_lock:
            if self._is_answered:
                return
            self._is_answered = True
        if problem is not None:
            safe_warn.warn(f"probe: the commit you named was not used: {problem}.", stacklevel=2)


def _settle_at_exit_once() -> None:
    global _is_at_exit_registered
    with _at_exit_lock:
        if not _is_at_exit_registered:
            atexit.register(_settle_at_exit)
            _is_at_exit_registered = True


def _settle_at_exit() -> None:
    """The interpreter is exiting: settle the captures nobody closed (`client.run()` without `finish()`), and delete
    the temporary folder of one whose thread will not live to do it."""
    for capture in list(_STARTED):
        try:
            capture.settle()
            if capture._pid == os.getpid():
                capture.close()
        except Exception:  # noqa: BLE001 -- interpreter teardown: never raise from here
            pass
