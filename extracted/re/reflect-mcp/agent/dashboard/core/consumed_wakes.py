# @scry.entry
# id: code.dashboard-core-consumed-wakes~3228a836
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:dashboard"
#   - "dashboard"
#   - "topic:consumed-messages"
#   - "consumed-messages"
#   - "topic:threads"
#   - "threads"
#   - "topic:wakes"
#   - "wakes"
#   - "scope:dashboard"
# summary: >
#   Which thread and which wakes handled one consumed message, for the
#   header on the consumed-message reader. lookup() finds the thread
#   whose ledger row links the message (same track, same file stem),
#   takes the wake list from thread_detail.detail() (the list the thread
#   page draws, so the two cannot disagree) and adds each wake's report
#   link. When the message has no thread, or its thread lists no wake,
#   it falls back to the wake named by the message's inbox.consumed
#   event, found by scanning the daily event files from the message's
#   day on. With neither it returns no wakes; it never guesses from
#   timestamps. Also: consumed message header, consumed wakes, which
#   wake consumed this message, inbox.consumed event lookup, thread of a
#   message, consumed tab wake links.
# rationale: >
#   The consumed-message reader showed only the message; the recorded
#   link to the thread and wakes that handled it was never looked up.
#   One module keeps the lookup beside the thread read model it reuses.
# applies: >
#   changing the consumed-message header, adding a field to the wake
#   list of a consumed message, debugging a message that shows no wake
# seeded_questions:
#   - "How does the consumed message header find its wakes?"
#   - "Which wake consumed a broadcast message?"
#   - "consumed message thread lookup"
# @scry.entry.end
"""The thread and the wakes behind one consumed message."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Callable

from agent.dashboard.core import thread_detail
from agent.dashboard.core import threads
from agent.lib import wake_id as _wid

#: How many day files after the message's day the event scan reads.
SCAN_DAYS = 14

# A message's consume event never changes once written.
_found: dict[tuple[str, str, str], str] = {}

# (snapshot parts, {(track, stem): thread id})
_index: tuple[tuple, dict[tuple[str, str], str]] | None = None


def thread_of(snap: threads.Snapshot, track: str, stem: str) -> str | None:
    """The id of the thread whose ledger row links this message, or None."""
    global _index
    key = tuple(snap.parts)
    if _index is None or _index[0] != key:
        by: dict[tuple[str, str], str] = {}
        for tid, led in snap.ledger.items():
            owner = str(led["extras"].get("owning_track") or "")
            for m in threads.messages_of(led["extras"]):
                by.setdefault((owner, m["stem"]), tid)
        _index = (key, by)
    return _index[1].get((track, stem))


def reset() -> None:
    global _index
    _index = None
    _found.clear()


def consume_wake(events_dir: Path, track: str, name: str) -> str | None:
    """The wake id in the message's inbox.consumed event, or None.

    The file name is searched for in each daily event file from the
    day in the name on (events are written when a wake reads the
    message, so never before it), newest event last. Instance folders
    and routing folders all end in the same file name, so the name
    alone matches whichever folder the message went through."""
    m = _wid_day(name)
    if m is None or not events_dir.is_dir():
        return None
    hit = _found.get((str(events_dir), track, name))
    if hit:
        return hit
    needle = name.encode()
    found: str | None = None
    for i in range(SCAN_DAYS + 1):
        f = events_dir / f"{(m + dt.timedelta(days=i)).isoformat()}.jsonl"
        try:
            data = f.read_bytes()
        except OSError:
            continue
        pos = data.find(needle)
        while pos != -1:
            start = data.rfind(b"\n", 0, pos) + 1
            end = data.find(b"\n", pos)
            line = data[start:end if end != -1 else len(data)]
            try:
                ev = json.loads(line)
            except ValueError:
                ev = None
            if isinstance(ev, dict) and ev.get("type") == "inbox.consumed" and ev.get("track") == track:
                wid = str((ev.get("payload") or {}).get("wake_id") or ev.get("wake_id") or "")
                if wid:
                    found = wid
            pos = data.find(needle, end if end != -1 else len(data))
        if found:
            _found[(str(events_dir), track, name)] = found
            return found
    return found


def _wid_day(name: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat(name[:10])
    except ValueError:
        return None


def _report_links(entries: list, report_route: Callable[[str], str | None]) -> dict[str, str | None]:
    """wake id -> the route of the first report the wake's ledger entry lists that has a page."""
    out: dict[str, str | None] = {}
    for w in entries:
        if not isinstance(w, dict) or not w.get("wake_id"):
            continue
        link = None
        for path in w.get("reports") or ():
            link = report_route(str(path))
            if link:
                break
        out[str(w["wake_id"])] = link
    return out


def _row(w: dict) -> dict:
    return {"id": w["wake_id"], "instance": w["instance"], "start_time": w["started_at"],
            "end_time": w["ended_at"], "is_running": bool(w["running"]),
            "route": w["route"], "report_link": w.get("report_link")}


def lookup(snap: threads.Snapshot | None, track: str, name: str, *,
           live_ids: Callable[[str], list[str]], wake_route: Callable[[str, str], str | None],
           report_route: Callable[[str], str | None], events_dir: Path) -> dict:
    """{"thread_id", "thread_title", "wakes"} for one consumed message.

    ``snap`` is None when the ledger cannot be read: the message then
    has no thread and the event fallback applies."""
    stem = name[:-3] if name.endswith(".md") else name
    tid = thread_of(snap, track, stem) if snap is not None else None
    title = None
    rows: list[dict] = []
    if tid is not None:
        d = thread_detail.detail(snap, tid, live_ids=live_ids, wake_route=wake_route,
                                 report_route=report_route)
        if d is not None:
            title = d["title"]
            links = _report_links(snap.ledger[tid]["extras"].get("wakes") or [], report_route)
            rows = [_row({**w, "report_link": links.get(str(w["wake_id"]))}) for w in d["wakes"] or ()
                    if w["wake_id"]]
    if not rows:
        wid = consume_wake(events_dir, track, name)
        if wid:
            running = wid in live_ids(track)
            rows = [_row({"wake_id": wid, "instance": _wid.instance_of(wid),
                          "started_at": _iso(_wid.started_at(wid)), "ended_at": None,
                          "running": running, "route": wake_route(track, wid)})]
    return {"thread_id": tid if title is not None else None, "thread_title": title, "wakes": rows}


def _iso(d) -> str | None:
    return d.strftime("%Y-%m-%dT%H:%M:%SZ") if d else None

