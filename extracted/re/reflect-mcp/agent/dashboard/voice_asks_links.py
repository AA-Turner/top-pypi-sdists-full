# @scry.entry
# id: code.voice-asks-links~5b8e2f41
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:asks-page", "asks-page", "topic:threads", "threads", "scope:dashboard", "dashboard", "directives"]
# summary: >
#   The links of a "Set in motion" card on the Asks page (GET /voice/asks/index): for each directive
#   an ask sent, the wake working on it (the running one, else the newest with a transcript, and how
#   many there were), its deliverable thread (/th/...) and the followup the receiving track filed
#   (the commitment page, /f/<track>/<name>). It reuses the Threads read model (dashboard/core/threads
#   and thread_detail.wakes), so a card links what the thread page shows. Also: ask directive links,
#   set in motion links, wake thread commitment link, directive to thread join, directive to wake join.
# rationale: >
#   The originator asked on 2026-12-26 to get from an ask to the wake, thread and commitment of each
#   directive it sent; a card with no join shows no link rather than a dead one.
# applies: >
#   changing what a directive card of the Asks page links to, debugging a missing link on /asks
# seeded_questions:
#   - "How does a Set in motion card find its wake, thread and followup?"
#   - "Why does a directive card have no thread link?"
# @scry.entry.end
# @scry.bind voice-asks-links~5b8e2f41 code.voice-asks-index~3f6b1c8a
"""Wake, thread and commitment links for the directives of an ask."""
from __future__ import annotations

import logging
import threading
import time
from pathlib import Path

from agent.dashboard.core import thread_detail
from agent.dashboard.core import thread_facts as facts
from agent.dashboard.core import threads
from agent.dashboard.core import tracks as core_tracks
from agent.dashboard.core.paths import PATHS
from agent.lib import wake_id as _wid

_log = logging.getLogger(__name__)

# The read model stats every track's folders, so it is kept as long as the directive scan.
CACHE_S = 20.0

_lock = threading.Lock()
_cache: dict = {"at": 0.0, "root": "", "read": None}


def reset() -> None:
    """Forget the kept read model (tests)."""
    with _lock:
        _cache.update(at=0.0, root="", read=None)


def _read() -> tuple:
    """(Tracks model, Snapshot or None, {(track, message stem): thread id},
    links already worked out), kept for CACHE_S."""
    root = str(PATHS.root)
    with _lock:
        if _cache["read"] is not None and _cache["root"] == root and time.time() - _cache["at"] < CACHE_S:
            return _cache["read"]
    model = core_tracks.Tracks(PATHS.root)
    by_stem: dict[tuple[str, str], str] = {}
    try:
        snap = threads.snapshot(model.dirs)
    except threads.LedgerUnavailable:
        _log.warning("asks links: the ledger cannot be read", exc_info=True)
        snap = None
    else:
        for tid, led in snap.ledger.items():
            owner = str(led["extras"].get("owning_track") or "")
            for m in threads.messages_of(led["extras"]):
                by_stem[(owner, m["stem"])] = tid
    read = (model, snap, by_stem, {})
    with _lock:
        _cache.update(at=time.time(), root=root, read=read)
    return read


def _commitment(found: list[dict]) -> dict | None:
    """The followup to link: an open one, else a blocked one, else the newest done."""
    rank = {"running": 0, "blocked": 1, "done": 2}
    newest = sorted(found, key=lambda f: f["name"], reverse=True)
    return min(newest, key=lambda f: rank.get(f["state"], 3), default=None)


def _work(directive: dict, read: tuple) -> tuple[str, str | None, list[dict], list]:
    """(track, thread, followups, live wakes) of one directive. A live wake
    is (instance, wake id, lock time) of a wake that records it is working
    on one of the directive's open followups."""
    model, snap, by_stem, _done = read
    track, stem = directive.get("track") or "", directive.get("stem") or ""
    thread = by_stem.get((track, stem))
    found = list(directive.get("followups") or ())
    if not found and snap is not None and stem:
        # A followup without the ask_id line: the Threads matcher still names it.
        # The scan's word for an open followup is "running".
        found = [{"name": f["entry"]["name"], "state": "running" if f["state"] == "open" else f["state"],
                  "instance": f["entry"]["instance"] or 0}
                 for f in threads.followups_of(snap, track, (stem,))]
    d = model.dirs.get(track)
    running: list[tuple[int, str | None, str]] = []
    open_on = {f["instance"] for f in found if f["state"] == "running"}
    if d is not None and open_on:
        locks = facts.running_instances(d)
        ids = {_wid.instance_of(w): w for w in model.live_ids(d)}
        # The same rule as the thread page: a wake is this directive's only
        # while it records it is working on one of its commitments.
        running = [(n, ids[n], locks[n]) for n in sorted(open_on)
                   if n in locks and n in ids
                   and any(facts.works_on(facts.working_on(d, n), f["name"])
                           for f in found if f["state"] == "running" and f["instance"] == n)]
    return track, thread, found, running


def unworked(directive: dict, read: tuple) -> bool:
    """An open commitment that no running wake is working on: "queued", not
    "running" (question 982). False where that cannot be told."""
    if directive.get("state") != "running":
        return False
    track, _thread, found, running = _work(directive, read)
    return read[0].dirs.get(track) is not None and bool(found) and not running


def links_for(directive: dict, read: tuple) -> dict:
    """{wake, thread, followup} for one directive; each None when there is nothing to link."""
    model, snap, _by_stem, _done = read
    track, thread, found, running = _work(directive, read)
    commitment = _commitment(found)

    def route(t: str, wake: str) -> str | None:
        return f"/w/{t}/{wake}" if model.wake_path(t, wake) is not None else None

    entries: list[dict] = []
    if snap is not None and thread:
        raw = snap.ledger[thread]["extras"].get("wakes")
        entries = [w for w in raw if isinstance(w, dict)] if isinstance(raw, list) else []
    rows = thread_detail.wakes(track, entries, running, route)
    latest = next((w for w in rows if w["route"]), None)
    return {
        "wake": {"href": latest["route"], "running": latest["running"], "count": len(rows)} if latest else None,
        "thread": f"/th/{thread}" if thread else None,
        "followup": f"/f/{track}/{commitment['name']}" if commitment else None,
    }


def attach(asks: list[dict]) -> None:
    """Give every directive of every ask its ``links``. The directive dicts
    are shared with the scan's cache, so each row gets copies."""
    if not any(a.get("directives") for a in asks):
        return
    try:
        read = _read()
    except Exception:  # noqa: BLE001 - the page lists asks without links
        _log.warning("asks links: not read", exc_info=True)
        return
    for a in asks:
        out = []
        for d in a.get("directives") or ():
            row = {k: v for k, v in d.items() if k not in ("stem", "followups")}
            try:
                # Worked out once per CACHE_S: the page asks every 5 s.
                key = (d.get("track"), d.get("stem"))
                if key not in read[3]:
                    read[3][key] = (links_for(d, read), unworked(d, read))
                row["links"], queued = read[3][key]
                if queued:
                    row["state"] = "queued"
            except Exception:  # noqa: BLE001 - one bad directive loses only its links
                _log.warning("asks links: no links for %s", d.get("subject"), exc_info=True)
            out.append(row)
        a["directives"] = out
