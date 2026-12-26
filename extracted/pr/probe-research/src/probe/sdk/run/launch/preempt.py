"""SIGTERM: deliver what is queued, close every open run, then die of SIGTERM. The close is
``canceled`` when another process of this user on this machine sent it (`signal_sender`), else
``failed``/``terminated``, with who sent it when the kernel said (`Ending.facts`).

Managed jobs (SageMaker, Vertex, k8s, spot reclaim, ``docker stop``) SIGTERM then destroy the
container ~30 s later; Python's default ends the process with no ``finally``/atexit. Budget:
``PROBE_SIGTERM_FLUSH_SECONDS`` (default 20; ``0`` = off). Handler order, re-entrancy rules, the
stuck-in-C-call path, throwaway disks and forks: DESIGN.md.
"""

from __future__ import annotations

import _thread
import contextvars
import os
import queue
import signal
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from . import signal_sender as _sender
from .signal_sender import ray_job as _ray_job


ENV = "PROBE_SIGTERM_FLUSH_SECONDS"
DEFAULT_SECONDS = 20.0
#: What a shell reports for a process killed by SIGTERM, and what a PID 1 --
#: which the kernel will not kill with a default-action signal -- exits with.
EXIT_CODE = 128 + int(signal.SIGTERM)
#: The reason a SIGTERM close that is no stop on purpose records. Not "preempted": a SIGTERM alone never shows the
#: cloud took the machine (a launcher stopping its ranks sends the same one); the server says preempted only with
#: the cloud's notice on record.
REASON = "terminated"
#: What SDKs up to 0.838 recorded for the same close: read as `REASON` everywhere, forever (old runs, old clients).
LEGACY_REASON = "preempted"
#: Both: a `probe_finish.reason` that says this process's SIGTERM ended the run.
SIGTERM_REASONS = (REASON, LEGACY_REASON)
#: The reason a SIGTERM another local process of this user sent records.
STOPPED_REASON = "stopped"
#: Set by `probe exec` in its child: a folder where this process notes its verdict for the
#: launcher, which sees only the exit code (`read_exit_note`).
EXIT_NOTE_ENV = "PROBE_EXIT_NOTE"
#: The least a close that starts after the budget is spent still gets (the
#: late close of a chained handler that raised), so its status write can go.
LATE_CLOSE_FLOOR_SECONDS = 2.0
#: Kept back from the budget by the close on the worker thread, for the main
#: thread to put the default action back and die on time.
_EXIT_MARGIN_SECONDS = 0.5
#: The longest the handler lets an interrupted SDK call run on before closing
#: anyway (a quarter of the budget when that is less).
_SDK_GRACE_SECONDS = 2.0
#: How long the main thread has to answer the worker's re-signal before the
#: worker closes without it (`_close_unanswered`): running Python, it answers
#: within milliseconds; inside a C call it runs no handler until that returns.
_ANSWER_SECONDS = 0.5
#: How long dying spends forcing unsynced op files to disk: SIGTERM's default action is due.
_DIE_FLUSH_SECONDS = 1.0
#: The longest a note to stderr may take: a pipe nobody reads must not keep the process alive.
_NOTE_SECONDS = 0.5

_IDLE = "idle"
#: Another handler ran first and returned: its own stop is under way.
_GRACE = "grace"
#: The handler returned to let an interrupted SDK call finish first.
_DEFERRED = "deferred"
#: The close is running on the worker; the main thread waits for it.
_FLUSHING = "flushing"
#: A chained handler raised (or a grace's own stop closed every run): the
#: process ends its own way.
_UNWINDING = "unwinding"
_DYING = "dying"


@dataclass(frozen=True)
class Ending:
    """This process is ending because of a SIGTERM."""

    signum: int
    deadline: float
    #: 143 when this module ends the process; None while the process ends its
    #: own way (another handler raised, or is making its own stop).
    exit_code: int | None
    #: Who sent it, when the recorder was in front of the handler (`signal_sender`).
    sent: _sender.Sent | None = None
    #: The coding-agent session the sender ran in; recorded, never decides the status.
    session: str | None = None
    #: The sender's name (`signal_sender.read_name`: its command line's program, e.g. ``torchrun``) when it is this
    #: process's parent, read when the signal was handled.
    sender_name: str | None = None
    #: `ray job stop`: Ray's job supervisor sent it to this job's driver or a process under it (`ray_job`).
    is_ray_job_stop: bool = False

    @property
    def is_stopped_on_purpose(self) -> bool:
        """Another process of this user on this machine sent it
        (`Sent.is_another_local_process`), or `ray job stop` did (`is_ray_job_stop`)."""
        return self.is_ray_job_stop or (self.sent is not None and self.sent.is_another_local_process())

    def get_status(self) -> str:
        """The run's verdict: ``canceled`` when stopped on purpose, else ``failed``."""
        return "canceled" if self.is_stopped_on_purpose else "failed"

    def facts(self) -> dict[str, Any]:
        """What the close records on the run (``probe_finish``)."""
        facts: dict[str, Any] = {"reason": REASON, "signal": _signal_name(self.signum)}
        kind = self.sent.get_kind() if self.sent is not None else None
        if kind is not None:
            # Who sent it, so a reader can tell a launcher's stop from the platform's (`signal_sender.SenderKind`).
            facts["sender"] = kind.value
            facts["sender_pid"] = self.sent.pid
            if self.sender_name:
                facts["sender_name"] = self.sender_name
        if self.is_stopped_on_purpose:
            facts = {
                "reason": STOPPED_REASON,
                "signal": _signal_name(self.signum),
                "sender_pid": self.sent.pid,
            }
            if self.session:
                facts["session"] = self.session
        if self.exit_code is not None:
            facts["exit_code"] = self.exit_code
        return facts

    def close_timeout(self, requested: float) -> float:
        """A close's deadline under this ending: what it asked for, never past the budget -- except a close the process
        makes its own way, which keeps `LATE_CLOSE_FLOOR_SECONDS` for its status write."""
        left = self.deadline - time.monotonic()
        if self.exit_code is not None:
            bound = left - _EXIT_MARGIN_SECONDS
        else:
            bound = max(left, LATE_CLOSE_FLOOR_SECONDS)
        # Tenths: the close prints its timeout ("not delivered within 9.5s").
        return max(0.0, int(min(requested, bound) * 10) / 10)


class _State:
    def __init__(self) -> None:
        self.pid: int | None = None
        #: What SIGTERM did before ours: SIG_DFL, or a callable to chain.
        self.previous: Any = signal.SIG_DFL
        self.budget = DEFAULT_SECONDS
        self.phase = _IDLE
        self.ending: Ending | None = None
        #: Set while ours calls the chained handler: a chain that holds ours in
        #: turn (Lightning's composed handler, ours re-wrapped by a later
        #: `init`) must not recurse into it.
        self.in_previous = False
        self.commands: queue.SimpleQueue | None = None
        self.worker: threading.Thread | None = None
        self.main_ident: int | None = None
        #: The handler installed when the grace began: the worker re-signals
        #: only through it (or ours), never into a handler set since.
        self.grace_handler: Any = None
        self.defer_frame: Any = None
        self.defer_until = 0.0
        self.saved_profile: Any = None
        #: The worker re-signalled the main thread (not a signal from outside).
        self.forced = False
        self.ctx: contextvars.Context | None = None
        self.done = threading.Event()
        self.close_finished = False
        #: A heartbeat asked for the sender recorder to be put back (`install_sender`).
        self.is_sender_stale = False


_state = _State()
#: What a SIGTERM that ends an open run says first (`add_ending_note`).
_ending_notes: list[Callable[[], str | None]] = []
#: What a SIGTERM close does after the run's close (`add_closing_step`).
_closing_steps: list[Callable[[], None]] = []


def _signal_name(signum: int) -> str:
    try:
        return signal.Signals(signum).name
    except ValueError:
        return str(signum)


def budget_seconds() -> float:
    """``PROBE_SIGTERM_FLUSH_SECONDS``: the default when unset or unreadable,
    0 (off) when zero or negative."""
    raw = (os.environ.get(ENV) or "").strip()
    if not raw:
        return DEFAULT_SECONDS
    try:
        value = float(raw)
    except ValueError:
        return DEFAULT_SECONDS
    if value != value:  # NaN
        return DEFAULT_SECONDS
    return max(0.0, value)


def _close_reserve(budget: float) -> float:
    """What a grace leaves for ours to close in, if the process's own stop
    has not closed the run by then: a quarter of the budget, at least the
    smaller of 5 s and half of it."""
    return max(0.25 * budget, min(5.0, 0.5 * budget))


def ending() -> Ending | None:
    """How this process is ending, when a SIGTERM decided it; else None."""
    st = _state
    if st.pid != os.getpid():
        return None
    return st.ending


def is_watching() -> bool:  # ours is SIGTERM's handler, for a run open in this process
    return _state.pid == os.getpid() and _state.commands is not None


def add_ending_note(make_note: Callable[[], str | None]) -> Callable[[], None]:
    """Have a SIGTERM that ends an open run print ``make_note()``'s line (None: nothing) to stderr, before ours
    closes and before it chains to a handler set first (Harbor's `_handle_sigterm` raises `KeyboardInterrupt`).
    It runs inside the signal handler: no lock, no I/O. Returns the call that takes it back."""
    _ending_notes.append(make_note)

    def remove() -> None:
        if make_note in _ending_notes:
            _ending_notes.remove(make_note)

    return remove


def add_closing_step(step: Callable[[], None]) -> Callable[[], None]:
    """Have a SIGTERM that closes the run call ``step()`` on the close's thread, after the close and its flush: the
    default action skips atexit. The process still dies at the close's deadline, so a step never holds it. Returns
    the call that takes it back."""
    _closing_steps.append(step)

    def remove() -> None:
        if step in _closing_steps:
            _closing_steps.remove(step)

    return remove


def _say_ending_notes() -> None:
    for make_note in list(_ending_notes):
        try:
            text = make_note()
        except Exception:  # noqa: BLE001 -- a note never stops the close
            continue
        if text:
            _note(text.rstrip("\n") + "\n")


# -- install / take down ---------------------------------------------------------


def install() -> bool:
    """Put ours in front of SIGTERM for the run that just opened. Main thread
    only; never raises. True when ours is the handler afterwards.

    Ours goes in when SIGTERM has its default action, or a Python handler to
    chain (it runs first). An ignored SIGTERM (SIG_IGN) stays ignored, and a
    handler set outside Python (``getsignal`` is None) cannot be chained, so
    both are left alone."""
    try:
        return _install()
    except Exception:  # noqa: BLE001 -- a run's open never fails over this
        return False


def _install() -> bool:
    budget = budget_seconds()
    if budget <= 0 or os.name != "posix":
        return False
    if threading.current_thread() is not threading.main_thread():
        return _is_installed_elsewhere()
    pid = os.getpid()
    if _state.pid != pid:
        # A forked child opening a run of its own: nothing of the parent's
        # state (its worker thread did not survive the fork) is ours, except
        # what an inherited handler of ours chains to.
        inherited = signal.getsignal(signal.SIGTERM) is _on_sigterm
        previous = _state.previous
        _reset(pid)
        if inherited:
            _state.previous = previous
    st = _state
    if st.phase != _IDLE:
        return False
    current = signal.getsignal(signal.SIGTERM)
    if current is not _on_sigterm and (current is None or current == signal.SIG_IGN):
        return False
    _prepare()
    if current is not _on_sigterm:
        st.previous = current  # SIG_DFL, or theirs to run first
    st.budget = budget
    st.main_ident = threading.main_thread().ident
    if st.worker is None or not st.worker.is_alive():
        st.commands = queue.SimpleQueue()
        st.worker = threading.Thread(
            target=_worker, args=(st.commands,), name="probe-sigterm", daemon=True
        )
        st.worker.start()
    if current is not _on_sigterm:
        signal.signal(signal.SIGTERM, _on_sigterm)
    install_sender()
    return True


def _is_installed_elsewhere() -> bool:
    """A run opening off the main thread, where no handler can be installed (S8): True when ours is
    already SIGTERM's (the main thread put it in, and it closes every open run). Else, when SIGTERM would
    end the process outright (its default action), say so once: the run is left open for the server's
    reaper. A Python handler of someone else's ends the process its own way (Ray's), and the exit hooks
    close the run then."""
    global _is_off_main_warned
    current = signal.getsignal(signal.SIGTERM)
    if current is _on_sigterm and _state.pid == os.getpid():
        return True
    if current == signal.SIG_DFL and not _is_off_main_warned:
        _is_off_main_warned = True
        from ....foundation.safe_warn import safe_warn

        safe_warn.warn(
            "probe: this run was opened off the main thread, so a SIGTERM (a preemption, `docker stop`, a pod "
            "deleted) ends this process without closing it: the run is reaped as crashed and what is still "
            "queued waits for a Probe service or the next `probe` command here. Open it on the main thread to have it closed then.",
            stacklevel=4,
        )
    return False


#: The off-main-thread warning was said (once per process).
_is_off_main_warned = False


def install_sender() -> None:
    """Put the sender recorder back in front of SIGTERM: a later ``signal.signal`` (Lightning's
    ``fit()``) puts CPython's own handler back over it. Main thread only, where every
    ``signal.signal`` runs: from another thread it races one setting SIG_DFL, and CPython then
    drops SIGTERM. At install, and on the first `run_first` after each heartbeat marked it
    stale. Never raises."""
    try:
        st = _state
        if threading.get_ident() != threading.main_thread().ident:
            return
        st.is_sender_stale = False
        if st.pid != os.getpid() or st.phase != _IDLE:
            return
        if not callable(signal.getsignal(signal.SIGTERM)):
            return
        recorder = _sender.load_sender()
        if recorder is not None:
            recorder.install(signal.SIGTERM)
    except Exception:  # noqa: BLE001 -- the sender is evidence, never a reason a run fails
        pass


def mark_sender_stale() -> None:
    """From the heartbeat (any thread): the recorder may have been displaced since; the next
    `run_first` on the main thread puts it back."""
    _state.is_sender_stale = True


def uninstall() -> None:
    """The last open run closed: give SIGTERM back what it had -- only while
    ours is still the handler (one installed after the run opened stays).
    Main thread only; never raises."""
    try:
        st = _state
        if st.pid != os.getpid() or st.phase != _IDLE:
            return
        if threading.current_thread() is not threading.main_thread():
            return
        if signal.getsignal(signal.SIGTERM) is _on_sigterm:
            previous = st.previous
            signal.signal(signal.SIGTERM, previous if previous is not None else signal.SIG_DFL)
        # `previous` is kept: a handler that composed ours (Lightning) may put
        # ours back, and a SIGTERM then still reaches what ours chains to.
        if st.commands is not None:
            st.commands.put(("stop",))
        st.worker = None
        st.commands = None
    except Exception:  # noqa: BLE001 -- a close never fails over this
        pass


def run_first() -> None:
    """Put ours FIRST in a handler that composed ours after its own.

    Lightning installs its SIGTERM handler after ``probe.init`` and composes
    the one it found -- ours -- LAST, behind its notifier (``_HandlersCompose``,
    whose ``signal_handlers`` it calls in order). Lightning 2.6's notifier
    BROADCASTS from inside the handler, a collective the other ranks join only
    if they got SIGTERM too: when one node alone is preempted (its pod
    deleted), rank 0's main thread blocks in it for good, and ours never ran
    (the 7-day soak's finding F2: the run stayed ``running``). First in that
    list, ours starts the budget and arms the worker before theirs runs, and
    `_close_unanswered` closes the run when theirs never returns.

    Called on every `Run.log` (the first SDK code to run once a fit is under
    way), so it must stay cheap: one ``getsignal`` when ours is the handler or
    nothing composed it. Main thread only (a handler runs there, so the list
    is never reordered under it); never raises."""
    try:
        if _state.is_sender_stale:
            install_sender()
        current = signal.getsignal(signal.SIGTERM)
        if current is _on_sigterm or current is None:
            return
        handlers = getattr(current, "signal_handlers", None)
        if type(handlers) is not list or not handlers or handlers[0] is _on_sigterm:
            return
        st = _state
        if (
            _on_sigterm not in handlers
            or st.phase != _IDLE
            or st.pid != os.getpid()
            or threading.get_ident() != st.main_ident
        ):
            return
        handlers[:] = [_on_sigterm, *(h for h in handlers if h is not _on_sigterm)]
    except Exception:  # noqa: BLE001 -- a log never fails over this
        pass


def _reset(pid: int | None = None) -> None:
    """Fresh state (a forked child, or a test)."""
    global _state
    if pid is None or _state.pid is not None:  # a test, or a forked child: never the parent's (its launch tokens)
        _closing_steps.clear()
    _state = _State()
    _state.pid = pid


def _prepare() -> None:
    """Import now what the close imports later: a first import inside a
    handler, or at interpreter exit, is where the #2083 regression came from."""
    from ... import diagnostics, fluent, run  # noqa: F401
    from . import ephemeral  # noqa: F401
    from ... import agent_session  # noqa: F401 -- `read_session` runs inside the handler
    from ...delivery import transport  # noqa: F401
    from ....foundation.safe_warn import safe_warn  # noqa: F401

    global _CLOSE_CODES, _fluent
    _fluent = fluent
    if not _CLOSE_CODES:
        _CLOSE_CODES = frozenset({run.Run.finish.__code__})


# -- the handler -----------------------------------------------------------------


def _on_sigterm(signum: int, frame: Any) -> None:
    st = _state
    # Directly from the signal, `frame` is our caller; from a composing
    # handler (Lightning's, which calls the one it found), that handler is.
    composed = sys._getframe(1) is not frame
    if st.pid != os.getpid():
        # A forked child that opened no run: the handler we replaced decides.
        _as_before(signum, frame, composed)
        return
    if st.in_previous:
        # Called back by the chained handler itself (a composed handler that
        # holds ours): ours runs once, after it returns.
        return
    phase = st.phase
    if phase in (_FLUSHING, _DYING):
        return  # already ending; the deadline bounds it
    if phase == _UNWINDING:
        _as_before(signum, frame, composed)
        return
    if phase == _DEFERRED:
        if st.forced or time.monotonic() >= st.defer_until:
            st.forced = False
            _take_over()
        return
    if phase == _GRACE:
        if not st.forced:
            # Another SIGTERM from outside while their stop is under way:
            # theirs hears it again, as it would without us.
            if callable(st.previous):
                _call_previous(signum, frame)
            return
        st.forced = False
        _close_now(frame)
        return
    fluent = _fluent
    if fluent is None or not fluent._has_open_run():
        _as_before(signum, frame, composed)
        return
    deadline = time.monotonic() + st.budget
    sent, session, sender_name = _read_sender()
    is_ray_stop = _ray_job.is_ray_job_stop(sent)
    if callable(st.previous) or composed:
        # Theirs has a stop of its own to make: the one we chain (about to
        # run), or the one that composed ours (it ran, or runs after ours).
        # Mark the run terminated and give that stop until our reserve --
        # armed BEFORE theirs runs, so a handler of theirs that never returns
        # (stuck in a C call) still ends in our close (`_close_unanswered`).
        _grace(signum, deadline, sent, session, sender_name, is_ray_job_stop=is_ray_stop)
        _say_ending_notes()
        if callable(st.previous):
            try:
                _call_previous(signum, frame)
            except BaseException:
                # Theirs ends the process its own way; the close on the way out
                # (with-block exit, a finally, atexit) makes it failed/terminated.
                st.phase = _UNWINDING
                raise
        return
    st.ending = Ending(signum, deadline, EXIT_CODE, sent, session, sender_name, is_ray_job_stop=is_ray_stop)
    _write_exit_note(st.ending)
    _say_ending_notes()
    _close_now(frame)


def _read_sender() -> tuple[_sender.Sent | None, str | None, str | None]:
    """Who sent the SIGTERM being handled, the agent session it ran in (a stop on purpose) and its name (this
    process's parent, e.g. ``torchrun``). Read once, when the ending is decided: the worker's own re-signals later
    name this process, and a launcher may be gone by the close. Never raises."""
    try:
        recorder = _sender.load_sender()
        sent = recorder.read_last(signal.SIGTERM) if recorder is not None else None
        if sent is None:
            return None, None, None
        if sent.is_another_local_process():
            return sent, _sender.read_session(sent.pid), None
        if sent.get_kind() is _sender.SenderKind.PARENT:
            return sent, None, _sender.read_name(sent.pid)
        return sent, None, None
    except Exception:  # noqa: BLE001 -- an unknown sender is today's behaviour
        return None, None, None


def _write_exit_note(ending_: Ending) -> None:
    """Tell a `probe exec` launcher (`EXIT_NOTE_ENV`) this process's verdict: it sees only -15.
    One file per process, named by pid, so a grandchild never overwrites its parent's. Only into
    a folder that is this user's alone, never through a link: a process that outlived its
    launcher may find the name taken by someone else. Plain syscalls (the handler's frame may
    hold any lock); never raises."""
    folder = os.environ.get(EXIT_NOTE_ENV)
    if not folder:
        return
    try:
        data = f"{os.getppid()} {ending_.get_status()}\n".encode()
        folder_fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            info = os.fstat(folder_fd)
            if info.st_uid != os.geteuid() or info.st_mode & 0o077:
                return
            flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW
            fd = os.open(f"{os.getpid()}.note", flags, 0o600, dir_fd=folder_fd)
            try:
                os.write(fd, data)
            finally:
                os.close(fd)
        finally:
            os.close(folder_fd)
    except Exception:  # noqa: BLE001 -- without a note the launcher keeps `failed`
        pass


def read_exit_note(folder: str) -> str | None:
    """The verdict this launcher's direct child noted in ``folder`` (`_write_exit_note`): the note
    whose writer's parent is this process."""
    try:
        names = os.listdir(folder)
    except Exception:  # noqa: BLE001 -- no folder is no note
        return None
    for name in names:
        pid, _, suffix = name.partition(".")
        if suffix != "note" or not pid.isdigit():
            continue
        try:
            fd = os.open(os.path.join(folder, name), os.O_RDONLY | os.O_NOFOLLOW)
            try:
                text = os.read(fd, 256).decode("ascii")
            finally:
                os.close(fd)
            parent, _, status = text.strip().partition(" ")
        except Exception:  # noqa: BLE001 -- an unreadable note is no note
            continue
        if parent == str(os.getpid()) and status in ("canceled", "failed"):
            return status
    return None


def _grace(
    signum: int,
    deadline: float,
    sent: _sender.Sent | None = None,
    session: str | None = None,
    sender_name: str | None = None,
    is_ray_job_stop: bool = False,
) -> None:
    st = _state
    st.ending = Ending(signum, deadline, None, sent, session, sender_name, is_ray_job_stop=is_ray_job_stop)
    _write_exit_note(st.ending)
    st.phase = _GRACE
    st.grace_handler = signal.getsignal(signal.SIGTERM)
    # This thread's context, for a close the worker makes without it.
    st.ctx = contextvars.copy_context()
    if st.commands is not None:
        st.commands.put(("wake", deadline - _close_reserve(st.budget)))


def _call_previous(signum: int, frame: Any) -> None:
    st = _state
    st.in_previous = True
    try:
        st.previous(signum, frame)
    finally:
        st.in_previous = False


def _as_before(signum: int, frame: Any, composed: bool) -> None:
    """What SIGTERM did before ours: the chained handler, else the default --
    unless a composing handler called ours, which is then what handles it
    (the default was never its to run)."""
    if callable(_state.previous):
        _call_previous(signum, frame)
        return
    if not composed:
        _die(quiet=True)


def _close_now(frame: Any) -> None:
    """Close and die -- once the main thread is out of the SDK."""
    st = _state
    if not _fluent._has_open_run():
        # A grace whose own stop already closed everything: theirs goes on.
        st.phase = _UNWINDING
        return
    if st.ending is None:
        st.ending = Ending(signal.SIGTERM, time.monotonic() + st.budget, EXIT_CODE)
    elif st.ending.exit_code is None:
        # The grace ran out: from here this module ends the process.
        st.ending = replace(st.ending, exit_code=EXIT_CODE)
    boundary, closing = _sdk_boundary(frame)
    if boundary is not None:
        _defer(boundary, closing)
        return
    _take_over()


# -- let an interrupted SDK call finish first ------------------------------------

#: The `probe` package root, read from the top package (not by counting parents of this file).
_SDK_ROOT = os.path.dirname(os.path.abspath(sys.modules[__name__.partition(".")[0]].__file__)) + os.sep
_CLOSE_CODES: frozenset = frozenset()
#: `probe.sdk.fluent`, bound by `_prepare` so the handler imports nothing.
_fluent: Any = None


def _sdk_boundary(frame: Any) -> tuple[Any, bool]:
    """The OUTERMOST frame of the ``probe`` package on the main thread's
    stack, and whether a close (`Run.finish`) is among them; (None, False)
    when the SDK is nowhere on it.

    The whole stack, not only its top: the frame the signal interrupted may be
    a library the SDK called (httpx, json, os) or a user's object it is
    converting, with the lock-holding SDK frame below it. Once the outermost
    SDK frame returns, no SDK frame is left to hold anything."""
    boundary = None
    closing = False
    f = frame
    while f is not None:
        code = f.f_code
        if code.co_filename.startswith(_SDK_ROOT):
            boundary = f
            if code in _CLOSE_CODES:
                closing = True
        f = f.f_back
    return boundary, closing


def _defer(boundary: Any, closing: bool) -> None:
    st = _state
    now = time.monotonic()
    deadline = st.ending.deadline if st.ending is not None else now
    # A close already running is doing what we would: it gets the budget.
    grace = (deadline - now) if closing else min(_SDK_GRACE_SECONDS, 0.25 * st.budget)
    st.phase = _DEFERRED
    st.defer_frame = boundary
    st.defer_until = now + grace
    st.saved_profile = sys.getprofile()
    sys.setprofile(_profile_hook)
    # This thread's context, as `_grace` keeps it: the delivery this wake may start reads its run.
    st.ctx = contextvars.copy_context()
    if st.commands is not None:
        st.commands.put(("wake", st.defer_until))


def _profile_hook(frame: Any, event: str, arg: Any) -> None:
    st = _state
    if event != "return" or frame is not st.defer_frame:
        return
    st.defer_frame = None
    sys.setprofile(st.saved_profile)
    st.saved_profile = None
    if st.phase == _DEFERRED:
        _take_over()


# -- close on the worker, then die -----------------------------------------------


def _take_over() -> None:
    """On the main thread, outside any SDK frame (or out of time for one):
    close on the worker, wait at most until the deadline, then die."""
    st = _state
    if st.phase not in (_IDLE, _GRACE, _DEFERRED):
        return
    st.phase = _FLUSHING
    _ignore_sigint()
    if st.defer_frame is not None:
        st.defer_frame = None
        try:
            sys.setprofile(st.saved_profile)
        except Exception:  # noqa: BLE001
            pass
    deadline = st.ending.deadline if st.ending is not None else time.monotonic()
    if st.commands is not None and deadline - time.monotonic() > _EXIT_MARGIN_SECONDS:
        st.ctx = contextvars.copy_context()
        st.commands.put(("close",))
        # Every other signal meanwhile -- a parent's death signal (SIGINT
        # under torch), a Ctrl-C -- is absorbed: the deadline bounds the wait.
        while not st.done.is_set():
            left = deadline - time.monotonic()
            if left <= 0:
                break
            try:
                st.done.wait(left)
            except BaseException:  # noqa: BLE001
                continue
    if not st.close_finished:
        _note(
            f"probe: SIGTERM: the run could not be closed within {st.budget:g}s "
            f"({ENV}); exiting -- what did not go out is left to the outbox and the "
            "server's reaper\n"
        )
    _die()


def _worker(commands: queue.SimpleQueue) -> None:
    """Pre-started at install: a thread the handler starts may wait on `threading`'s lock
    until the handler returns (DESIGN.md, RE-ENTRANCY). Wakes the
    main thread when a grace or a deferral runs out, and runs the close --
    by itself when the main thread does not answer that wake."""
    wake_at: float | None = None
    asked = False
    is_delivery_started = False
    while True:
        timeout = None if wake_at is None else max(0.0, wake_at - time.monotonic())
        try:
            command = commands.get(timeout=timeout)
        except queue.Empty:
            wake_at = None
            if asked:
                asked = False
                if _unanswered():
                    _close_unanswered()
                    return
            elif _wake_main():
                asked = True
                wake_at = time.monotonic() + _ANSWER_SECONDS
            continue
        kind = command[0]
        if kind == "stop":
            return
        if kind == "wake":
            wake_at, asked = command[1], False
            if not is_delivery_started:
                is_delivery_started = True
                _start_delivery()
            continue
        if kind == "close":
            _close()
            return


def _start_delivery() -> None:
    """A grace or a deferral began: the close is seconds away, so its delivery starts now
    (`fluent._start_delivery_for_preemption`), not inside the close's last seconds (T16j). On a
    raw thread nothing waits for: it may block on what the interrupted main thread holds, or on
    the service's start. In a copy of the main thread's context (its bound run), never the one
    `_close` enters: one context cannot be entered by two threads."""
    context = _state.ctx
    fluent = _fluent

    def run() -> None:
        try:
            start = fluent._start_delivery_for_preemption
            if context is not None:
                context.copy().run(start)
            else:
                start()
        except BaseException:  # noqa: BLE001 -- said nowhere: stderr's lock may be held
            pass

    try:
        _thread.start_new_thread(run, ())
    except BaseException:  # noqa: BLE001 -- no thread to be had: the close kicks delivery itself
        pass


def _wake_main() -> bool:
    """Re-signal the main thread so the handler runs again -- a real signal,
    so a blocking call there is interrupted. Only into ours, or the handler
    that composed ours when the grace began. True when it re-signalled."""
    st = _state
    if st.phase not in (_GRACE, _DEFERRED) or not st.main_ident:
        return False
    try:
        current = signal.getsignal(signal.SIGTERM)
        if current is _on_sigterm or (st.phase == _GRACE and current is st.grace_handler):
            st.forced = True
            signal.pthread_kill(st.main_ident, signal.SIGTERM)
            return True
    except Exception:  # noqa: BLE001
        pass
    return False


def _unanswered() -> bool:
    """The main thread has not run the handler since the worker re-signalled
    it: the handler clears ``forced`` and moves the phase on."""
    st = _state
    return st.forced and st.phase in (_GRACE, _DEFERRED)


def _close_unanswered() -> None:
    """The main thread did not answer: it is inside a C call -- a collective
    whose peers never join (Lightning 2.6 broadcasts from its SIGTERM handler,
    and a node preempted alone has no peer in it), a hung syscall -- and runs
    no Python handler until that returns. So the close goes ahead without it,
    on a thread of its own waited for until the deadline (it may block on what
    the stuck thread holds: the journal's append lock around an inline fsync),
    and this thread ends the process when it is done or out of time: nothing
    on the main thread can."""
    st = _state
    st.phase = _FLUSHING
    st.forced = False
    ending_ = st.ending
    if ending_ is not None and ending_.exit_code is None:
        st.ending = replace(ending_, exit_code=EXIT_CODE)
    deadline = st.ending.deadline if st.ending is not None else time.monotonic() + _DIE_FLUSH_SECONDS
    # No thread to be had: no close, rather than one that may block the only thread that can
    # end the process (the run is left to the outbox and the server's reaper).
    _run_until(_close, deadline)
    _note(
        "probe: SIGTERM: the main thread is stuck in a call that runs no signal handler; "
        + ("closed the run from another thread" if st.close_finished else
           f"the run could not be closed within {st.budget:g}s ({ENV})")
        + "; exiting\n"
    )
    # No flush, no default action: the main thread may hold the streams'
    # locks, and only the main thread may set a signal's action.
    os._exit(EXIT_CODE)


def _close() -> None:
    st = _state
    try:
        ctx = st.ctx if st.ctx is not None else contextvars.copy_context()
        ctx.run(_close_runs)
        st.close_finished = True
    except BaseException:  # noqa: BLE001 -- the main thread dies on time regardless
        pass
    finally:
        # Within the close's deadline, never past it (review of #3785, C2). On this thread: the
        # handler waiting for the close may hold `threading`'s lock, which a thread's start
        # waits on. A stalled fsync holds only this thread: the main thread dies at the
        # deadline, and `_close_unanswered` waits for this close no longer.
        ending_ = st.ending
        _flush_journal(
            deadline=ending_.deadline if ending_ is not None else time.monotonic() + _DIE_FLUSH_SECONDS
        )
        for step in list(_closing_steps):
            try:
                step()
            except BaseException:  # noqa: BLE001 -- a step never stops the ending
                pass
        st.done.set()


def _close_runs() -> None:
    from ....foundation.safe_warn import safe_warn
    from ...delivery.transport.deadlines import fresh_deadline_scope

    ending_ = _state.ending
    deadline = ending_.deadline if ending_ is not None else time.monotonic()
    # The main thread's context may carry a deadline of its own (a close it
    # was in): ours replaces it. And the main thread may hold sys.stdout's or
    # sys.stderr's lock (see RE-ENTRANCY): this thread keeps off both.
    with fresh_deadline_scope(deadline), safe_warn.streams_off_limits():
        _fluent._close_for_preemption()


def _flush_journal(*, deadline: float | None, wait: bool = True) -> None:
    """Force the ops `log()` left to the journal flusher to disk, starting no fsync after
    ``deadline``; ``wait=False`` never waits for a flush the main thread was interrupted in
    (review of #3785, C1). Never imports (the main thread may hold the import lock): a process that never
    loaded the flusher has none."""
    flusher = sys.modules.get("probe.sdk.delivery.journal.flusher")
    if flusher is not None:
        flusher.flush_journal(deadline=deadline, wait=wait)


def _run_until(work: Callable[[], object], deadline: float) -> None:
    """``work`` on a thread of its own, waited for until ``deadline`` (monotonic) whatever signal
    lands meanwhile. A raw `_thread` thread: `Thread.start()` waits, with no timeout, on
    `threading`'s limbo lock, which the frame a SIGTERM interrupted may hold (DESIGN.md,
    RE-ENTRANCY). No thread to be had: nothing runs."""
    done = threading.Event()

    def run() -> None:
        try:
            work()
        except BaseException:  # noqa: BLE001 -- said nowhere: stderr's lock may be held
            pass
        finally:
            done.set()

    try:
        _thread.start_new_thread(run, ())
    except Exception:  # noqa: BLE001 -- no thread to be had
        return
    except BaseException:  # noqa: BLE001 -- a Ctrl-C inside `start()`: the thread may run; wait for it
        pass
    while not done.is_set():
        left = deadline - time.monotonic()
        if left <= 0:
            break
        try:
            done.wait(left)
        except BaseException:  # noqa: BLE001 -- see the docstring
            continue


def _flush_journal_bounded(deadline: float) -> None:
    """The dying flush, on a thread of its own waited for until ``deadline`` (`_run_until`): an
    fsync a stalled disk never answers (a hung network mount) cannot keep the default action from
    ending the process, and that thread ends with it (final review of #3794). No thread to be
    had: no flush, rather than an fsync on the thread that must end the process."""
    _run_until(lambda: _flush_journal(deadline=deadline, wait=False), deadline)


def _note(message: str) -> None:
    """Straight to fd 2 (the interrupted frame may hold ``sys.stderr``'s lock), waited for at most
    `_NOTE_SECONDS`: a stderr pipe nobody reads blocks the write, and this may be the thread that
    must end the process."""
    data = message.encode("utf-8", "replace")
    _run_until(lambda: os.write(2, data), time.monotonic() + _NOTE_SECONDS)


def _flush_streams() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except Exception:  # noqa: BLE001 -- a stream already closed, or gone
            pass


def _ignore_sigint() -> None:
    """From here the process dies of SIGTERM: a SIGINT (a Ctrl-C, torch's parent death signal)
    would raise KeyboardInterrupt at whatever bytecode it lands on and unwind it instead, and a
    process past `_FLUSHING` ignores every later SIGTERM. Main thread only, as every caller is."""
    try:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
    except BaseException:  # noqa: BLE001
        pass


def _die(*, quiet: bool = False) -> None:
    """End the process as SIGTERM's default action would."""
    st = _state
    st.phase = _DYING
    _ignore_sigint()
    # The default action skips atexit: ops `log()` left to the flusher go to disk here, without
    # waiting for a flush the signal interrupted (it may be this thread's: review of #3785, C1),
    # and for at most `_DIE_FLUSH_SECONDS` however long the disk takes.
    _flush_journal_bounded(time.monotonic() + _DIE_FLUSH_SECONDS)
    try:
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
    except BaseException:  # noqa: BLE001
        pass
    if not quiet:
        # Waited for at most `_NOTE_SECONDS`, as a note is: a pipe nobody reads, or a lock the
        # interrupted frame holds, would keep the flush, and this thread, from ever returning.
        _run_until(_flush_streams, time.monotonic() + _NOTE_SECONDS)
    try:
        signal.raise_signal(signal.SIGTERM)
    except BaseException:  # noqa: BLE001
        pass
    # Still here: a PID 1 (the kernel drops a default-action signal it sends
    # itself) or SIGTERM blocked. Exit with what a shell reports for it.
    os._exit(EXIT_CODE)
