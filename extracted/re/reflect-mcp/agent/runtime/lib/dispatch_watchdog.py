# @scry.entry
# id: code.dispatch-watchdog~eb56f098
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:watchdog"
#   - "watchdog"
#   - "topic:locking"
#   - "locking"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   Watchdog for reflect-dispatch. A dispatch run has a hard deadline
#   (REFLECT_DISPATCH_DEADLINE, default 300 s): when it expires the run
#   logs "dispatch-tick deadline exceeded" with the phase it was in and
#   every thread's stack, then exits so the flock is released. A C-level
#   faulthandler timer 30 s later is the backstop if the Python handler
#   cannot run. The singleton lock records "pid start_epoch"; a later tick
#   that finds the lock held by a reflect-dispatch older than deadline +
#   60 s kills it and takes the lock ("dispatch-lock-takeover").
#   Also: dispatcher hang, dispatch stall, hung dispatcher, stale lock
#   takeover, /tmp/reflect-dispatch.lock, dispatch-tick-skip, run deadline,
#   SIGALRM, faulthandler dump_traceback_later, set_phase, ep_poll hang,
#   2026-12-17 58-minute hang.
# rationale: >
#   On 2026-12-17 one dispatch run hung for 58 minutes holding the
#   singleton lock, so every later tick skipped and no track was routed or
#   woken. A hung run must not be able to stall dispatch.
# applies: >
#   debugging dispatch-tick-skip lines, changing the dispatch lock,
#   adding a slow step to reflect-dispatch, tuning the dispatch deadline
# seeded_questions:
#   - "What stops a hung reflect-dispatch from blocking every tick?"
#   - "dispatch-tick deadline exceeded"
#   - "dispatch-lock-takeover stale holder"
#   - "How long may a dispatch run take?"
# @scry.entry.end
"""Deadline and lock takeover for reflect-dispatch.

Two independent guards, so a hung run can never stall dispatch:

1. ``arm_deadline``: SIGALRM after ``deadline_s``. The handler writes one
   ``dispatch-tick deadline exceeded`` line naming the current phase
   (``set_phase``), dumps every thread's stack, and ``os._exit``s. The
   kernel then releases the flock. ``faulthandler.dump_traceback_later``
   fires 30 s later as a backstop, from a C thread that needs no GIL.
2. ``acquire_lock``: the lock file holds ``"<pid> <start_epoch>"``. If the
   flock is busy and the holder is a reflect-dispatch older than
   ``stale_after_s``, the holder is killed and the lock is taken over.
"""
from __future__ import annotations

import faulthandler
import fcntl
import os
import signal
import sys
import time
from pathlib import Path
from typing import IO, Optional

# Bound for one dispatch run. Healthy runs finish in under a minute; the
# slowest legitimate runs seen 2026-12-14..17 spanned ~5 minutes (planner
# LLM calls plus per-process tick waits). 300 s leaves room for a slow
# planning pass while capping a hang at five skipped ticks.
DEFAULT_DEADLINE_S = 300
# Extra margin before a later tick may kill the holder: the holder's own
# deadline (plus its 30 s faulthandler backstop) should fire first.
TAKEOVER_MARGIN_S = 60
_BACKSTOP_EXTRA_S = 30

_EXIT_CODE = 3

_phase = "startup"
_started = time.time()


def deadline_seconds() -> int:
    raw = os.environ.get("REFLECT_DISPATCH_DEADLINE", "")
    try:
        v = int(raw)
        if v > 0:
            return v
    except ValueError:
        pass
    return DEFAULT_DEADLINE_S


def set_phase(phase: str) -> None:
    """Record what the run is doing now; named in the deadline log line."""
    global _phase
    _phase = phase


def current_phase() -> str:
    return _phase


# Text added to the deadline log: the dispatcher sets a function that
# returns the tick's phase timings so far (tick_phases.PhaseTimer.line).
_deadline_note = None


def set_deadline_note(fn) -> None:
    """Set (or clear, with None) the function whose text the deadline
    handler prints after its own line."""
    global _deadline_note
    _deadline_note = fn


def _ts() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _write(fd: int, text: str) -> None:
    try:
        os.write(fd, text.encode("utf-8", "replace"))
    except OSError:
        pass


def _on_deadline(signum, frame) -> None:  # noqa: ARG001
    elapsed = int(time.time() - _started)
    # Flush what is already buffered so earlier progress lines survive.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except Exception:  # noqa: BLE001 (reentrant flush, closed stream)
            pass
    _write(
        1,
        f"{_ts()} dispatch-tick deadline exceeded after {elapsed}s "
        f"(pid {os.getpid()}); waiting on: {_phase}; exiting\n",
    )
    if _deadline_note is not None:
        try:
            _write(1, f"{_ts()} dispatch-tick-phases at-deadline "
                      f"{_deadline_note()}\n")
        except Exception:  # noqa: BLE001
            pass
    _write(2, f"{_ts()} dispatch-tick deadline: thread stacks follow\n")
    try:
        faulthandler.dump_traceback(file=sys.stderr, all_threads=True)
    except Exception:  # noqa: BLE001
        pass
    os._exit(_EXIT_CODE)


def arm_deadline(deadline_s: Optional[int] = None) -> int:
    """Start the run deadline. Returns the bound in seconds."""
    global _started
    bound = deadline_s if deadline_s is not None else deadline_seconds()
    _started = time.time()
    signal.signal(signal.SIGALRM, _on_deadline)
    signal.alarm(bound)
    try:
        faulthandler.dump_traceback_later(
            bound + _BACKSTOP_EXTRA_S, exit=True, file=sys.stderr
        )
    except Exception:  # noqa: BLE001
        pass
    return bound


def disarm_deadline() -> None:
    signal.alarm(0)
    try:
        faulthandler.cancel_dump_traceback_later()
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------
# Lock with stale-holder takeover
# ---------------------------------------------------------------------------

def _read_holder(path: Path) -> tuple[Optional[int], Optional[float]]:
    try:
        parts = path.read_text(encoding="utf-8").split()
        return int(parts[0]), float(parts[1])
    except Exception:  # noqa: BLE001
        return None, None


def _is_dispatcher(pid: int) -> bool:
    """True if pid is alive and its cmdline looks like reflect-dispatch."""
    try:
        raw = Path(f"/proc/{pid}/cmdline").read_bytes()
    except OSError:
        return False
    # Match argv elements, not substrings: other programs can mention the
    # lock path (/tmp/reflect-dispatch.lock) in their arguments.
    argv = [a.decode("utf-8", "replace") for a in raw.split(b"\0") if a]
    for i, arg in enumerate(argv[:3]):
        if os.path.basename(arg) == "reflect-dispatch":
            return True
        if arg == "-m" and i + 1 < len(argv) and \
                argv[i + 1] == "agent.runtime.dispatch":
            return True
    return False


def _try_flock(fh: IO) -> bool:
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except BlockingIOError:
        return False


def _stamp(fh: IO) -> None:
    fh.seek(0)
    fh.truncate()
    fh.write(f"{os.getpid()} {time.time():.0f}\n")
    fh.flush()


def acquire_lock(
    path: Path,
    stale_after_s: float,
    log: Optional[IO] = None,
) -> Optional[IO]:
    """Take the singleton lock, killing a stale holder if needed.

    Returns the open lock file (keep it open for the run) or None when a
    healthy run holds the lock. Raises OSError if the file cannot be
    opened; the caller decides whether to run without a lock.
    """
    log = log if log is not None else sys.stdout
    # "a+" never truncates: the holder's pid/start stamp must survive a
    # contender opening the file.
    fh = open(path, "a+", encoding="utf-8")
    if _try_flock(fh):
        _stamp(fh)
        return fh

    pid, started = _read_holder(path)
    age = (time.time() - started) if started is not None else None
    if (
        pid is not None
        and age is not None
        and age > stale_after_s
        and pid != os.getpid()
        and _is_dispatcher(pid)
    ):
        print(
            f"{_ts()} dispatch-lock-takeover: holder pid {pid} is "
            f"{int(age)}s old (bound {int(stale_after_s)}s); killing it",
            file=log,
            flush=True,
        )
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except PermissionError as exc:
            print(f"{_ts()} dispatch-lock-takeover failed: {exc}",
                  file=log, flush=True)
        # The kernel drops the flock once the process is gone.
        for _ in range(50):
            if _try_flock(fh):
                _stamp(fh)
                print(f"{_ts()} dispatch-lock-takeover: lock acquired",
                      file=log, flush=True)
                return fh
            time.sleep(0.1)

    fh.close()
    return None
