# @scry.entry
# id: code.dashboard-core-instance-queue~9f5e32b8
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:wake-page", "wake-page",
#        "topic:instance-queue", "instance-queue", "topic:queue-tab",
#        "queue-tab", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   The queue of one instance of a track as data, for the Queue tab of the
#   wake view (originator request d6171f69, answers fk and fq, 2026-12-18):
#   the unread messages in the instance's inbox/ (arrived after its wake
#   booted, read at its next wake), its open followups in followup/ and its
#   blocked ones in followup/blocked-on-trigger/ with what each waits on.
#   Given a wake id, an open or blocked followup whose file name falls in
#   that wake's window carries filed_by_wake, and one stamped after the
#   window carries filed_later. count is the unread mail only (question
#   1080): the Queue tab lists that mail, and the Commitments tab draws the
#   open and blocked followups that earlier wakes filed. Three folder
#   reads; the events log is never read. Also:
#   instance queue, queue tab, GET /api/v1/tracks/{track}/instances/{n}/queue,
#   arrived during this wake, read at the next wake, filed by this wake,
#   unread count, owed from earlier wakes, blocked followups waiting on. latest_wake names the
#   instance's most recent wake, so a finished wake's tab links to it
#   (question 122 answered fr). Also: latest wake link, its queue now.
# rationale: >
#   No page showed one instance's queue; the Followups page narrows by
#   track only. The wake view knows its instance from the wake id.
# applies: >
#   changing the Queue tab of the wake view, adding a group to an
#   instance's queue, debugging a wrong queue count on a wake page
# seeded_questions:
#   - "Where does the wake view's Queue tab get its rows?"
#   - "instance queue endpoint arrived open blocked filed by this wake"
#   - "What does the Queue tab count?"
# @scry.entry.end
# @scry.bind dash-instance-queue report.reflect-worker-n2-wake-queue-tab-opinion~87f501dd
"""The queue of one instance: unread mail, open and blocked followups."""
from __future__ import annotations

import datetime as dt
import os
from pathlib import Path

from agent.dashboard.core import followups as core_fu
from agent.dashboard.core import track_instances as inst
from agent.dashboard.core import wakes as core_wakes
from agent.dashboard.core.reports import parse_when, split_frontmatter
from agent.lib import wake_id as _wid


def _mds(d: Path) -> list[Path]:
    try:
        return sorted(d / e.name for e in os.scandir(d) if e.is_file() and e.name.endswith(".md"))
    except OSError:
        return []


def _head(p: Path) -> tuple[dict, str]:
    try:
        return split_frontmatter(p.read_text(errors="replace")[:8192])
    except OSError:
        return {}, ""


def _since(hdr: dict, name: str) -> dt.datetime | None:
    return parse_when(hdr.get("consumed_at") or "") or parse_when(name[:20])


def _window(model, track: str, wake: str) -> tuple[str, str, bool] | None:
    """The wake's window as file-name stamps (start, end, 5 s slack) and
    whether it runs; None if no such wake."""
    w = core_wakes.wake_state(model, track, wake)
    started = _wid.started_at(wake)
    if w is None or started is None:
        return None
    ended = None
    if not w["running"] and w["meta"] and w["meta"].get("end"):
        try:
            ended = dt.datetime.fromtimestamp(float(w["meta"]["end"]), dt.timezone.utc)
        except (TypeError, ValueError):
            ended = None
    start = inst.ts_key(started, -5)
    end = inst.ts_key(ended or dt.datetime.now(dt.timezone.utc), 5)
    return start, end, bool(w["running"])


def instance_queue(model, track: str, n: int, wake: str | None = None) -> dict | None:
    """The queue of instance n of track; None when the track or instance does not exist."""
    d = model.dirs.get(track)
    if d is None or n not in inst.track_instance_numbers(d):
        return None
    root = inst.instance_dir(d, n)
    win = _window(model, track, wake) if wake else None
    running = bool(win and win[2])

    def filed(name: str) -> bool:
        return bool(win) and win[0] <= name[:20] <= win[1]

    def later(name: str) -> bool:
        # A name with no time stamp is not known to be newer, so it stays owed.
        return bool(win) and name[:2] == "20" and name[:20] > win[1]

    arrived = []
    for p in _mds(root / "inbox"):
        f = inst.message_fields(p)
        arrived.append({"name": p.name, "subject": f["subject"], "sender": f["sender"] or None,
                        "kind": f["kind"] or None, "at": f["at"], "id": f["id"]})
    open_ = []
    for p in _mds(root / "followup"):
        hdr, _body = _head(p)
        open_.append({"name": p.name, "title": inst.followup_subject(p), "since": _since(hdr, p.name),
                      "filed_by_wake": filed(p.name), "filed_later": later(p.name), "waiting_on": []})
    blocked = []
    for p in _mds(root / "followup" / "blocked-on-trigger"):
        hdr, body = _head(p)
        wo, heuristic = core_fu.waiting_from(hdr, body)
        blocked.append({"name": p.name, "title": inst.followup_subject(p), "since": _since(hdr, p.name),
                        "filed_by_wake": filed(p.name), "filed_later": later(p.name),
                        "waiting_on": [] if heuristic and wo == ["none"] else wo})
    # Newest first, as the mock: what changed lately is at the top.
    for rows, key in ((arrived, "at"), (open_, "since"), (blocked, "since")):
        rows.sort(key=lambda r: (r[key] or dt.datetime.min.replace(tzinfo=dt.timezone.utc), r["name"]),
                  reverse=True)
    # The tab shows the queue as it is now, so a finished wake's tab links
    # to the instance's latest wake (question 122, answer fr).
    latest = inst.latest_wake_of(model.wake_roots, track, n) or None
    return {"track": track, "instance": n, "wake": wake, "wake_running": running, "latest_wake": latest,
            "arrived": arrived, "open": open_, "blocked": blocked,
            "count": len(arrived)}


def fingerprint_paths(model, track: str, n: int) -> list[Path]:
    """The folders whose listing changes the answer."""
    d = model.dirs.get(track)
    if d is None:
        return []
    root = inst.instance_dir(d, n)
    return [root / "inbox", root / "followup", root / "followup" / "blocked-on-trigger"]
