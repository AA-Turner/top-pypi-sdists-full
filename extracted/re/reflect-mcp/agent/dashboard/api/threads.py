# @scry.entry
# id: code.dashboard-api-threads~40aa888d
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:dashboard-react"
#   - "dashboard-react"
#   - "topic:threads"
#   - "threads"
#   - "topic:api"
#   - "api"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   GET /api/v1/threads and GET /api/v1/threads/{thread} (React
#   migration unit TR1, design 7.11.7). The list takes track (one name
#   or several separated by commas, the Tracks selection), state (open,
#   you, working, queued, blocked, done, a comma list of them for their
#   union, or all for no filter), from=you, q (text search over title,
#   track, message subjects and bodies; core/thread_search.py), page and
#   limit, and returns
#   a page of thread rows with the six filter counts and, for the
#   "All tracks" picker (unit TR6), each track's Open count (tracks).
#   The thread endpoint returns one thread with its messages, followups, wakes and
#   reports, each with the route that opens it or null. Both answer 503
#   with code unavailable when the scry database cannot be read, carry
#   an ETag built from the read model's stamp parts and answer 304 to a
#   conditional GET. A value the ledger cannot give is null. No cost is
#   returned. Pins (request 773692ac, 2026-12-19): with state=all (no
#   filter) the signed-in user's pinned threads come first across pages;
#   a state filter ignores pins; state=pinned (the dropped Pinned chip)
#   reads as all; each row and the thread carry pinned; POST and DELETE
#   /threads/{thread}/pin pin and unpin; GET /thread-pins lists the ids.
#   Pins are stored per user in agent/runtime/state/thread-pins.json
#   (core/thread_pins.py) and are part of both ETags. Also: threads API,
#   list_threads, get_thread, thread row schema, ledger unavailable 503,
#   pin_thread, unpin_thread, list_thread_pins, pinned first, state=all.
# rationale: >
#   The Threads list polls every 10 seconds; the answer has to be a 304
#   with no file read when nothing moved, and the same state function
#   has to feed the list, the thread page and the track's tab count.
# applies: >
#   adding a field or a filter to the Threads API, debugging a 503 from
#   /api/v1/threads, changing what the Threads ETag depends on
# seeded_questions:
#   - "What parameters does GET /api/v1/threads take?"
#   - "Why does /api/v1/threads answer 503?"
#   - "threads API ETag parts"
#   - "Where is the thread page's API?"
# implements: ["design.reflect-dashboard-react-migration~5ce94ef1"]
# @scry.entry.end
"""/api/v1/threads: the Threads list and one thread."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Callable, Literal

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel

from agent.dashboard import weblab as wl
from agent.dashboard.api import action_items as items_api
from agent.dashboard.api.http import ApiError, conditional_json, track_selection
from agent.dashboard.api.lists import date_bounds_or_422
from agent.dashboard.core import reports as core_reports
from agent.dashboard.core import thread_detail
from agent.dashboard.core import thread_pins
from agent.dashboard.core import thread_progress
from agent.dashboard.core import thread_search
from agent.dashboard.core import threads as core
from agent.dashboard.core import tracks as core_tracks
from agent.dashboard.core.paths import PATHS

State = Literal["done", "you", "working", "blocked", "queued", "unknown"]
Marker = Literal["done", "current", "pending", "warn", "unknown"]
StepName = Literal["message", "followup", "wakes", "report"]

_NM = {304: {"description": "Not modified"}, 503: {"description": "The ledger cannot be read"}}


class Step(BaseModel):
    marker: Marker
    # What the caption says: sent, unknown, you, waiting, open, closed,
    # not_read, not_found, none_by_rule, running, count, none_recorded,
    # not_yet, busy.
    kind: str
    at: str | None
    count: int | None
    names: list[str] | None


class Steps(BaseModel):
    message: Step
    followup: Step
    wakes: Step
    report: Step


class ThreadProgress(BaseModel):
    """The Wakes step's ring (weblab threads-remaining-ring, T1)."""

    turns: int
    # similar: compared with similar finished threads; none: fewer than
    # three similar ones; done: the thread is finished.
    source: Literal["similar", "none", "done"]
    # The 25th and 75th percentile of the total turns of similar threads
    # that ran at least this long.
    low: int | None
    high: int | None
    # Longer than 3 in 4 similar threads.
    past: bool
    # turns over high, and low over high.
    fraction: float
    range_from: float | None
    # The 25th and 75th percentile of all similar threads.
    usual_low: int | None
    usual_high: int | None


class ThreadRow(BaseModel):
    id: str
    title: str
    track: str
    sender: str | None
    from_you: bool | None
    asked_at: str | None
    closed_at: str | None
    # The newest time anything happened on the thread (question 1019).
    active_at: str | None = None
    state: State
    steps: Steps
    default_step: StepName
    # Whether the signed-in user pinned this thread (request 773692ac).
    pinned: bool = False
    # None without the weblab and with no figure to draw.
    progress: ThreadProgress | None = None


class ThreadCounts(BaseModel):
    open: int
    you: int
    working: int
    queued: int
    blocked: int
    done: int


class ThreadTrack(BaseModel):
    name: str
    open: int


class ThreadList(BaseModel):
    items: list[ThreadRow]
    counts: ThreadCounts
    # Each track that owns a thread with its Open count, for the "All
    # tracks" picker (unit TR6): honours from, ignores track, state, page.
    tracks: list[ThreadTrack]
    # The Open count of every thread, honouring from and ignoring track,
    # state and page: the picker's "All tracks" row. A thread with no
    # known track is in it and in no entry of `tracks`.
    all_open: int
    total: int
    page: int
    pages: int


class ThreadMessage(BaseModel):
    name: str
    at: str | None
    is_correction: bool
    sender: str | None
    where: Literal["inbox", "consumed"] | None
    recorded_path: str
    route: str | None
    #: The message's `id:` front-matter field (a UUID); None when the
    #: file is gone or has none.
    id: str | None = None


class ThreadFollowup(BaseModel):
    name: str
    state: Literal["open", "blocked", "done"]
    instance: int
    running: bool
    # Its instance's wake is running and is not working on this one.
    busy: bool = False
    waiting_on: list[str] | None
    closed_at: str | None
    checked: int | None
    unchecked: int | None
    route: str


class ThreadWake(BaseModel):
    wake_id: str | None
    running: bool
    derived: bool
    instance: int | None
    started_at: str | None
    ended_at: str | None
    model: str | None
    # The thread's share of the wake's turns, so it can be a fraction.
    turns: float | None
    minutes: float | None
    reports: int | None
    route: str | None


class ThreadReport(BaseModel):
    name: str
    path: str
    at: str | None
    route: str | None
    #: The title the Reports page shows for the file, built from its name
    #: ("Voice state callbar v0.10.496").
    title: str = ""
    #: The id of the report's @scry.entry marker; None without one.
    scry_id: str | None = None


class PinState(BaseModel):
    thread: str
    pinned: bool
    #: Every thread the user has pinned, in the order pinned.
    pins: list[str]


class PinList(BaseModel):
    pins: list[str]


class Thread(ThreadRow):
    messages: list[ThreadMessage]
    followups: list[ThreadFollowup]
    wakes: list[ThreadWake] | None
    reports: list[ThreadReport] | None
    wakes_recorded: int | None
    reports_unknown: int | None
    #: The action items that block this thread's followups, oldest first.
    action_items: list[items_api.ActionItemOut] = []


def _snapshot(track_dirs: Callable[[], dict[str, Path]]) -> tuple[core.Snapshot, dict[str, Path]]:
    dirs = track_dirs()
    try:
        return core.snapshot(dirs), dirs
    except core.LedgerUnavailable:
        raise ApiError(503, "unavailable", "The ledger cannot be read right now.")


def build_router(require_user, track_dirs: Callable[[], dict[str, Path]],
                 render_md: Callable[[str], str] = str) -> APIRouter:
    router = APIRouter()

    @router.get("/threads", response_model=ThreadList, operation_id="list_threads", responses=_NM)
    def list_threads(request: Request, track: str = "", state: str = "open",
                     from_: str = Query("", alias="from"),
                     page: int = Query(1, ge=1), limit: int = Query(30, ge=1, le=200),
                     q: str = "",
                     sort: str = "newest",
                     range_: str = Query("", alias="range"),
                     since: str = "", until: str = "",
                     email: str = Depends(require_user)):
        bounds = date_bounds_or_422(range_, since, until)
        # One filter or a comma list of them; no state filter is "all",
        # and a saved ?state=pinned (the chip dropped 2026-12-19) too.
        state_ = ",".join(core.states_of(state)) or core.ALL
        from_you = from_ == "you"
        snap, dirs = _snapshot(track_dirs)
        pins_file = thread_pins.path(PATHS.root)
        pinned = set(thread_pins.pins(pins_file, email))

        ring = wl.treatment(PATHS.root, email, thread_progress.FLAG) == "T1"
        live = thread_progress.live(snap) if ring else {}
        finished = thread_progress.finished(snap) if ring else []

        def read() -> ThreadList:
            # One track, or several separated by commas; a name that is no track is ignored.
            picked = track_selection(track, dirs)
            # The search comes first, so every count and the pager follow it.
            # Then the time window, on the time a card shows.
            rows = core.within(thread_search.search(snap, q), *bounds(), sort=sort)
            kept, counts = core.select(rows, tracks=picked, state=state_, from_you=from_you,
                                       pinned=pinned)
            kept = core.reorder(kept, sort, pinned if state_ == core.ALL else frozenset())
            pages = max(1, -(-len(kept) // limit))
            # Every track that owns a thread stays in the picker; its count follows the search.
            open_now = {t["name"]: t["open"] for t in core.track_counts(rows, known=set(dirs), from_you=from_you)}
            start = (min(page, pages) - 1) * limit
            return ThreadList(items=[ThreadRow(**r, pinned=r["id"] in pinned,
                                               progress=thread_progress.of(snap, r, finished, live) if ring else None)
                                     for r in kept[start:start + limit]],
                              counts=ThreadCounts(**counts), total=len(kept),
                              tracks=[ThreadTrack(name=t["name"], open=open_now.get(t["name"], 0)) for t in
                                      core.track_counts(snap.rows, known=set(dirs), from_you=from_you)],
                              all_open=core.all_open(rows, from_you=from_you),
                              page=min(page, pages), pages=pages)

        # A relative range moves with the clock: one answer a minute.
        clock = str(int(time.time() // 60)) if range_ else ""
        etag = ["threads", track, state_, str(int(from_you)), str(page), str(limit), q, sort,
                range_, clock, since, until, *snap.parts, thread_pins.fingerprint(pins_file, email),
                *(["ring-range", *(f"{k}:{round(v)}" for k, v in sorted(live.items()))] if ring else [])]
        return conditional_json(request, etag, read)

    @router.get("/threads/{thread}", response_model=Thread, operation_id="get_thread",
                responses={**_NM, 404: {"description": "No such thread"}})
    def get_thread(request: Request, thread: str, email: str = Depends(require_user)):
        if not core.THREAD_RE.match(thread):
            raise ApiError(404, "not_found", "No such thread.")
        snap, _dirs = _snapshot(track_dirs)
        led = snap.ledger.get(thread)
        if led is None:
            raise ApiError(404, "not_found", "No such thread.")
        root = PATHS.root
        model = core_tracks.Tracks(root)
        ring = wl.treatment(PATHS.root, email, thread_progress.FLAG) == "T1"
        live = thread_progress.live(snap) if ring else {}

        def wake_route(track: str, wake: str) -> str | None:
            return f"/w/{track}/{wake}" if model.wake_path(track, wake) is not None else None

        def report_route(path: str) -> str | None:
            name = Path(path).name
            return f"/r/{name}" if core_reports.find_report(root, name) is not None else None

        def report_id(path: str) -> str | None:
            p = core_reports.find_report(root, Path(path).name)
            return core_reports.scry_id(p) if p is not None else None

        def live_ids(track: str) -> list[str]:
            d = model.dirs.get(track)
            return model.live_ids(d) if d is not None else []

        def read() -> Thread:
            d = thread_detail.detail(snap, thread, live_ids=live_ids, wake_route=wake_route,
                                     report_route=report_route, report_id=report_id)
            if d is None:
                raise ApiError(404, "not_found", "No such thread.")
            refs = {f"{d['track']}/{f['name']}" for f in d["followups"]}
            progress = thread_progress.of(snap, d, thread_progress.finished(snap), live) if ring else None
            return Thread(**d, pinned=thread in thread_pins.pins(pins_file, email),
                          progress=progress,
                          action_items=items_api.items_for_refs(refs, render_md))

        pins_file = thread_pins.path(root)
        # The report folders are a part too: a report file that is moved
        # or removed changes the route its row carries.
        etag = ["thread", thread, *snap.parts, *core_reports.fingerprint(root),
                thread_pins.fingerprint(pins_file, email),
                *(["ring-range", f"{round(live.get(thread, 0))}"] if ring else [])]
        return conditional_json(request, etag, read)

    # ── pins (request 773692ac) ──────────────────────────────────────────
    # Stored on the box per signed-in user (core/thread_pins.py), so a pin
    # set on the phone shows on desktop. Nothing unpins a thread on its own.

    @router.get("/thread-pins", response_model=PinList, operation_id="list_thread_pins")
    def list_thread_pins(email: str = Depends(require_user)):
        return PinList(pins=thread_pins.pins(thread_pins.path(PATHS.root), email))

    @router.post("/threads/{thread}/pin", response_model=PinState, operation_id="pin_thread",
                 responses={404: {"description": "No such thread"}, 503: _NM[503]})
    def pin_thread(thread: str, email: str = Depends(require_user)):
        if not core.THREAD_RE.match(thread):
            raise ApiError(404, "not_found", "No such thread.")
        snap, _dirs = _snapshot(track_dirs)
        if snap.ledger.get(thread) is None:
            raise ApiError(404, "not_found", "No such thread.")
        have = thread_pins.pin(thread_pins.path(PATHS.root), email, thread)
        return PinState(thread=thread, pinned=True, pins=have)

    @router.delete("/threads/{thread}/pin", response_model=PinState, operation_id="unpin_thread",
                   responses={404: {"description": "No such thread"}})
    def unpin_thread(thread: str, email: str = Depends(require_user)):
        # A thread that has left the ledger can still be unpinned.
        if not core.THREAD_RE.match(thread):
            raise ApiError(404, "not_found", "No such thread.")
        have = thread_pins.unpin(thread_pins.path(PATHS.root), email, thread)
        return PinState(thread=thread, pinned=False, pins=have)

    return router
