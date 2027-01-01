# @scry.entry
# id: code.dashboard-core-thread-detail~eee3a171
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:dashboard-react"
#   - "dashboard-react"
#   - "topic:threads"
#   - "threads"
#   - "scope:dashboard"
#   - "dashboard"
#   - "read-model"
# summary: >
#   One thread's items for the thread page /th/<thread> (React migration
#   unit TR1, design 7.11.7): the linked messages (where each file is:
#   an inbox, a consumed folder, or gone), the followups found (state,
#   instance, who a blocked one waits on, checked and unchecked
#   acceptance items), the wakes (the ledger's entries newest first,
#   a running wake on top, turns and minutes null on a backfilled
#   entry) and the report paths the wake entries list. Each item
#   carries the route of the page that opens it, or null when no page
#   can. wakes is null when the ledger holds no wake for a done thread,
#   and reports is null when no entry lists a report and the ledger
#   cannot say whether one was written. No cost is returned. Also:
#   thread detail, thread page items, not known is null, running wake
#   on top, reports unknown N of M.
# rationale: >
#   The thread page draws four step bodies from one answer; what the
#   ledger cannot say has to reach the page as null, not as an empty
#   list, so the page can say "not known" and never "none".
# applies: >
#   adding an item or a field to the thread page, debugging a thread
#   page that shows not known, changing which route an item opens
# seeded_questions:
#   - "What does GET /api/v1/threads/{thread} return?"
#   - "Why is a thread's wakes list null?"
#   - "thread page items routes"
#   - "How does the thread page show a running wake?"
# implements: ["design.reflect-dashboard-react-migration~5ce94ef1"]
# @scry.entry.end
"""One thread's items: messages, followups, wakes, reports."""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from agent.dashboard.core import reports as _reports
from agent.dashboard.core import thread_facts as facts
from agent.dashboard.core import thread_state
from agent.dashboard.core import threads
from agent.lib import wake_id as _wid
from agent.runtime.holders import normalize_ts


def _iso(d) -> str | None:
    return d.strftime("%Y-%m-%dT%H:%M:%SZ") if d else None


def _num(v) -> int | float | None:
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def messages(snap: threads.Snapshot, track: str, led: dict) -> list[dict]:
    """Each linked message, oldest first, with where its file is now."""
    index = snap.messages.get(track, {})
    out = []
    for m in threads.messages_of(led["extras"]):
        hit = index.get(m["stem"])
        name = m["stem"] + ".md"
        where = hit[1] if hit else None
        out.append({
            "name": name, "at": m["at"], "is_correction": m["is_correction"],
            "sender": facts.sender_of(hit[0]) if hit else None,
            "id": facts.id_of(hit[0]) if hit else None,
            # inbox: no wake has read it. consumed: read. None: the file is gone.
            "where": where, "recorded_path": m["path"],
            # Also for waiting mail: the step shows its text (ask 750f2f03).
            "route": f"/t/{track}/cm/{name}" if hit and hit[2] else None,
        })
    return out


def followups(track: str, found: list[dict]) -> list[dict]:
    """Each followup found, oldest file name first."""
    out = []
    for f in sorted(found, key=lambda f: f["entry"]["name"]):
        e = f["entry"]
        counts = facts.acceptance_counts(e["path"])
        waits = [w for w in (f["waiting_on"] or []) if w and w != "none"]
        out.append({
            "name": e["name"], "state": f["state"], "instance": e["instance"] or 0,
            "running": f["running"],
            "busy": bool(f.get("busy")),
            "waiting_on": waits if f["state"] == "blocked" else None,
            "closed_at": f["closed_at"],
            "checked": counts[0] if counts else None,
            "unchecked": counts[1] if counts else None,
            "route": f"/f/{track}/{e['name']}",
        })
    return out


def wakes(track: str, entries: list[dict], running: list[tuple[int, str | None, str]],
          wake_route: Callable[[str, str], str | None]) -> list[dict]:
    """The ledger's wake entries newest first, the running ones on top.

    ``running``: (instance, wake id or None, when its lock was written)
    for each instance that holds one of the thread's open followups and
    has a wake running.
    """
    seen: set[str] = set()
    top = []
    for n, wid, since in sorted(running):
        if wid:
            seen.add(wid)
        top.append({
            "wake_id": wid, "running": True, "instance": n, "derived": False,
            "started_at": _iso(_wid.started_at(wid)) if wid else since,
            "ended_at": None, "model": None, "turns": None, "minutes": None, "reports": None,
            "route": wake_route(track, wid) if wid else None,
        })
    rest = []
    for w in entries:
        wid = str(w.get("wake_id") or "")
        if not wid or wid in seen:
            continue
        seen.add(wid)
        reports = w.get("reports")
        rest.append({
            "wake_id": wid, "running": False, "derived": bool(w.get("derived")),
            "instance": w.get("instance") if isinstance(w.get("instance"), int) else _wid.instance_of(wid),
            "started_at": _iso(_wid.started_at(wid)), "ended_at": normalize_ts(w.get("ended_at")),
            "model": w.get("model") or None, "turns": _num(w.get("turns")),
            "minutes": _num(w.get("wall_clock_min")),
            # A count when the entry holds a list; null when it does not say.
            "reports": len(reports) if isinstance(reports, list) else None,
            "route": wake_route(track, wid),
        })
    rest.sort(key=lambda r: (r["started_at"] or "", r["wake_id"]), reverse=True)
    return top + rest


def reports(entries: list[dict], report_route: Callable[[str], str | None],
            report_id: Callable[[str], str | None] = lambda _p: None,
            track: str = "") -> list[dict]:
    """Each report path the wake entries list, newest file name first.
    ``title`` is the one the Reports page shows for the file."""
    out = []
    for path in thread_state.report_paths(entries):
        name = Path(path).name
        out.append({"name": name, "path": path, "at": normalize_ts(name[:20]),
                    "title": _reports.display_title(Path(name), track),
                    "route": report_route(path), "scry_id": report_id(path)})
    out.sort(key=lambda r: r["name"], reverse=True)
    return out


def detail(snap: threads.Snapshot, thread: str, *, live_ids: Callable[[str], list[str]],
           wake_route: Callable[[str, str], str | None],
           report_route: Callable[[str], str | None],
           report_id: Callable[[str], str | None] = lambda _p: None) -> dict | None:
    """Everything the thread page draws; None when the ledger does not
    hold the thread."""
    led = snap.ledger.get(thread)
    row = next((r for r in snap.rows if r["id"] == thread), None)
    if led is None or row is None:
        return None
    track = row["track"]
    ex = led["extras"]
    stems = tuple(m["stem"] for m in threads.messages_of(ex))
    found = threads.followups_of(snap, track, stems)
    raw = ex.get("wakes") if isinstance(ex.get("wakes"), list) else None
    entries = [w for w in (raw or []) if isinstance(w, dict)]

    running: list[tuple[int, str | None, str]] = []
    if row["state"] == "working":
        locks = snap.running.get(track, {})
        ids = {_wid.instance_of(w): w for w in live_ids(track)}
        for n in sorted({(f["entry"]["instance"] or 0) for f in found if f["running"]}):
            running.append((n, ids.get(n), locks.get(n, "")))

    steps = row["steps"]
    wake_rows = wakes(track, entries, running, wake_route)
    report_rows = reports(entries, report_route, report_id, track)
    return {
        **row,
        "messages": messages(snap, track, led),
        "followups": followups(track, found),
        # null: the ledger holds no wake for a thread that is done.
        "wakes": None if steps["wakes"]["marker"] == "unknown" else wake_rows,
        # null: no entry lists a report and the ledger cannot say whether one was written.
        "reports": None if steps["report"]["marker"] == "unknown" else report_rows,
        "wakes_recorded": len(entries) if raw is not None else None,
        "reports_unknown": thread_state.reports_unknown(entries) if entries else None,
    }
