# @scry.entry
# id: code.dashboard-core-item-links~89e3dbd4
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:dashboard"
#   - "dashboard"
#   - "topic:threads"
#   - "threads"
#   - "topic:wakes"
#   - "wakes"
#   - "topic:item-path"
#   - "item-path"
#   - "scope:dashboard"
# summary: >
#   Which threads and which wakes belong to one item (an inbox message,
#   a commitment, a wake or a report), for the path breadcrumb drawn
#   above those pages (originator question 778, choice hg). A message
#   is found by the ledger row that links it (consumed_wakes.lookup); a
#   commitment by the thread whose followups_for() match holds it; a
#   wake by the ledger entries (or a working thread's running wake) that
#   name it; a report by the ledger wake entries that list its file.
#   Wakes are the thread's wakes, each with its focus, newest first and a
#   running one on top. An item no thread links gets no threads and no
#   wakes; nothing is guessed from times. Also: item path breadcrumb,
#   parent thread of a commitment, thread of a report, thread of a wake,
#   go to thread, go to wake, item-links endpoint.
# rationale: >
#   Only a consumed message knew its thread and wakes; the other item
#   pages gave no way to the thread. One lookup keeps the four pages
#   from disagreeing with the thread page.
# applies: >
#   changing the path breadcrumb, adding an item kind to it, debugging a
#   page that shows no thread
# seeded_questions:
#   - "How does a commitment find its thread?"
#   - "How does a report find its thread?"
#   - "item links lookup"
# @scry.entry.end
"""The threads and the wakes behind one item page."""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from agent.dashboard.core import consumed_wakes
from agent.dashboard.core import thread_detail
from agent.dashboard.core import threads

#: How many wakes get a focus looked up; the rest show without one.
FOCUS_LIMIT = 8

KINDS = ("message", "followup", "wake", "report")

# (snapshot parts, {(track, followup name): [thread id]})
_fu_index: tuple[tuple, dict[tuple[str, str], list[str]]] | None = None


def reset() -> None:
    global _fu_index
    _fu_index = None


def _followup_threads(snap: threads.Snapshot, track: str, name: str) -> list[str]:
    global _fu_index
    key = tuple(snap.parts)
    if _fu_index is None or _fu_index[0] != key:
        by: dict[tuple[str, str], list[str]] = {}
        for tid, led in snap.ledger.items():
            owner = str(led["extras"].get("owning_track") or "")
            stems = tuple(m["stem"] for m in threads.messages_of(led["extras"]))
            for f in threads.followups_of(snap, owner, stems):
                lst = by.setdefault((owner, f["entry"]["name"]), [])
                if tid not in lst:
                    lst.append(tid)
        _fu_index = (key, by)
    return _fu_index[1].get((track, name), [])


def _entries(snap: threads.Snapshot, tid: str) -> list[dict]:
    raw = snap.ledger[tid]["extras"].get("wakes")
    return [w for w in raw if isinstance(w, dict)] if isinstance(raw, list) else []


def _wake_threads(snap: threads.Snapshot, track: str, wake: str,
                  detail: Callable[[str], dict | None]) -> list[str]:
    out = [t for t in snap.ledger if any(str(w.get("wake_id") or "") == wake for w in _entries(snap, t))]
    if out:
        return out
    # A wake that is still running is not in the ledger yet: the working
    # thread of its track whose page lists it.
    for r in snap.rows:
        if r["track"] != track or r["state"] != "working":
            continue
        d = detail(r["id"])
        if d and any(w["wake_id"] == wake for w in d["wakes"] or ()):
            out.append(r["id"])
    return out


def _report_threads(snap: threads.Snapshot, name: str) -> list[str]:
    return [t for t in snap.ledger
            if any(Path(str(p)).name == name for w in _entries(snap, t) for p in (w.get("reports") or ()))]


def _thread_rows(snap: threads.Snapshot, ids: list[str]) -> list[dict]:
    out = []
    for tid in ids:
        row = next((r for r in snap.rows if r["id"] == tid), None)
        out.append({"id": tid, "title": (row["title"] if row else snap.ledger[tid]["summary"]) or tid})
    return out


def lookup(snap: threads.Snapshot | None, kind: str, track: str, name: str, *,
           live_ids: Callable[[str], list[str]], wake_route: Callable[[str, str], str | None],
           report_route: Callable[[str], str | None], events_dir: Path,
           focus_of: Callable[[str, str], str | None]) -> dict:
    """{"threads": [{id, title}], "wakes": [wake rows with a focus]} for one item.

    ``name`` is the message or followup file name, the wake id, or the
    report file name. ``snap`` is None when the ledger cannot be read:
    a message then falls back to its inbox.consumed event, and the other
    kinds have nothing."""
    if kind not in KINDS:
        raise ValueError(f"unknown item kind: {kind}")
    if kind == "message":
        found = consumed_wakes.lookup(snap, track, name, live_ids=live_ids, wake_route=wake_route,
                                      report_route=report_route, events_dir=events_dir)
        ths = ([{"id": found["thread_id"], "title": found["thread_title"] or found["thread_id"]}]
               if found["thread_id"] else [])
        return {"threads": ths, "wakes": _with_focus(track, found["wakes"], focus_of)}
    if snap is None:
        return {"threads": [], "wakes": []}

    def detail(tid: str) -> dict | None:
        return thread_detail.detail(snap, tid, live_ids=live_ids, wake_route=wake_route,
                                    report_route=report_route)

    if kind == "followup":
        ids = _followup_threads(snap, track, name)
    elif kind == "wake":
        ids = _wake_threads(snap, track, name, detail)
    else:
        ids = _report_threads(snap, name)
    if kind == "wake":
        return {"threads": _thread_rows(snap, ids), "wakes": []}
    rows: list[dict] = []
    seen: set[str] = set()
    for tid in ids:
        d = detail(tid)
        links = consumed_wakes._report_links(_entries(snap, tid), report_route)
        for w in (d["wakes"] or ()) if d else ():
            if not w["wake_id"] or w["wake_id"] in seen:
                continue
            seen.add(w["wake_id"])
            rows.append(consumed_wakes._row({**w, "report_link": links.get(str(w["wake_id"]))}))
    if kind == "report":
        # Only the wakes whose entry lists this report.
        listed = {str(w["wake_id"]) for t in ids for w in _entries(snap, t)
                  if any(Path(str(p)).name == name for p in (w.get("reports") or ()))}
        rows = [r for r in rows if r["id"] in listed]
    return {"threads": _thread_rows(snap, ids), "wakes": _with_focus(track, rows, focus_of)}


def _with_focus(track: str, rows: list[dict], focus_of: Callable[[str, str], str | None]) -> list[dict]:
    out = []
    for i, r in enumerate(rows):
        f = None
        if i < FOCUS_LIMIT:
            try:
                f = focus_of(track, r["id"])
            except Exception:  # noqa: BLE001 - a wake with no readable record has no focus
                f = None
        out.append({**r, "focus": f or None})
    return out
