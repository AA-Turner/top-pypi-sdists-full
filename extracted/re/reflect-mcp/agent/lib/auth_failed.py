"""Auth-failed state management for reflect-mcp.

Tracks login-failure spells across wakes. The flag file lives at
<track_dir>/auth-failed.flag and contains a JSON blob:

  {
    "first_failed_at": "2026-12-13T16:00:00Z",
    "last_failed_at":  "2026-12-13T16:30:00Z",
    "consecutive_count": 82,
    "alert_sent_at":   "2026-12-13T16:00:30Z",   # null until sent
    "retry_at":        1734105600                  # unix ts; retry allowed when now >= this
  }

Written by wake.py on auth-failure exit.
Read by tick.py dp_decide() for backoff (FR-AF).
Cleared by wake.py on clean exit.
Reported by doctor.py.
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

AUTH_FAILED_FLAG = "auth-failed.flag"

# Back off for ~1 hour after an auth failure, then allow one retry.
AUTH_BACKOFF_SECS: int = 3600


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _now_ts() -> int:
    return int(time.time())


def read_auth_failed_state(track_dir: Path) -> "dict | None":
    """Return the parsed auth-failed state dict, or None if absent/corrupt."""
    flag = track_dir / AUTH_FAILED_FLAG
    if not flag.exists():
        return None
    try:
        return json.loads(flag.read_text(encoding="utf-8"))
    except Exception:
        return None


def _atomic_write(path: Path, text: str) -> bool:
    """Write text to path atomically via tmp+rename. Returns True on success."""
    tmp = path.with_suffix(".flag.tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(text, encoding="utf-8")
        os.replace(str(tmp), str(path))
        return True
    except Exception:
        try:
            tmp.unlink(missing_ok=True)
        except Exception:
            pass
        return False


def write_auth_failed_state(track_dir: Path, state: dict) -> bool:
    """Atomically write auth-failed flag. Returns True on success."""
    return _atomic_write(
        track_dir / AUTH_FAILED_FLAG,
        json.dumps(state, indent=2) + "\n",
    )


def clear_auth_failed_state(track_dir: Path) -> bool:
    """Remove the auth-failed flag. Returns True iff it existed."""
    flag = track_dir / AUTH_FAILED_FLAG
    if not flag.exists():
        return False
    try:
        flag.unlink()
        return True
    except FileNotFoundError:
        return False
    except Exception:
        return False


def record_auth_failure(track_dir: Path) -> dict:
    """Update the flag for a new failure. Returns the new state dict."""
    now_iso = _now_iso()
    now_ts = _now_ts()
    existing = read_auth_failed_state(track_dir)
    if existing is None:
        state: dict = {
            "first_failed_at": now_iso,
            "last_failed_at": now_iso,
            "consecutive_count": 1,
            "alert_sent_at": None,
            "retry_at": now_ts + AUTH_BACKOFF_SECS,
        }
    else:
        state = {
            "first_failed_at": existing.get("first_failed_at", now_iso),
            "last_failed_at": now_iso,
            "consecutive_count": int(existing.get("consecutive_count") or 0) + 1,
            "alert_sent_at": existing.get("alert_sent_at"),
            "retry_at": now_ts + AUTH_BACKOFF_SECS,
        }
    write_auth_failed_state(track_dir, state)
    return state


def mark_alert_sent(track_dir: Path) -> None:
    """Record that an originator alert has been sent for this spell."""
    state = read_auth_failed_state(track_dir) or {}
    state["alert_sent_at"] = _now_iso()
    write_auth_failed_state(track_dir, state)


def should_fire_despite_auth_failed(track_dir: Path, now: "int | None" = None) -> bool:
    """True when the 1-hour retry window has elapsed (or flag is absent).

    When True, dp_decide() allows one retry wake.  The wake will either
    succeed (clearing the flag) or fail again (resetting retry_at to now+1h).
    """
    state = read_auth_failed_state(track_dir)
    if state is None:
        return True
    if now is None:
        now = _now_ts()
    retry_at = int(state.get("retry_at") or 0)
    return now >= retry_at
