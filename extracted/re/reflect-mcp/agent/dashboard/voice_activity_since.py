# @scry.entry
# id: code.voice-activity-since~5597a19f
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:overseer"
#   - "overseer"
#   - "topic:inbox"
#   - "inbox"
#   - "scope:dashboard"
#   - "dashboard"
#   - "list_activity"
#   - "read-log"
# summary: >
#   Where a list_activity time span starts, and the log of who marked
#   which inbox message read. since=last_call is the last turn of the
#   user's previous call: the call is found in the voice session
#   registry (voice-sessions.json names the user of each call; the turn
#   log does not), its last turn in the voice turn log, and the call in
#   progress is left out. since=last_read is the user's newest row in
#   agent/runtime/state/inbox-read-log.jsonl, or the newest ctime of a
#   file in .consumed/ that has no row. since=overnight is the most
#   recent 6 pm in the user's zone that is more than 6 hours ago. A
#   start that cannot be found gives three hours and a note. Also:
#   last_call, last_read, overnight, 18:00, previous call, voice turn
#   log, voice-turns.jsonl, voice-sessions.json, inbox-read-log.jsonl,
#   record_read, three-hour fallback, since_minutes, window words.
# rationale: >
#   The three named spans each rest on a different record. Keeping the
#   rules in one small module keeps them testable without the routes.
# applies: changing how last_call, last_read or overnight is worked out, changing the inbox read log, debugging a span the Overseer reported
# seeded_questions:
#   - "How is the previous voice call of a user found?"
#   - "When does overnight start for list_activity?"
#   - "What is in inbox-read-log.jsonl?"
#   - "last_call previous call not the current one turn log registry"
# @scry.entry.end
"""Start times for list_activity, and the inbox read log."""

from __future__ import annotations

import datetime
import json
import os
import re
import threading
from pathlib import Path

from agent.dashboard import user_zone

NAMED = ("last_call", "last_read", "overnight")
READ_LOG = "inbox-read-log.jsonl"
SESSIONS_FILE = "voice-sessions.json"
TURN_LOG = "voice-turns.jsonl"
FALLBACK_MINUTES = 180
MAX_SPAN_S = 14 * 86400
OVERNIGHT_HOUR = 18
OVERNIGHT_MIN_AGE_S = 6 * 3600
# The rows of a call that are turns; the rest are signal rows.
TURN_KINDS = ("user_transcript", "agent_response")

_DAY_FILE = re.compile(r"voice-turns-(\d{4}-\d{2}-\d{2})(?:\.\d+)?\.jsonl$")
_log_lock = threading.Lock()


def _iso_ts(text) -> float:
    try:
        return datetime.datetime.fromisoformat(
            str(text).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return 0.0


def _num(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def span_words(seconds: float) -> str:
    minutes = max(1, int(round(seconds / 60)))
    if minutes < 120:
        return f"the last {minutes} minutes"
    if minutes < 48 * 60:
        hours = minutes / 60
        return f"the last {hours:g} hours" if minutes % 60 == 0 \
            else f"the last {round(hours, 1):g} hours"
    return f"the last {round(minutes / 1440, 1):g} days"


def clock_words(ts: float, zone: str, now: float) -> str:
    """ts as the user would say it: "5:05 pm", with the day when it is
    not today in their zone."""
    at, today = user_zone.local(ts, zone), user_zone.local(now, zone)
    hour = at.hour % 12 or 12
    words = f"{hour}:{at.minute:02d} {'am' if at.hour < 12 else 'pm'}"
    days = (today.date() - at.date()).days
    if days == 0:
        return words
    if days == 1:
        return f"{words} yesterday"
    return f"{words} on {at.strftime('%A')} {at.day} {at.strftime('%B')}"


# -- overnight ----------------------------------------------------------

def overnight_start(now: float, zone: str) -> float:
    """The most recent 6 pm in the zone that is more than 6 hours before
    now: a call at 1 am starts at 6 pm the day before."""
    six = user_zone.local(now, zone).replace(
        hour=OVERNIGHT_HOUR, minute=0, second=0, microsecond=0)
    while six.timestamp() >= now - OVERNIGHT_MIN_AGE_S:
        six -= datetime.timedelta(days=1)  # the same wall time, a day back
    return six.timestamp()


# -- last_call ----------------------------------------------------------

def _sessions(state_dir: Path) -> list[dict]:
    try:
        data = json.loads((state_dir / SESSIONS_FILE).read_text())
    except (OSError, ValueError):
        return []
    rows = data.get("sessions") if isinstance(data, dict) else None
    if isinstance(rows, dict):
        rows = list(rows.values())
    return [r for r in rows or [] if isinstance(r, dict)]


def previous_call(state_dir: Path, user: str, conversation_id: str = "") -> dict | None:
    """The user's newest call that is not the call in progress. The turn
    log has no user on its rows, so the call is found in the voice
    session registry, which names the user of every call."""
    mine = [r for r in _sessions(state_dir)
            if user and r.get("user") == user and r.get("provider_session_id")]
    current = next((r for r in mine
                    if r["provider_session_id"] == conversation_id), None)
    if current is None:
        # No id of the call in progress (a tool run by the page): the
        # call in progress is the user's newest one that has not ended.
        current = max((r for r in mine if r.get("state") != "ended"),
                      key=lambda r: _num(r.get("started_ts")), default=None)
    before = _num(current.get("started_ts")) if current else float("inf")
    older = [r for r in mine if r is not current
             and _num(r.get("started_ts")) < before]
    return max(older, key=lambda r: _num(r.get("started_ts")), default=None)


def _turn_files(state_dir: Path, first_day: str) -> list[Path]:
    """The turn log files that can hold rows written on or after
    first_day (YYYY-MM-DD, UTC): the current file and the day files."""
    out = [state_dir / TURN_LOG]
    try:
        names = os.listdir(state_dir)
    except OSError:
        names = []
    for name in names:
        m = _DAY_FILE.match(name)
        if m and m.group(1) >= first_day:
            out.append(state_dir / name)
    return out


def last_turn_ts(state_dir: Path, call: dict) -> float:
    """The time of the last turn of a call, from the voice turn log. A
    call with no turn row left in the log gives the time the registry
    last heard from it."""
    conv = str(call.get("provider_session_id") or "")
    started = _num(call.get("started_ts"))
    day = datetime.datetime.fromtimestamp(
        started, datetime.timezone.utc).strftime("%Y-%m-%d")
    needle = json.dumps(conv).encode()
    turn = other = 0.0
    for path in _turn_files(state_dir, day):
        try:
            with open(path, "rb") as fh:
                for line in fh:
                    if needle not in line:
                        continue
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    if row.get("conv") != conv:
                        continue
                    ts = _iso_ts(row.get("srv"))
                    if row.get("kind") in TURN_KINDS:
                        turn = max(turn, ts)
                    else:
                        other = max(other, ts)
        except OSError:
            continue
    return (turn or other or _num(call.get("ended_ts"))
            or _num(call.get("last_seen_ts")) or started)


# -- last_read ----------------------------------------------------------

def record_read(state_dir: Path, user: str, names: list[str], via: str,
                now: float) -> None:
    """Append one row for each inbox message a user marked read."""
    if not names:
        return
    at = datetime.datetime.fromtimestamp(now, datetime.timezone.utc)
    rows = [json.dumps({"at": at.strftime("%Y-%m-%dT%H:%M:%SZ"), "ts": now,
                        "user": user, "name": n, "via": via}) for n in names]
    with _log_lock:
        state_dir.mkdir(parents=True, exist_ok=True)
        with open(state_dir / READ_LOG, "a") as fh:
            fh.write("\n".join(rows) + "\n")


def read_rows(state_dir: Path) -> list[dict]:
    try:
        lines = (state_dir / READ_LOG).read_text().splitlines()
    except OSError:
        return []
    rows = []
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("name"):
            rows.append(row)
    return rows


def last_read_ts(root: Path, state_dir: Path, user: str) -> float:
    """The last time this user marked an inbox message read: their
    newest row in the read log. A message consumed before the log
    existed has no row; for those the file's ctime in .consumed/ is the
    time it was moved."""
    rows = read_rows(state_dir)
    newest = max((_num(r.get("ts")) for r in rows if r.get("user") == user),
                 default=0.0)
    logged = {r["name"] for r in rows}
    consumed = root / "agent/runtime/tracks/originator/inbox/.consumed"
    try:
        with os.scandir(consumed) as it:
            for e in it:
                if e.name.endswith(".md") and e.name not in logged:
                    newest = max(newest, e.stat().st_ctime)
    except OSError:
        pass
    return newest


# -- the span of one call to list_activity ------------------------------

def resolve(root: Path, args: dict, *, user: str, zone: str, now: float,
            conversation_id: str = "", state_dir: Path) -> dict:
    """{start, window, note?} for parsed list_activity arguments. A named
    start that cannot be found gives three hours and a note saying so."""
    since = args.get("since")
    if not since:
        seconds = args["since_minutes"] * 60
        return {"start": now - seconds, "window": span_words(seconds)}
    start, label, missing = 0.0, "", ""
    if since == "overnight":
        start = overnight_start(now, zone)
        label = f"since {clock_words(start, zone, now)}"
    elif since == "last_call":
        call = previous_call(state_dir, user, conversation_id)
        if call:
            start = last_turn_ts(state_dir, call)
            label = ("since your last call, which ended at "
                     f"{clock_words(start, zone, now)}")
        missing = "No earlier call is on record for this user"
    elif since == "last_read":
        start = last_read_ts(root, state_dir, user)
        if start:
            label = ("since you last marked an inbox message read, at "
                     f"{clock_words(start, zone, now)}")
        missing = "No inbox message has been marked read yet"
    if not start or start > now:
        seconds = FALLBACK_MINUTES * 60
        return {"start": now - seconds, "window": span_words(seconds),
                "note": f"{missing}, so this covers the last 3 hours."}
    if now - start > MAX_SPAN_S:
        return {"start": now - MAX_SPAN_S, "window": span_words(MAX_SPAN_S),
                "note": f"That start ({label[6:]}) is more than 14 days "
                        "back, so this covers the last 14 days."}
    return {"start": start, "window": label}
