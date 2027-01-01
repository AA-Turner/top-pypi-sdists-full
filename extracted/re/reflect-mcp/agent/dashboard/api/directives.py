# @scry.entry
# id: code.dashboard-api-directives~8a60189a
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard-react", "dashboard-react", "topic:directives", "directives",
#        "topic:api", "api", "scope:dashboard", "dashboard"]
# summary: >
#   GET /api/v1/directives (state all, draft, sent, picked or done; track;
#   q; page, limit), GET /api/v1/directives/drafts (the unsent draft count
#   the Inbox badge adds) and GET /api/v1/directives/item?key= (one
#   directive or draft with its text, commitments, wakes and reports). Rows
#   come from core/directives.py. Read only. Also: directives API,
#   list_directives, get_directive, count_drafts.
# rationale: >
#   The Directives page and the Inbox badge read the same rows.
# applies: >
#   adding a field or filter to the Directives page, debugging the draft
#   count on the Inbox badge
# seeded_questions:
#   - "What parameters does GET /api/v1/directives take?"
#   - "Where does the Inbox badge's draft count come from?"
# @scry.entry.end
"""/api/v1/directives: every directive and unsent draft."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Literal

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel

from agent.dashboard.api.http import ApiError, conditional_json, track_selection
from agent.dashboard.core import directives as core
from agent.dashboard.core import reports as core_reports
from agent.dashboard.core import thread_detail, threads
from agent.dashboard.core import tracks as core_tracks
from agent.dashboard.core.paths import PATHS
from agent.lib import drafts
from agent.lib import wake_id as _wid

DirectiveState = Literal["draft", "sent", "picked", "done"]
_NM = {304: {"description": "Not Modified"}}


class DirectiveRow(BaseModel):
    key: str
    kind: str
    track: str
    title: str
    sender: str | None
    at: str | None
    done_at: str | None
    state: DirectiveState
    # A picked directive: working, you, blocked, queued or unknown; a sent
    # one held by dispatch: held.
    sub: str | None
    thread: str | None


class DirectiveCounts(BaseModel):
    all: int
    draft: int
    sent: int
    picked: int
    done: int


class DirectiveTrack(BaseModel):
    name: str
    count: int


class DirectiveList(BaseModel):
    items: list[DirectiveRow]
    counts: DirectiveCounts
    total: int
    page: int
    pages: int
    tracks: list[DirectiveTrack]


class DraftCount(BaseModel):
    count: int


class DirectiveCommitment(BaseModel):
    name: str
    state: str
    route: str
    waiting_on: list[str] | None
    closed_at: str | None


class DirectiveWake(BaseModel):
    wake_id: str | None
    running: bool
    started_at: str | None
    route: str | None


class DirectiveReport(BaseModel):
    name: str
    title: str
    at: str | None
    route: str | None


class Directive(DirectiveRow):
    body_html: str
    # The draft's one-line summary; None for a sent message.
    summary: str | None
    message_route: str | None
    thread_route: str | None
    # A draft's own page.
    draft_route: str | None
    commitments: list[DirectiveCommitment]
    # The wakes and reports of the directive's thread; empty without one.
    wakes: list[DirectiveWake]
    reports: list[DirectiveReport]


def build_router(require_user, track_dirs: Callable[[], dict[str, Path]],
                 render_md: Callable[[str], str] = str) -> APIRouter:
    router = APIRouter()

    @router.get("/directives", response_model=DirectiveList, operation_id="list_directives", responses=_NM)
    def list_directives(request: Request, track: str = "",
                        state: Literal["all", "draft", "sent", "picked", "done"] = "all",
                        q: str = "", page: int = Query(1, ge=1), limit: int = Query(30, ge=1, le=200),
                        email: str = Depends(require_user)):
        dirs = track_dirs()
        model = core.model(PATHS.root, dirs)

        def read() -> DirectiveList:
            picked = track_selection(track, dirs)
            kept, counts, per_track = core.select(model.rows, tracks=picked, state=state, q=q)
            pages = max(1, -(-len(kept) // limit))
            at = min(page, pages)
            return DirectiveList(
                items=[DirectiveRow(**r) for r in kept[(at - 1) * limit:at * limit]],
                counts=DirectiveCounts(**counts), total=len(kept), page=at, pages=pages,
                tracks=[DirectiveTrack(name=n, count=c) for n, c in sorted(per_track.items())])

        return conditional_json(request, ["directives", track, state, q, str(page), str(limit), *model.parts], read)

    @router.get("/directives/drafts", response_model=DraftCount, operation_id="count_drafts", responses=_NM)
    def count_drafts(request: Request, email: str = Depends(require_user)):
        count = len(drafts.list_drafts(root=PATHS.root))
        return conditional_json(request, ["directive-drafts", str(count)], lambda: DraftCount(count=count))

    @router.get("/directives/item", response_model=Directive, operation_id="get_directive",
                responses={**_NM, 404: {"description": "No such directive"}})
    def get_directive(request: Request, key: str, email: str = Depends(require_user)):
        model = core.model(PATHS.root, track_dirs())
        # Only a key the model holds names a file, so a made-up one reads nothing.
        row = next((r for r in model.rows if r["key"] == key), None)
        if row is None:
            raise ApiError(404, "not_found", "No such directive.")
        parts = ["directive", key, *model.parts, *core_reports.fingerprint(PATHS.root)]
        return conditional_json(request, parts, lambda: _detail(model, row, render_md))

    return router


def _detail(model: core.Model, row: dict, render_md: Callable[[str], str]) -> Directive:
    if row["kind"] == "draft":
        try:
            d = drafts.find(row["key"][len(core.DRAFT_PREFIX):], PATHS.root)
        except drafts.DraftError:
            raise ApiError(404, "not_found", "No such directive.")
        return Directive(**row, body_html=render_md(d["body"]), summary=d["extras"].get("draft_summary") or None,
                         message_route=None, thread_route=None, draft_route=f"/scry/{d['id']}",
                         commitments=[], wakes=[], reports=[])
    root = PATHS.root
    track, stem = row["track"], row["key"].split("/", 1)[1]
    path = model.paths[row["key"]]
    head = core.head(path)
    if head is None:
        raise ApiError(404, "not_found", "No such directive.")
    found = threads.followups_of(model.snap, track, (stem,))
    led = model.snap.ledger.get(row["thread"] or "")
    wakes_raw = (led or {}).get("extras", {}).get("wakes")
    entries = [w for w in wakes_raw if isinstance(w, dict)] if isinstance(wakes_raw, list) else []
    tracks_model = core_tracks.Tracks(root)

    def wake_route(t: str, wake: str) -> str | None:
        return f"/w/{t}/{wake}" if tracks_model.wake_path(t, wake) is not None else None

    def report_route(p: str) -> str | None:
        name = Path(p).name
        return f"/r/{name}" if core_reports.find_report(root, name) is not None else None

    working = sorted({(f["entry"]["instance"] or 0) for f in found if f["running"]})
    running = []
    if working:
        d = tracks_model.dirs.get(track)
        live = {_wid.instance_of(w): w for w in (tracks_model.live_ids(d) if d is not None else [])}
        running = [(n, live.get(n), model.snap.running.get(track, {}).get(n, "")) for n in working]
    message_route = f"/msg/{head['msg_id']}" if head["msg_id"] else f"/t/{track}/cm/{stem}.md"
    return Directive(
        **row, body_html=render_md(core.body_of(path)), summary=None, message_route=message_route,
        thread_route=f"/th/{row['thread']}" if row["thread"] else None, draft_route=None,
        commitments=[DirectiveCommitment(**{k: f[k] for k in ("name", "state", "route", "waiting_on", "closed_at")})
                     for f in thread_detail.followups(track, found)],
        wakes=[DirectiveWake(**{k: w[k] for k in ("wake_id", "running", "started_at", "route")})
               for w in thread_detail.wakes(track, entries, running, wake_route)],
        reports=[DirectiveReport(**{k: r[k] for k in ("name", "title", "at", "route")})
                 for r in thread_detail.reports(entries, report_route, track=track)],
    )
