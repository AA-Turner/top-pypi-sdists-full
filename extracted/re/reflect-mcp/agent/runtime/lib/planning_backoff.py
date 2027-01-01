# @scry.entry
# id: code.planning-backoff-file~2da62cbe
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:planning-pass"
#   - "planning-pass"
#   - "topic:backoff"
#   - "backoff"
#   - "topic:rate-limit"
#   - "rate-limit"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   The planning back-off of the dispatch tick, kept in a file. After a
#   holder's planning fails (a 429, a timeout, a reply that is not
#   JSON), record_failure() writes planning-backoff.json into that
#   holder's state folder (tracks/<track>/state/ for instance 0,
#   tracks/<track>/.instances/<n>/state/ for the others) with the
#   failure count and the time the window ends. active() reads it, so
#   every later tick, which is a new process started by cron, skips
#   that holder's planning until the window ends. The window is 1
#   minute after the first failure and doubles with each failure in a
#   row, up to 1 hour. clear() removes the file after a planning that
#   worked. Also: planning-backoff.json, persisted back-off, back-off
#   survives the dispatcher process, exponential backoff 60 s to 3600 s,
#   planner 429 every tick, record_failure, active, clear, window_seconds,
#   reflect-dispatch planning pass skip.
# rationale: >
#   The back-off used to be a dict in the dispatcher's memory. cron
#   starts a new dispatcher every minute, so the dict was always empty
#   and every tick called a rate-limited planner again (2026-12-17).
# applies: >
#   changing how long planning waits after a failure, reading why a
#   tick skipped planning for a holder, debugging a planner that is
#   called every minute during a 429, clearing a planning back-off by
#   hand, adding another per-holder state file to the dispatcher
# seeded_questions:
#   - "Where is the planning back-off stored?"
#   - "Why did the dispatch tick skip planning for this holder?"
#   - "How do I clear a planning back-off by hand?"
#   - "planning-backoff.json"
#   - "planner 429 back-off window"
# @scry.entry.end
"""File-backed back-off for the dispatch tick's planning pass.

One file per holder, ``planning-backoff.json`` in the holder's state
folder.  A holder is one instance of a track: its planning reads that
instance's inbox and writes that instance's plan file.

The file holds::

    {"failures": 2, "last_failure_at": 1797510000.0,
     "until": 1797510120.0, "last_error": "...", "updated_at": "..."}

All functions swallow file errors: a back-off that cannot be read or
written must never stop a tick.  An unreadable file counts as "no
back-off", which costs one extra planner call.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

FILE_NAME = "planning-backoff.json"
BASE_S = 60.0     # window after the first failure
CAP_S = 3600.0    # longest window


@dataclass(frozen=True)
class Backoff:
    failures: int
    last_failure_at: float
    until: float
    last_error: str = ""

    def remaining(self, now: Optional[float] = None) -> float:
        now = time.time() if now is None else now
        return max(0.0, self.until - now)


def window_seconds(failures: int) -> float:
    """Length of the window after ``failures`` failures in a row."""
    if failures <= 0:
        return 0.0
    # Cap the exponent as well as the product: 2 ** 2000 is a float
    # overflow, and a holder can fail for days.
    return min(BASE_S * (2 ** min(failures - 1, 16)), CAP_S)


def path_for(state_dir: Path) -> Path:
    return Path(state_dir) / FILE_NAME


def read(state_dir: Path) -> Optional[Backoff]:
    """The stored back-off, whether or not its window has ended."""
    try:
        data = json.loads(path_for(state_dir).read_text(encoding="utf-8"))
        return Backoff(
            failures=int(data["failures"]),
            last_failure_at=float(data["last_failure_at"]),
            until=float(data["until"]),
            last_error=str(data.get("last_error") or ""),
        )
    except Exception:  # noqa: BLE001 (missing, unreadable, wrong shape)
        return None


def active(state_dir: Path, now: Optional[float] = None) -> Optional[Backoff]:
    """The back-off if its window is still open, else None."""
    b = read(state_dir)
    if b is None:
        return None
    now = time.time() if now is None else now
    return b if now < b.until else None


def record_failure(
    state_dir: Path, error: str, now: Optional[float] = None
) -> Optional[Backoff]:
    """Count one more failure and write the new window.  Returns it."""
    now = time.time() if now is None else now
    prev = read(state_dir)
    failures = (prev.failures if prev else 0) + 1
    b = Backoff(
        failures=failures,
        last_failure_at=now,
        until=now + window_seconds(failures),
        last_error=(error or "")[:500],
    )
    payload = {
        "failures": b.failures,
        "last_failure_at": b.last_failure_at,
        "until": b.until,
        "last_error": b.last_error,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
    }
    try:
        state_dir = Path(state_dir)
        state_dir.mkdir(parents=True, exist_ok=True)
        tmp = state_dir / f".{FILE_NAME}.{os.getpid()}.tmp"
        tmp.write_text(json.dumps(payload) + "\n", encoding="utf-8")
        os.replace(tmp, path_for(state_dir))
    except Exception:  # noqa: BLE001
        return None
    return b


def clear(state_dir: Path) -> None:
    """Remove the back-off after a planning that worked."""
    try:
        path_for(state_dir).unlink()
    except FileNotFoundError:
        pass
    except Exception:  # noqa: BLE001
        pass
