# @scry.entry
# id: code.scry-staleness-alert~34fc8d5c
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:scry-health"
#   - "scry-health"
#   - "scope:substrate"
#   - "substrate"
#   - "topic:staleness-alarm"
#   - "staleness-alarm"
#   - "topic:watcher-heartbeat"
#   - "watcher-heartbeat"
# summary: >
#   Reflection-side scry staleness alert. Reads .scry/runtime/watcher_heartbeat;
#   if age > ALERT_THRESHOLD_SECS (900s / 15 min), posts a message to the
#   originator inbox. Rate-limited to once per hour via .scry/runtime/staleness_alert_sent.
#   Called from briefing.py at wake startup. Never raises. Also: scry stale,
#   watcher stopped, index behind disk, originator alert, inbox post, heartbeat age.
# rationale: >
#   Without this, a stale watcher goes unnoticed for hours (observed 2026-12-13:
#   21-hour outage). This module makes the outage visible within 15 min by posting
#   to the originator inbox on the next wake after the threshold is crossed.
# applies: >
#   detecting scry watcher outage, alerting originator to stale index,
#   reflection health checks, wake startup checks
# seeded_questions:
#   - "How does reflection detect a stale scry watcher?"
#   - "What posts to originator inbox when scry is stale?"
#   - "scry staleness alert module"
# @scry.entry.end
"""Reflection-side scry staleness alert.

Reads .scry/runtime/watcher_heartbeat and posts to the originator inbox
when the watcher heartbeat is older than ALERT_THRESHOLD_SECS.

Rate-limited: writes last-alert timestamp to
.scry/runtime/staleness_alert_sent to avoid flooding the inbox.

Usage (from briefing.py or wake.py):
    from agent.lib.scry_staleness_alert import check_and_alert
    check_and_alert()   # never raises; silently skips on any error
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from agent.lib.inbox_write import write_message_file

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Seconds of heartbeat silence that triggers an alert.  15 minutes.
ALERT_THRESHOLD_SECS: int = 900

# Minimum seconds between repeated alerts for the same outage.  1 hour.
RATE_LIMIT_SECS: int = 3600

# ---------------------------------------------------------------------------
# Path helpers (don't import from scry.config — avoids hard dep on scry-mcp)
# ---------------------------------------------------------------------------

def _project_root() -> Path:
    """Walk up from cwd until we find .scry/, or return cwd."""
    p = Path.cwd().resolve()
    while p != p.parent:
        if (p / ".scry").is_dir():
            return p
        p = p.parent
    return Path.cwd().resolve()


def _heartbeat_path(root: Path) -> Path:
    return root / ".scry" / "runtime" / "watcher_heartbeat"


def _alert_sent_path(root: Path) -> Path:
    return root / ".scry" / "runtime" / "staleness_alert_sent"


def _originator_inbox(root: Path) -> Path:
    return root / "agent" / "runtime" / "tracks" / "originator" / "inbox"


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def _read_heartbeat(root: Path) -> tuple[datetime | None, float | None]:
    """Return (alive_at, age_secs) or (None, None)."""
    path = _heartbeat_path(root)
    if not path.exists():
        return None, None
    try:
        raw = path.read_text(encoding="utf-8").strip().replace("Z", "+00:00")
        alive_at = datetime.fromisoformat(raw)
        if alive_at.tzinfo is None:
            alive_at = alive_at.replace(tzinfo=timezone.utc)
        age = (datetime.now(tz=timezone.utc) - alive_at).total_seconds()
        return alive_at, age
    except Exception:
        return None, None


def _last_alert_age(root: Path) -> float | None:
    """Seconds since the last alert was sent, or None if never sent."""
    path = _alert_sent_path(root)
    if not path.exists():
        return None
    try:
        raw = path.read_text(encoding="utf-8").strip().replace("Z", "+00:00")
        sent_at = datetime.fromisoformat(raw)
        if sent_at.tzinfo is None:
            sent_at = sent_at.replace(tzinfo=timezone.utc)
        return (datetime.now(tz=timezone.utc) - sent_at).total_seconds()
    except Exception:
        return None


def _record_alert(root: Path) -> None:
    path = _alert_sent_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    path.write_text(ts, encoding="utf-8")


def _post_to_originator_inbox(root: Path, age_secs: float) -> None:
    """Write an alert message to the originator inbox."""
    inbox = _originator_inbox(root)
    inbox.mkdir(parents=True, exist_ok=True)
    ts_now = datetime.now(tz=timezone.utc)
    ts_str = ts_now.strftime("%Y-%m-%dT%H-%M-%SZ")
    filename = f"{ts_str}-scry-watcher-stale-alert.md"
    minutes = int(age_secs) // 60
    body = f"""\
---
from: substrate
to: originator
at: {ts_now.strftime("%Y-%m-%dT%H:%M:%SZ")}
kind: report
subject: "scry watcher stale — index ~{minutes}m behind disk"
summary: "The scry index is about {minutes} minutes behind disk. Restart the scry daemon; the body has the commands."
---

The scry watcher heartbeat has not been updated for approximately
**{minutes} minutes**. The daemon is likely alive (socket + DB lock
held) but has stopped indexing new file changes.

This means scry queries are returning data from the last good index,
not from current disk state. Wakes that ran in this window may have
made decisions on stale data.

**To fix**: restart the scry daemon.

```
# Check status
systemctl --user status scry-daemon-reflection

# Restart
systemctl --user restart scry-daemon-reflection

# Or manually
pkill -f 'scry serve-daemon'
systemd-run --user --unit=scry-daemon-reflection \
  scry serve-daemon --project-root /mnt/ext/reflection
```

After restart, run `scry_surface` or write any file to verify indexing
resumes.

See `lesson.scry-daemon-hung-index-stale~c468723e` for root causes and
the safe restart procedure.
"""
    path = inbox / filename
    write_message_file(path, body, encoding="utf-8")


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def check_and_alert(project_root: Path | None = None) -> None:
    """Check watcher heartbeat and post to originator inbox if stale.

    Never raises.  Silently skips if:
    - The heartbeat file doesn't exist (daemon not running — not an error).
    - The heartbeat is fresh (< ALERT_THRESHOLD_SECS old).
    - An alert was already sent recently (< RATE_LIMIT_SECS ago).
    - Any I/O or other error occurs.
    """
    try:
        root = project_root or _project_root()
        _, age_secs = _read_heartbeat(root)

        # No heartbeat file → daemon not running. Not an error.
        if age_secs is None:
            return

        # Fresh heartbeat → watcher is healthy.
        if age_secs < ALERT_THRESHOLD_SECS:
            return

        # Rate-limit: skip if we already alerted recently.
        last_age = _last_alert_age(root)
        if last_age is not None and last_age < RATE_LIMIT_SECS:
            return

        # Post to originator inbox and record the send time.
        _post_to_originator_inbox(root, age_secs)
        _record_alert(root)

    except Exception:
        pass  # Never break wake startup over a health check.
