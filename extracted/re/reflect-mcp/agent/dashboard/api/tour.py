# @scry.entry
# id: code.tour-work-feed-api~15d92bf0
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:tour-mode", "tour-mode", "topic:work-feed", "work-feed",
#        "topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:auth", "auth"]
# summary: >
#   Tour mode's work feed over /api/v1, for the instance's owner only (a
#   user with the inbox role, or --no-login mode). GET /tour/wakes lists
#   the running wakes; GET /tour/wakes/{track}/{wake}/work?cursor= returns
#   that wake's edits, writes, commands, outputs and tool calls after the
#   cursor. GET /tour/air?after= returns yesterday's and today's air log
#   (a focus or plan also as sanitised Markdown in html) and whether the
#   exporter is on. GET /tour/full?seq= returns the whole-file diff of
#   one aired edit or write (agent/lib/tour_full.py),
#   which is on no stream. GET /tour/queue?after=&wake= returns the next
#   ended wake to replay with its events, the minutes of air waiting and
#   the wakes to rerun (agent/lib/tour_queue.py); 404 unless the user is
#   on weblab tour T1. GET /tour/chat?wake= returns the originator's chat
#   lines behind an aired wake (agent/lib/tour_chat.py), same weblab.
#   Signed out is 401, any other
#   user 403. A dropped (private) wake is left out of the list and
#   answers dropped=true with no items.
#   Also: /api/v1/tour, list_tour_wakes, list_tour_work, owner only,
#   require_owner, U5, code view endpoint, get_tour_full, full diff,
#   get_tour_queue, replay queue, get_tour_chat, chat lines.
# rationale: >
#   The feed carries code and command output, so it must not be readable
#   by another signed-in user of the box.
# applies: >
#   calling the work feed, changing who may read it,
#   adding a tour mode endpoint
# seeded_questions:
#   - "What is the endpoint for the tour code view?"
#   - "Who may read /api/v1/tour?"
# depends_on:
#   - "code.tour-work-feed~e1b6aace"
# @scry.entry.end
"""/api/v1/tour: the running wakes, one wake's work, the air log, the
replay queue, the chat lines behind a wake and one edit's whole-file
diff, owner only."""
from __future__ import annotations

import datetime as dt
import os
import time
from pathlib import Path
from typing import Callable
from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from agent.dashboard.api.http import ApiError
from agent.dashboard.core import tracks as core
from agent.dashboard.core import wakes as core_wakes
from agent.dashboard.core import work_feed
from agent.dashboard.core.paths import PATHS
from agent.dashboard import weblab as wl
from agent.lib import tour_air, tour_chat, tour_full, tour_queue, users
from agent.lib.tour_private import CONFIG_REL
from agent.lib.tour_marks import Marks
from agent.lib import wake_id as _wid

_NO_STORE = {"Cache-Control": "no-store"}


#: A wake whose transcript changed within this many seconds is active.
ACTIVE_S = 180
#: Air events in one answer; an older one is not sent again.
AIR_PAGE = 1500


class TourWake(BaseModel):
    track: str
    wake: str
    instance: int
    #: Seconds since the wake's transcript last changed.
    quiet_s: int


class TourWakes(BaseModel):
    items: list[TourWake]
    #: Set only when no wake is active: when one last did something.
    last_activity: str | None = None


class AirEvent(BaseModel):
    """One event of the air log (agent/lib/tour_air.py): what may be
    shown to a viewer. Which fields are set depends on ``type``."""

    seq: int
    at: str
    type: str
    wake: str
    track: str
    instance: int
    word: str | None = None
    #: The listed tool or program beside the word "working".
    name: str | None = None
    turns: int | None = None
    elapsed_s: int | None = None
    files: int | None = None
    added: int | None = None
    removed: int | None = None
    passed: int | None = None
    failed: int | None = None
    repo: str | None = None
    path: str | None = None
    old: str | None = None
    new: str | None = None
    content: str | None = None
    command: str | None = None
    output: str | None = None
    error: bool | None = None
    tool: str | None = None
    args: str | None = None
    subject: str | None = None
    cut: bool | None = None
    #: A wake's focus or plan; empty clears the line.
    text: str | None = None
    #: ``text`` as sanitised Markdown.
    html: str | None = None


class TourFull(BaseModel):
    #: [mark, line] for the whole file around one edit or write; mark is
    #: " ", "-", "+" or "w" (a written file). Null when none was kept.
    rows: list[tuple[str, str]] | None = None


class TourAir(BaseModel):
    items: list[AirEvent]
    #: Pass back as ``after`` to get what came after these.
    cursor: int
    #: False while the config leaves the exporter off.
    enabled: bool


class TourQueueWake(BaseModel):
    """One ended wake of the replay queue or the rerun list."""

    wake: str
    track: str
    instance: int
    #: Pass as ``after`` once this wake has played.
    end_seq: int
    ended_at: str
    steps: int


class TourQueueNext(TourQueueWake):
    #: The wake's events in order, as they may air now.
    events: list[AirEvent]


class TourQueue(BaseModel):
    #: False while the config leaves the exporter off.
    enabled: bool
    next: TourQueueNext | None = None
    #: Air time of the queued wakes at the normal pace, ``next`` included.
    waiting_min: float
    #: Ended wakes to rerun, most steps first.
    reruns: list[TourQueueWake]


class TourChatEntry(BaseModel):
    """One line behind a wake. ``none``: no chat line; ``reason`` says so."""

    kind: Literal["typed", "asked", "answered", "none"]
    at: str
    #: What the originator typed, asked, or chose.
    text: str = ""
    #: The first paragraph of the reply, and it as sanitised Markdown.
    reply: str = ""
    reply_html: str = ""
    #: An answered question: its number and words.
    number: int | None = None
    question: str = ""
    question_html: str = ""
    #: The message it led to: target track and subject.
    to: str = ""
    subject: str = ""
    sender: str = ""
    reason: str = ""


class TourChat(BaseModel):
    #: At most three, newest first.
    items: list[TourChatEntry]


def _last_activity(root: Path) -> str | None:
    """The newest change of any track's newest wake transcript."""
    newest = 0.0
    wakes = Path(root) / "agent" / "runtime" / "wakes"
    try:
        tracks = list(os.scandir(wakes))
    except OSError:
        return None
    for track in tracks:
        try:
            last = max((n for n in os.listdir(track.path) if n[:4].isdigit()), default=None)
            if last:
                newest = max(newest, os.stat(os.path.join(
                    track.path, last, "transcript.jsonl")).st_mtime)
        except OSError:
            continue
    if not newest:
        return None
    return dt.datetime.fromtimestamp(newest, dt.timezone.utc).strftime(tour_air.STAMP)


_air_cache: dict[str, tuple[tuple, list[dict]]] = {}


def _air_events(root: Path) -> list[dict]:
    """Yesterday's and today's air events, read again only when a file changed."""
    now = dt.datetime.now(dt.timezone.utc)
    days = [(now - dt.timedelta(days=1)).strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")]
    stamp: list = [*days]
    # The config too: a word added to held_words applies at the next read.
    for path in (Path(root) / CONFIG_REL,
                 *(tour_air.air_dir(root) / f"{day}.jsonl" for day in days)):
        try:
            st = path.stat()
            stamp.append((st.st_mtime_ns, st.st_size))
        except OSError:
            stamp.append(None)
    held = _air_cache.get(str(root))
    if held is None or held[0] != tuple(stamp):
        events = [e for day in days for e in tour_air.read_events(root, day)]
        held = _air_cache[str(root)] = (tuple(stamp), events)
    return held[1]


class WorkEvent(BaseModel):
    """One step of a wake. Which fields are set depends on ``kind``:
    edit (path, old, new), write (path, content), command (line), output
    (the command's ``id``, output, error), tool (name, args), failed (the
    ``id`` of an edit, write or call that did not happen). ``cut`` names
    the fields that were shortened."""

    kind: Literal["edit", "write", "command", "output", "tool", "failed"]
    id: str
    cut: list[str]
    path: str | None = None
    old: str | None = None
    new: str | None = None
    content: str | None = None
    line: str | None = None
    output: str | None = None
    error: bool | None = None
    name: str | None = None
    args: str | None = None


class TourWork(BaseModel):
    items: list[WorkEvent]
    #: Pass back as ``cursor`` to get what came after these.
    cursor: str
    #: The cursor passed in no longer counts: drop what you hold.
    reset: bool
    #: The wake touched a private path: show nothing of it.
    dropped: bool
    #: More events are waiting now.
    more: bool
    running: bool


def build_router(require_user, render_md: Callable[[str], str]) -> APIRouter:
    router = APIRouter()

    def require_owner(email: str = Depends(require_user)) -> str:
        if email != "local" and not users.has_role(
                email, "inbox", users_file=PATHS.secrets / "users.yaml"):
            raise ApiError(403, "forbidden", "Only this instance's owner can see this.")
        return email

    @router.get("/tour/wakes", response_model=TourWakes, operation_id="list_tour_wakes")
    def list_tour_wakes(_email: str = Depends(require_owner)):
        model = core.Tracks(PATHS.root)
        feeds = work_feed.store(PATHS.root)
        items = []
        for track, d in sorted(model.dirs.items()):
            for wake in model.live_ids(d):
                path = model.wake_path(track, wake)
                if path is None or feeds.dropped(path):
                    continue
                try:
                    quiet = max(0, int(time.time() - path.stat().st_mtime))
                except OSError:
                    quiet = ACTIVE_S
                items.append(TourWake(track=track, wake=wake,
                                      instance=_wid.instance_of(wake), quiet_s=quiet))
        last = None
        if not any(w.quiet_s < ACTIVE_S for w in items):
            last = _last_activity(PATHS.root)
        body = TourWakes(items=items, last_activity=last)
        return JSONResponse(body.model_dump(mode="json", exclude_none=True), headers=_NO_STORE)

    @router.get("/tour/air", response_model=TourAir, operation_id="list_tour_air")
    def list_tour_air(after: int = Query(0, ge=0), _email: str = Depends(require_owner)):
        events = [e for e in _air_events(PATHS.root) if e.get("seq", 0) > after][-AIR_PAGE:]
        events = with_html(events)
        marks = Marks.load(PATHS.root)
        body = TourAir(items=events, enabled=bool(marks and marks.enabled),
                       cursor=max((e.get("seq", 0) for e in events), default=after))
        return JSONResponse(body.model_dump(mode="json", exclude_none=True), headers=_NO_STORE)

    def with_html(events: list[dict]) -> list[dict]:
        # A plan's single newlines are kept as line breaks.
        return [{**e, "html": render_md(e["text"].replace("\n", "  \n"))}
                if e.get("type") in ("focus", "plan") and e.get("text") else e
                for e in events]

    @router.get("/tour/queue", response_model=TourQueue, operation_id="get_tour_queue",
                responses={404: {"description": "Tour mode is not on for this user"}})
    def get_tour_queue(after: int = Query(0, ge=0), wake: str = Query("", max_length=120),
                       email: str = Depends(require_owner)):
        if wl.treatment(PATHS.root, email, "tour") != "T1":
            raise ApiError(404, "not_found", "Not found.")
        queue = tour_queue.read_queue(PATHS.root, after=after, wake=wake)

        def row(w) -> dict:
            return {"wake": w.wake, "track": w.track, "instance": w.instance,
                    "end_seq": w.end_seq, "ended_at": w.ended_at, "steps": w.steps}

        body = TourQueue(
            enabled=queue.enabled, waiting_min=round(queue.waiting_s / 60, 1),
            next=None if queue.next is None
            else {**row(queue.next), "events": with_html(queue.next.events)},
            reruns=[row(w) for w in queue.reruns])
        return JSONResponse(body.model_dump(mode="json", exclude_none=True), headers=_NO_STORE)

    @router.get("/tour/chat", response_model=TourChat, operation_id="get_tour_chat",
                responses={404: {"description": "No such wake on the tour"}})
    def get_tour_chat(wake: str = Query(..., min_length=1, max_length=120),
                      email: str = Depends(require_owner)):
        found = (tour_chat.entries_for(PATHS.root, wake)
                 if wl.treatment(PATHS.root, email, "tour") == "T1" else None)
        if found is None:
            raise ApiError(404, "not_found", "Not found.")
        for e in found:
            for field in ("reply", "question"):
                if e.get(field):
                    e[f"{field}_html"] = render_md(e[field])
        body = TourChat(items=found)
        return JSONResponse(body.model_dump(mode="json", exclude_none=True), headers=_NO_STORE)

    @router.get("/tour/full", response_model=TourFull, operation_id="get_tour_full")
    def get_tour_full(seq: int = Query(..., ge=1), _email: str = Depends(require_owner)):
        # Only an event the air feed still shows: a dropped wake has none.
        event = next((e for e in _air_events(PATHS.root) if e.get("seq") == seq
                      and e.get("type") in ("edit", "write")), None)
        rows = tour_full.read(PATHS.root, event) if event else None
        return JSONResponse({"rows": rows}, headers=_NO_STORE)

    @router.get("/tour/wakes/{track}/{wake}/work", response_model=TourWork,
                operation_id="list_tour_work",
                responses={404: {"description": "No such wake"}})
    def list_tour_work(track: str, wake: str, cursor: str = Query("", max_length=40),
                       _email: str = Depends(require_owner)):
        w = core_wakes.wake_state(core.Tracks(PATHS.root), track, wake)
        if w is None:
            raise ApiError(404, "not_found", "No such wake.")
        if not w["running"]:
            body = TourWork(items=[], cursor="", reset=False, dropped=False,
                            more=False, running=False)
        else:
            body = TourWork(running=True, **work_feed.store(PATHS.root).read(w["path"], cursor))
        return JSONResponse(body.model_dump(mode="json", exclude_none=True), headers=_NO_STORE)

    return router
