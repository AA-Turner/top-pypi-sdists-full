# @scry.entry
# id: code.rate-limit-hold~694bcb7c
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:rate-limit"
#   - "rate-limit"
#   - "topic:backoff"
#   - "backoff"
#   - "topic:wake-exit"
#   - "wake-exit"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   The rate-limit hold of the dispatcher, kept in a file. A wake whose
#   last result from the SDK is the model API's rate-limit error (an
#   assistant message with error "rate_limit", or a result text with
#   "(429)" and "rate limit") writes rate-limit-hold.json into its own
#   holder's state folder (tracks/<track>/state/ for instance 0,
#   tracks/<track>/.instances/<n>/state/ for the others). The
#   dispatcher's start check (agent.lib.tick.fire_if_signal_cli) does
#   not start that holder until the hold ends, even with unread mail,
#   an open followup or a next-wake-by in the past. The first hold is
#   300 seconds; each further such ending in a row adds 300, up to 900.
#   A wake of the holder that ends any other way removes the file.
#   Routing gives new mail to another free instance first. A wake
#   started by hand does not pass the check. Also: rate-limit-hold.json,
#   429 hold, model API rate limit, held holder, hold wins over backlog,
#   300 600 900, ended_on_rate_limit, record_ending, active, clear,
#   note_once, tick log "held: model API rate limit", one-second wakes,
#   wake every minute during a 429.
# rationale: >
#   On 2026-12-17 from 14:50Z to 16:30Z the model API refused every
#   request with a 429 and each holder with backlog started a wake every
#   minute: 1,465 wakes that ended in one second. Such a wake ends
#   cleanly, so the crash back-off never applied, and the backlog
#   override set next-wake-by to one second ago at every exit.
# applies: >
#   changing how long the dispatcher waits after a rate-limited wake,
#   reading why a holder with backlog was not started, clearing a hold
#   by hand, changing what counts as a rate-limit ending, adding another
#   per-holder state file to the dispatcher
# seeded_questions:
#   - "Why did the dispatcher not start a holder that has an open followup?"
#   - "Where is the rate-limit hold stored?"
#   - "How long does the dispatcher wait after a wake ended on a 429?"
#   - "How do I clear a rate-limit hold by hand?"
#   - "rate-limit-hold.json"
#   - "held: model API rate limit tick log"
# @scry.entry.end
"""File-backed hold for a holder whose wake ended on a model API rate limit.

One file per holder, ``rate-limit-hold.json`` in the holder's state
folder.  A holder is one instance of one track.

The file holds::

    {"count": 2, "last_ended_at": 1797525009, "until": 1797525609,
     "hold_seconds": 600, "last_error": "API Error: Request rejected (429) ...",
     "wake_id": "2026-12-17T16-30-09Z_reflect-worker_n005",
     "logged_until": 1797525609, "updated_at": "2026-12-17T16:30:09Z"}

``count`` is the number of wakes of this holder in a row that ended on
the rate limit.  ``until`` is the epoch second the hold ends.
``logged_until`` is the ``until`` of the hold the tick log line was
last written for, so one hold gets one line (see ``note_once``).

This is not the crash back-off (``.crash-backoff.timestamp``): a reader
of either file can tell a crash from a refusal.

Every function swallows file errors.  A hold that cannot be read counts
as no hold, which costs one wake start; a hold that cannot be written
must never stop a wake's exit.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

FILE_NAME = "rate-limit-hold.json"
STEP_S = 300   # the first hold, and what each further ending adds
CAP_S = 900    # the longest hold
REASON = "model API rate limit"


@dataclass(frozen=True)
class Hold:
    count: int
    last_ended_at: int
    until: int
    last_error: str = ""
    wake_id: str = ""
    logged_until: int = 0

    def remaining(self, now: Optional[float] = None) -> float:
        now = time.time() if now is None else now
        return max(0.0, self.until - now)


def hold_seconds(count: int) -> int:
    """Length of the hold after ``count`` rate-limit endings in a row:
    300, 600, 900, 900, ..."""
    if count <= 0:
        return 0
    return min(STEP_S * count, CAP_S)


def state_dir_for(track_dir: Path, instance_n: int = 0) -> Path:
    """The state folder of one holder."""
    track_dir = Path(track_dir)
    if instance_n >= 1:
        return track_dir / ".instances" / str(instance_n) / "state"
    return track_dir / "state"


def path_for(state_dir: Path) -> Path:
    return Path(state_dir) / FILE_NAME


def ended_on_rate_limit(
    final_result: Any = None, last_assistant_error: Optional[str] = None
) -> bool:
    """True when a wake's last result from the SDK is the model API's
    rate-limit error.

    ``final_result`` is the SDK's last ResultMessage, or None when the
    wake got none.  ``last_assistant_error`` is the ``error`` field of
    the last AssistantMessage the wake received.

    Two marks count, either one:

      - the last assistant message carries error "rate_limit" and the
        result is an error or is missing;
      - the result is an error whose text holds "rate limit" and whose
        status is 429 ("(429)" in the text, or api_error_status 429).

    A result that is not an error means the wake went on after any
    refusal, so it did not end on one.
    """
    is_error = bool(getattr(final_result, "is_error", False))
    if final_result is not None and not is_error:
        return False
    if (last_assistant_error or "") == "rate_limit":
        return True
    if final_result is None:
        return False
    text = str(getattr(final_result, "result", "") or "").lower()
    status_429 = "(429)" in text or getattr(
        final_result, "api_error_status", None
    ) == 429
    return status_429 and "rate limit" in text


def read(state_dir: Path) -> Optional[Hold]:
    """The stored hold, whether or not it has ended."""
    try:
        data = json.loads(path_for(state_dir).read_text(encoding="utf-8"))
        return Hold(
            count=int(data["count"]),
            last_ended_at=int(data["last_ended_at"]),
            until=int(data["until"]),
            last_error=str(data.get("last_error") or ""),
            wake_id=str(data.get("wake_id") or ""),
            logged_until=int(data.get("logged_until") or 0),
        )
    except Exception:  # noqa: BLE001 (missing, unreadable, wrong shape)
        return None


def active(state_dir: Path, now: Optional[float] = None) -> Optional[Hold]:
    """The hold if it has not ended yet, else None."""
    h = read(state_dir)
    if h is None:
        return None
    now = time.time() if now is None else now
    return h if now < h.until else None


def _write(state_dir: Path, h: Hold, now: float) -> bool:
    payload = {
        "count": h.count,
        "last_ended_at": h.last_ended_at,
        "until": h.until,
        "hold_seconds": h.until - h.last_ended_at,
        "last_error": h.last_error,
        "wake_id": h.wake_id,
        "logged_until": h.logged_until,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
    }
    try:
        state_dir = Path(state_dir)
        state_dir.mkdir(parents=True, exist_ok=True)
        tmp = state_dir / f".{FILE_NAME}.{os.getpid()}.tmp"
        tmp.write_text(json.dumps(payload) + "\n", encoding="utf-8")
        os.replace(tmp, path_for(state_dir))
        return True
    except Exception:  # noqa: BLE001
        return False


def record_ending(
    state_dir: Path,
    error: str = "",
    wake_id: str = "",
    now: Optional[float] = None,
) -> Optional[Hold]:
    """Count one more rate-limit ending and write the new hold.

    Called at the exit of a wake that ended on the rate limit.  The
    count goes on from the stored one, whether or not that hold has
    ended: only a wake that ends another way (``clear``) resets it.
    Returns the hold, or None when it could not be written.
    """
    now = time.time() if now is None else now
    prev = read(state_dir)
    count = (prev.count if prev else 0) + 1
    ended = int(now)
    h = Hold(
        count=count,
        last_ended_at=ended,
        until=ended + hold_seconds(count),
        last_error=" ".join((error or "").split())[:500],
        wake_id=wake_id or "",
        logged_until=0,
    )
    return h if _write(state_dir, h, now) else None


def clear(state_dir: Path) -> bool:
    """Remove the hold and its count.  True when a file was removed."""
    try:
        path_for(state_dir).unlink()
        return True
    except FileNotFoundError:
        return False
    except Exception:  # noqa: BLE001
        return False


def log_line(holder: str, h: Hold) -> str:
    """The tick-log line for one hold."""
    ends = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(h.until))
    times = "1 such ending" if h.count == 1 else f"{h.count} such endings"
    return (
        f"[{holder}] held: {REASON}, hold ends {ends}, "
        f"{times} in a row"
    )


def note_once(state_dir: Path, holder: str, h: Hold) -> Optional[str]:
    """The tick-log line for this hold the first time it is asked for,
    None after that.  One hold, one line, however many ticks skip it.

    If the mark cannot be written the line is returned again on the next
    tick: a repeated line is better than a hold nobody can see.
    """
    if h.logged_until == h.until:
        return None
    marked = Hold(
        count=h.count,
        last_ended_at=h.last_ended_at,
        until=h.until,
        last_error=h.last_error,
        wake_id=h.wake_id,
        logged_until=h.until,
    )
    _write(state_dir, marked, time.time())
    return log_line(holder, h)
