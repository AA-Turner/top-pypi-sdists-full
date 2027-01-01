# @scry.entry
# id: code.alarm-watchdogs~d813d0ce
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:alarms", "alarms", "topic:dispatcher", "dispatcher", "topic:dashboard", "dashboard", "scope:runtime", "runtime"]
# summary: >
#   Two alarms where each side watches the other (question 1117): the
#   dashboard raises one when the cron dispatcher has completed no tick for
#   10 minutes, and the dispatcher's tick raises one when the dashboard has
#   not answered /healthz for 3 minutes. Also: dispatcher stopped alarm,
#   dashboard down alarm, watchdog, dispatch-tick.json, dashboard-watch.json.
# rationale: >
#   A watcher that lives inside the thing it watches stops with it.
# applies: >
#   adding an alarm trigger, changing how the dispatcher or dashboard being
#   down is noticed, debugging a false or missing down alarm
# seeded_questions:
#   - "What alarms when the dispatcher stops?"
#   - "What alarms when the dashboard is down?"
#   - "dispatch tick stamp file"
# depends_on: ["code.alarms~6d666385"]
# @scry.entry.end
"""The dispatcher and the dashboard watch each other."""
from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path
from typing import Callable, Optional

from agent.lib import alarms

TICK_STALE_S = 10 * 60   # no completed cron tick for this long
DOWN_S = 3 * 60          # the dashboard unanswered for this long (a restart takes seconds)
GAP_S = 5 * 60           # no probe for this long: an earlier failure is forgotten
PROBE_TIMEOUT_S = 5.0
HEALTH_URL = "http://127.0.0.1:8790/healthz"


def _file(root: Path, name: str) -> Path:
    return Path(root) / "agent" / "runtime" / "state" / name


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data) + "\n", encoding="utf-8")
    tmp.replace(path)


def note_tick(root: Path, *, now: Optional[float] = None) -> None:
    """The cron dispatcher finished a pass."""
    _write(_file(root, "dispatch-tick.json"), {"at": time.time() if now is None else now})


def check_dispatcher(root: Path, *, now: Optional[float] = None,
                     raise_alarm: Callable = alarms.raise_alarm) -> bool:
    """Alarm when the last completed tick is too old. A box that has never
    recorded one has no dispatcher to miss."""
    at = _read(_file(root, "dispatch-tick.json")).get("at")
    now = time.time() if now is None else now
    if not isinstance(at, (int, float)) or now - at < TICK_STALE_S:
        return False
    raise_alarm(root, f"The dispatcher has not completed a tick for {int((now - at) // 60)} minutes. "
                      "No new wakes are starting.", key="dispatcher-stopped", url="/tracks")
    return True


def _answers(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=PROBE_TIMEOUT_S) as res:  # noqa: S310 - a local URL
            return 200 <= res.status < 300
    except Exception:  # noqa: BLE001 - refused, timed out, 5xx: all are "no answer"
        return False


def check_dashboard(root: Path, *, now: Optional[float] = None, url: str = HEALTH_URL,
                    probe: Callable[[str], bool] = _answers,
                    raise_alarm: Callable = alarms.raise_alarm) -> bool:
    """Probe the dashboard; alarm when it has not answered for DOWN_S. A box
    where it never answered has no dashboard to miss."""
    path = _file(root, "dashboard-watch.json")
    state = _read(path)
    now = time.time() if now is None else now
    if probe(url):
        _write(path, {"seen": True, "checked_at": now, "down_since": None})
        return False
    if not state.get("seen"):
        return False
    since = state.get("down_since")
    if not isinstance(since, (int, float)) or now - float(state.get("checked_at") or 0) > GAP_S:
        since = now
    _write(path, {"seen": True, "checked_at": now, "down_since": since})
    if now - since < DOWN_S:
        return False
    raise_alarm(root, f"The dashboard has not answered for {int((now - since) // 60)} minutes.",
                key="dashboard-down", url="/")
    return True
