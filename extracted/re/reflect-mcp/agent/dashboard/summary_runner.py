# @scry.entry
# id: code.summary-runner~08ffa9c1
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:running-context", "running-context", "topic:summary-writer", "summary-writer", "scope:dashboard", "dashboard", "runner", "daemon-thread", "lock-file", "R7"]
# summary: >
#   The runner of the running context summary writer (unit R7). kick(), called by
#   voice_ask_page.rebuild() and by an hourly ticker, starts one daemon thread and returns at
#   once. The thread runs a pass: under a flock on agent/runtime/state/summary-runner.lock it
#   takes the oldest ready segment, calls summary_attempt.attempt (R6: the call, the retry, the
#   switch) and goes on to the next, one model call at a time. A segment is attempted once; an
#   error makes the runner wait (10 minutes, an hour after three in a row) before any call.
#   After each attempt it appends the UTC day's token total to ask-summary-checks.jsonl
#   (verdict day_total), and three error lines in a row send the originator one message
#   (verdict errors_reported). No cap. Nothing that builds a page calls the model or waits on
#   the lock.
#   Also: summary_runner, kick, run_pass, runner_lock, lock_file, ready_segments, day_total,
#   summary-runner.lock, hourly run, call bound, no-wait guarantee, error wait, three errors,
#   REFLECT_SUMMARY_RUNNER, where the call summary refresh (R12) is added.
# rationale: >
#   R5 makes one call and R6 one attempt; without a runner nothing decides when either
#   happens. The runner is also where the cost is bounded, by construction and not by a spend
#   limit (question 93), and where the page's promise that nothing waits on the writer is kept.
# applies: >
#   adding the call summary refresh (R12), changing when summaries are written, debugging a
#   segment that never got a summary, reading day_total or errors_reported lines in
#   ask-summary-checks.jsonl, turning the writer off on a box
# seeded_questions:
#   - "When does the summary writer run?"
#   - "Where is the summary runner's lock file?"
#   - "How do I turn the summary writer off?"
#   - "Why did the summary writer stop calling after an error?"
#   - "summary runner daemon thread rebuild kick"
#   - "daily token total check log day_total"
# depends_on:
#   - "design.running-context-page-final~5c45e304"
#   - "code.summary-attempt~0037a28d"
#   - "code.running-summary-writer~89ace7ad"
# @scry.entry.end
"""The runner of the summary writer (unit R7).

``kick()`` is the only thing a page build touches. It starts a daemon
thread, or notes that one is already running, and returns. The thread
runs ``run_pass()``; the model is called there and nowhere else.

A pass holds the lock file for as long as it runs, so two dashboard
processes never call the model at the same time. Inside it the runner
asks ``_next()`` for the next thing to attempt, hands it to
``summary_attempt.attempt`` and asks again, until nothing is ready.

What bounds the calls (there is no cap and no setting for one):

- a voice call's summary is attempted at most once in 5 minutes, and
  only when the call has a spoken line the last attempt did not read
  (``call_summary.due``, unit R12);
- a segment is attempted once. ``ok`` and ``wrong`` lines in
  ``running-context.jsonl`` say it was; the runner also remembers the
  ids itself, so a store that loses its lines does not start a loop;
- an attempt is at most ``summary_attempt.MAX_CALLS`` calls (R6);
- a segment that is already on the page in plain form is left alone: a
  summary written then is never shown (``ready_segments``);
- after an ``error`` (an HTTP 429, a timeout) or an attempt that raised,
  no call is made for ``ERROR_WAIT_S``, and for ``ERRORS_WAIT_S`` once
  three calls in a row have errored;
- while ``ask-summary-model.json`` says ``degraded`` (R6) no call is made.

``REFLECT_SUMMARY_RUNNER=off`` stops ``kick()`` from starting anything,
and only the dashboard that owns the live /voice state runs the writer
(``enabled``).
"""

from __future__ import annotations

import contextlib
import logging
import os
import threading
import time
from pathlib import Path
from typing import Callable, Iterator, Optional

from agent.dashboard import running_context as rc

LOCK_NAME = "summary-runner.lock"
THREAD_NAME = "summary-runner"
SWITCH_ENV = "REFLECT_SUMMARY_RUNNER"
HOURLY_S = 3600.0          # the ticker starts a pass this often
MINUTE_S = 60.0            # and this often while a voice call's summary is owed
ERROR_WAIT_S = 600.0       # after an error line: no call for this long
ERRORS_WAIT_S = 3600.0     # after ERRORS_IN_A_ROW of them: this long
ERRORS_IN_A_ROW = 3        # this many error lines in a row send one message
_CALL_VERDICTS = ("ok", "wrong", "error")
_TOKEN_KEYS = ("input_tokens", "output_tokens",
               "cache_write_tokens", "cache_read_tokens")

_log = logging.getLogger(__name__)

# The model call a segment's attempt makes. None is
# agent.lib.llm.complete_with_usage (running_summary's default); a test
# puts its own function here.
complete: Optional[Callable] = None

_guard = threading.Lock()          # held for a few instructions, never over a call
_one_pass = threading.Lock()       # one pass at a time in this process
_thread: Optional[threading.Thread] = None
_ticker: Optional[threading.Thread] = None
_stop = threading.Event()
_again = False                     # a kick arrived while a pass was running
_tried: set[str] = set()           # things this process has attempted to a verdict
_hold_until = 0.0                  # no call before this time (an attempt raised)


def _now() -> float:
    return time.time()


def enabled() -> bool:
    """Whether this process runs the writer. ``REFLECT_SUMMARY_RUNNER`` set
    to ``off`` is never and ``on`` is always. With neither, only the
    dashboard process that owns the live /voice state does: a preview on
    another port keeps a private ledger (``voice_state.path``) and makes
    no model call for it."""
    flag = os.environ.get(SWITCH_ENV, "").strip().lower()
    if flag in ("off", "on"):
        return flag == "on"
    try:
        from agent.dashboard import voice_state  # noqa: PLC0415
        return rc.store_file().parent == voice_state.LIVE_DIR
    except Exception:  # noqa: BLE001
        return False


# ---- the lock file -------------------------------------------------------

def lock_file() -> Path:
    """``summary-runner.lock``, next to ``running-context.jsonl``."""
    return rc.store_file().parent / LOCK_NAME


@contextlib.contextmanager
def runner_lock() -> Iterator[bool]:
    """Take the runner's lock without waiting. Yields True when this
    caller holds it and False when another pass does, in this process or
    another; a caller that gets False makes no model call. The file holds
    the holder's process id and start time, written in place (a rename
    would put a new, unlocked file under the name)."""
    if not _one_pass.acquire(blocking=False):
        yield False
        return
    fh = None
    try:
        try:
            import fcntl  # noqa: PLC0415
        except ImportError:        # no flock here: the thread lock is the lock
            fcntl = None
        if fcntl is not None:
            path = lock_file()
            path.parent.mkdir(parents=True, exist_ok=True)
            fh = open(path, "a+", encoding="utf-8")  # noqa: SIM115
            try:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                yield False
                return
            try:
                fh.seek(0)
                fh.truncate()
                fh.write(f"{os.getpid()} {rc._iso(time.time())}\n")
                fh.flush()
            except OSError:
                pass               # the record is for people; the lock is held
        yield True
    finally:
        if fh is not None:
            fh.close()             # closing the file releases the flock
        _one_pass.release()


# ---- what is ready -------------------------------------------------------

def ready_segments(now: Optional[float] = None,
                   rows: Optional[list[dict]] = None) -> list[dict]:
    """The closed segments that are owed an attempt, oldest first: closed
    (with the control page's windows, which close a segment earliest),
    not yet on the page, and not attempted to an ``ok`` or ``wrong``
    verdict. A segment whose only lines are ``error`` is still ready; the
    error wait decides when it is called again.

    "On the page" is ``running_context.entered_segments``: a segment that
    has entered in plain form keeps that form, so a summary for it would
    never be shown. A closed segment that an earlier one still holds back
    has not entered, however long ago it closed, and is ready."""
    now = _now() if now is None else now
    store = rc.read_store()
    done = {line["segment_id"] for line in store
            if line.get("verdict") in ("ok", "wrong")}
    segs = rc.segments(rc.exchanges(rows), now)
    entered = {seg["id"] for seg, _summary in rc.entered_segments(segs, store, now)}
    out = []
    for seg in segs:
        closed = seg["closed_at"]
        # closed_at is a time and can lie ahead: an exchange settles a
        # while after its last line.
        if closed is None or now < closed or seg["id"] in entered:
            continue
        if seg["id"] in done or seg["id"] in _tried:
            continue
        out.append(seg)
    return out


def _next(now: float, done: set[str]) -> Optional[tuple[str, object, Callable, dict]]:
    """The next thing a pass attempts, as ``(key, item, summarize, kwargs)``,
    or None when nothing is ready. ``done`` holds the keys this pass has
    already attempted; nothing is handed out twice in a pass. The summary of
    the current voice call, when a refresh is owed (``call_summary.due``,
    unit R12), goes first; then the oldest ready segment."""
    from agent.dashboard import call_summary as cs  # noqa: PLC0415
    from agent.dashboard import running_summary as rs  # noqa: PLC0415
    call = _call_due(now)
    if call is not None and call["id"] not in done:
        return call["id"], call, cs.summarize_call, {"complete": complete}
    for seg in ready_segments(now):
        if seg["id"] not in done:
            return seg["id"], seg, rs.summarize_segment, {"complete": complete}
    return None


# ---- the check log: the error run and the day's total --------------------

def _error_run() -> tuple[list[dict], bool]:
    """``(errors, reported)``: the error lines that end the check log's
    calls, newest first, at most ERRORS_IN_A_ROW, and whether a message
    about that run was already sent."""
    from agent.dashboard import running_summary as rs  # noqa: PLC0415
    from agent.dashboard import summary_attempt as sa  # noqa: PLC0415
    errors: list[dict] = []
    reported = False
    for line in sa._newest_first(rs.checks_file()):
        verdict = line.get("verdict")
        if verdict == "errors_reported":
            reported = True
        if verdict not in _CALL_VERDICTS:
            continue
        if verdict != "error":
            break
        if len(errors) < ERRORS_IN_A_ROW:
            errors.append(line)
        elif reported:
            break
    return errors, reported


def _wait_left(now: float) -> float:
    """Seconds until the runner may call again; 0 when it may now."""
    left = max(0.0, _hold_until - now)
    errors, _reported = _error_run()
    if errors:
        at = rc._epoch(errors[0].get("at") or "")
        wait = ERRORS_WAIT_S if len(errors) >= ERRORS_IN_A_ROW else ERROR_WAIT_S
        if at is not None:
            left = max(left, at + wait - now)
    return left


def day_total(now: Optional[float] = None) -> dict:
    """The calls and tokens of the UTC day of ``now``, summed from the
    call lines of ``ask-summary-checks.jsonl``."""
    from agent.dashboard import running_summary as rs  # noqa: PLC0415
    from agent.dashboard import summary_attempt as sa  # noqa: PLC0415
    day = rc._iso(_now() if now is None else now)[:10]
    total = {"day": day, "calls": 0, **{k: 0 for k in _TOKEN_KEYS}}
    for line in sa._newest_first(rs.checks_file()):
        at = str(line.get("at") or "")
        if at and at[:10] < day:
            break
        if line.get("verdict") not in _CALL_VERDICTS or at[:10] != day:
            continue
        total["calls"] += 1
        for k in _TOKEN_KEYS:
            total[k] += int(line.get(k) or 0)
    return total


def _report_errors(now: float, send: Optional[Callable]) -> None:
    """After an error: when the last ERRORS_IN_A_ROW calls all errored and
    no message about this run was sent, send one and write a line."""
    from agent.dashboard import running_summary as rs  # noqa: PLC0415
    from agent.dashboard import summary_attempt as sa  # noqa: PLC0415
    errors, reported = _error_run()
    if reported or len(errors) < ERRORS_IN_A_ROW:
        return
    errors = errors[::-1]
    models = sorted({str(e.get("model") or "?") for e in errors})
    named = " and ".join(models)
    listed = "\n".join(
        f"- {e.get('at')}, `{e.get('segment_id') or e.get('call_id') or e.get('id')}`, "
        f"`{e.get('model')}`: {e.get('error') or 'no error text'}" for e in errors)
    body = (
        f"# Summary writer: {ERRORS_IN_A_ROW} calls in a row failed ({named})\n\n"
        f"The last {ERRORS_IN_A_ROW} model calls of the running context\n"
        "summary writer raised an error or came back empty:\n\n"
        f"{listed}\n\n"
        "An error is not a summary, so nothing wrong was shown: the page\n"
        "shows plain lines for the segments that have no summary. The\n"
        "writer tries again once an hour until a call succeeds, and sends\n"
        "no second message for this run of errors. Each call is a line of\n"
        "`agent/runtime/state/ask-summary-checks.jsonl`. If the error text\n"
        "above names something only you can change (a login, a rate\n"
        "limit), that is the thing to change; otherwise nothing is needed\n"
        "from you.\n")
    err = sa._tell(send, f"Summary writer: {ERRORS_IN_A_ROW} calls in a row failed ({named})",
                   (f"The last {ERRORS_IN_A_ROW} calls of the running context summary "
                    f"writer to {named} failed: {str(errors[-1].get('error') or '')[:160]}. "
                    "The page shows plain lines meanwhile and the writer tries again "
                    "once an hour."), body)
    line = {"at": rc._iso(now), "verdict": "errors_reported",
            "errors": len(errors), "failing_models": models}
    if err:
        line["message_error"] = err
    rs._append(rs.checks_file(), line)


# ---- one pass ------------------------------------------------------------

def run_pass(now: Optional[float] = None, send: Optional[Callable] = None) -> dict:
    """One pass of the runner, in the calling thread: under the lock,
    attempt each ready thing once, oldest first, one call at a time.
    Returns ``{"ran", "stopped", "attempts"}``: whether the lock was got,
    why the pass ended (``locked``, ``degraded``, ``error wait``,
    ``nothing ready``, ``error``, ``raised``) and one entry per attempt.
    ``now`` fixes the clock (tests); ``send`` replaces the message to the
    originator."""
    global _hold_until
    from agent.dashboard import running_summary as rs  # noqa: PLC0415
    from agent.dashboard import summary_attempt as sa  # noqa: PLC0415
    attempts: list[dict] = []
    with runner_lock() as held:
        if not held:
            return {"ran": False, "stopped": "locked", "attempts": attempts}
        done: set[str] = set()
        while True:
            t = _now() if now is None else now
            # a degraded state that one thing alone caused is undone (R17)
            if sa.undo_one_thing_switch(sa.read_state(t), t).get("degraded"):
                stopped = "degraded"
                break
            if _wait_left(t) > 0:
                stopped = "error wait"
                break
            nxt = _next(t, done)
            if nxt is None:
                stopped = "nothing ready"
                break
            key, item, summarize, kw = nxt
            done.add(key)
            try:
                res = sa.attempt(item, summarize, now=t, send=send, **kw)
            except Exception:  # noqa: BLE001 - a writer bug never reaches a page build
                _log.exception("summary runner: the attempt for %s raised", key)
                _hold_until = t + ERROR_WAIT_S
                stopped = "raised"
                break
            attempts.append({"key": key, "verdict": res.get("verdict"),
                             "calls": res.get("calls"), "model": res.get("model")})
            if res.get("verdict") in ("ok", "wrong"):
                _tried.add(key)
            if res.get("calls"):
                rs._append(rs.checks_file(),
                           dict(at=rc._iso(t), verdict="day_total", **day_total(t)))
            if res.get("verdict") == "error":
                _report_errors(t, send)
                stopped = "error"
                break
            if res.get("degraded"):
                stopped = "degraded"
                break
    return {"ran": True, "stopped": stopped, "attempts": attempts}


# ---- the thread and the ticker -------------------------------------------

def _run() -> None:
    global _thread, _again
    while True:
        try:
            run_pass()
        except Exception:  # noqa: BLE001
            _log.exception("summary runner: the pass raised")
        with _guard:
            if not _again or _stop.is_set():
                _thread = None
                return
            _again = False


def _call_due(now: float) -> Optional[dict]:
    """The current voice call when its summary is owed a refresh. A fault
    in reading the voice log is logged and is no call."""
    try:
        from agent.dashboard import call_summary as cs  # noqa: PLC0415
        return cs.due(now)
    except Exception:  # noqa: BLE001 - the voice log never stops the segments
        _log.exception("summary runner: the call summary check raised")
        return None


def _tick() -> None:
    """Kick once every HOURLY_S, and once every MINUTE_S while the current
    voice call's summary is owed a refresh. The minute check reads the
    voice log's new bytes and the end of ``call-summaries.jsonl``; it calls
    no model."""
    waited = 0.0
    while True:
        step = min(MINUTE_S, HOURLY_S)
        if _stop.wait(step):
            return
        waited += step
        if waited >= HOURLY_S:
            waited = 0.0
            kick()
        elif _call_due(_now()) is not None:
            kick()


def running() -> bool:
    """Whether a pass is running in this process's runner thread."""
    t = _thread
    return t is not None and t.is_alive()


def kick() -> bool:
    """Start a pass in a daemon thread and return at once. True when this
    call started the thread; False when one was already running (it runs
    one more pass when it finishes this one) or the runner is off. The
    first kick also starts the ticker, which kicks every HOURLY_S. Never
    calls the model, never takes the lock file, never raises."""
    global _thread, _ticker, _again
    try:
        if not enabled():
            return False
        with _guard:
            _stop.clear()
            if _ticker is None or not _ticker.is_alive():
                _ticker = threading.Thread(target=_tick, name=THREAD_NAME + "-ticker",
                                           daemon=True)
                _ticker.start()
            if _thread is not None and _thread.is_alive():
                _again = True
                return False
            _again = False
            _thread = threading.Thread(target=_run, name=THREAD_NAME, daemon=True)
            _thread.start()
            return True
    except Exception:  # noqa: BLE001 - a runner bug never breaks a page build
        _log.exception("summary runner: kick failed")
        return False


def stop(timeout: float = 10.0) -> bool:
    """Stop the ticker, wait for the pass thread to finish its call, and
    forget what this process remembered. For tests and for a process that
    is about to drop its state files. True when both threads have ended."""
    global _thread, _ticker, _again, _hold_until
    _stop.set()
    with _guard:
        _again = False
        threads = [t for t in (_thread, _ticker) if t is not None]
    for t in threads:
        t.join(timeout)
    alive = any(t.is_alive() for t in threads)
    with _guard:
        if not alive:
            _thread = _ticker = None
        _tried.clear()
        _hold_until = 0.0
    return not alive
