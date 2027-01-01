# @scry.entry
# id: code.alarms~6d666385
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:alarms", "alarms", "topic:push", "push", "topic:voice", "voice", "topic:dispatcher", "dispatcher"]
# summary: >
#   Alarms: system failures the originator must not miss (question 1029).
#   raise_alarm sends a time-sensitive push with its own sound, past the
#   push rate limit, and records the alarm so a live call reads it aloud.
#   The same key is raised at most once an hour. Also: reflect alarm,
#   alarm push, planning failure alarm, alarms.jsonl, read aloud on a call.
# rationale: >
#   On 2026-12-26 the dispatcher's planning step failed for hours and nothing
#   told the originator.
# applies: >
#   raising an alarm from code, adding an alarm trigger, debugging a missing
#   or repeated alarm
# seeded_questions:
#   - "How do I raise an alarm on the originator's phone?"
#   - "Why was an alarm not sent again?"
#   - "raise_alarm dedupe key"
# @scry.entry.end
"""Raise an alarm: push it to the originator and keep it for a live call."""
from __future__ import annotations

import contextlib
import datetime as dt
import fcntl
import hashlib
import json
import logging
import uuid
from pathlib import Path
from typing import Callable, Optional

from agent.lib import apns, push_events

logger = logging.getLogger("reflect.alarm")

DEDUPE_S = 60 * 60          # one alarm per key in this long
SPEAK_MAX_AGE_S = 15 * 60   # an older alarm is not read out on a new call
TEXT_MAX = 300
_KEEP = 200                 # rows kept in the file


def _state(root: Path) -> Path:
    return root / "agent" / "runtime" / "state"


def alarms_file(root: Path) -> Path:
    return _state(root) / "alarms.jsonl"


@contextlib.contextmanager
def _locked(root: Path):
    """The dispatcher, the CLI and the dashboard are separate processes."""
    _state(root).mkdir(parents=True, exist_ok=True)
    with open(_state(root) / "alarms.lock", "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield


def _read(root: Path) -> list[dict]:
    rows = []
    try:
        lines = alarms_file(root).read_text(encoding="utf-8").splitlines()
    except OSError:
        return rows
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("id"):
            rows.append(row)
    return rows


def _write(root: Path, rows: list[dict]) -> None:
    path = alarms_file(root)
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r) + "\n" for r in rows[-_KEEP:]), encoding="utf-8")
    tmp.replace(path)


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _age_s(row: dict, now: dt.datetime) -> float:
    try:
        at = dt.datetime.fromisoformat(str(row.get("at", "")).replace("Z", "+00:00"))
    except ValueError:
        return float("inf")
    return (now - at).total_seconds()


def raise_alarm(root: Path, text: str, *, key: str = "", url: str = "/inbox",
                now: Optional[dt.datetime] = None,
                send: Callable = apns.send_push) -> dict:
    """Record and push one alarm. ``key`` names the failure (default: the
    text), and a key raised in the last hour is not raised again. Returns
    {"outcome": "raised" | "duplicate" | "empty", "id", "pushed"}."""
    text = push_events.clean(text, TEXT_MAX)
    if not text:
        return {"outcome": "empty", "id": "", "pushed": {}}
    key = key or hashlib.sha256(text.encode()).hexdigest()[:16]
    now = now or _now()
    with _locked(root):
        rows = _read(root)
        for row in reversed(rows):
            if row.get("key") == key and _age_s(row, now) < DEDUPE_S:
                return {"outcome": "duplicate", "id": row["id"], "pushed": {}}
        alarm = {"id": uuid.uuid4().hex[:12], "key": key, "text": text,
                 "at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "spoken": False}
        _write(root, [*rows, alarm])
    try:
        pushed = push_events.notify_originators(
            root, "alarm", "reflect alarm", text, url, collapse_id=f"alarm-{key}", send=send)
    except Exception:  # noqa: BLE001 - the alarm stays recorded for a call
        logger.warning("alarm: push failed", exc_info=True)
        pushed = {}
    return {"outcome": "raised", "id": alarm["id"], "pushed": pushed}


def unspoken(root: Path, *, now: Optional[dt.datetime] = None) -> list[dict]:
    """Alarms a live call should read: not yet read and young enough."""
    now = now or _now()
    return [{"id": r["id"], "at": r.get("at", ""), "text": r.get("text", "")}
            for r in _read(root) if not r.get("spoken") and _age_s(r, now) < SPEAK_MAX_AGE_S]


def mark_spoken(root: Path, alarm_id: str) -> bool:
    with _locked(root):
        rows = _read(root)
        found = [r for r in rows if r["id"] == alarm_id]
        for row in found:
            row["spoken"] = True
        if found:
            _write(root, rows)
    return bool(found)
