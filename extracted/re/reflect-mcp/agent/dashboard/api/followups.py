# @scry.entry
# id: code.dashboard-api-followups~8341ccbc
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:followups", "followups",
#        "topic:react-migration", "react-migration", "topic:api", "api",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET /api/v1/followups and GET /api/v1/tracks/{track}/followups/{name}
#   (React migration unit P6, design 5.6 rows 23 and 24;
#   spec.reflect-dashboard-followups FR1 to FR3). The list takes state
#   (open, blocked, done, all; anything else is open), track and
#   waiting_on (ignored unless they name a value the page offers), cursor
#   (an offset) and limit, and returns {items, next_cursor, total, counts,
#   waiting_counts, tracks}, oldest first. Counts come from folder
#   listings; only the rows of the chosen state are parsed, and only the
#   rows on the page are read in full, so a page answers in milliseconds
#   with about 7,000 followup files. The reader returns the state, the
#   subject, the embedded message's header fields, the consumed time and
#   body_html. Both answer conditional GET. Also: followups API, followup
#   reader API, paged followups, waiting_on filter, FollowupList,
#   Followup, list_followups, get_followup.
# rationale: >
#   The React followups pages need the list in pages and the reader as
#   data. The legacy page read every file on each load.
# applies: >
#   adding a field to the followups API, changing the followups filters,
#   debugging a 404 on a followup, checking followups list speed
# seeded_questions:
#   - "What does GET /api/v1/followups return?"
#   - "How does the followups API page and filter?"
#   - "followups API waiting_on counts"
# implements: ["design.reflect-dashboard-react-migration~5ce94ef1"]
# @scry.entry.end
# @scry.bind p6 design.reflect-dashboard-react-migration~5ce94ef1 section 5.6, rows 23 and 24
"""/api/v1/followups: the followups list and one followup."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Callable, Literal

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel

from agent.dashboard.api.http import ApiError, conditional_json, file_fingerprint, track_selection
from agent.dashboard.api.lists import PreviewSize, TrackCount, date_bounds_or_422, track_counts
from agent.dashboard.api.reports import HeaderDetail
from agent.dashboard.core import followups as core
from agent.dashboard.core import list_search as ls
from agent.lib.inbox_protocol import read_kind
from agent.dashboard.core.reports import HEADER_SKIP, NAME_RE

State = Literal["open", "blocked", "done"]


class FollowupItem(BaseModel):
    name: str
    track: str
    instance: int | None
    state: State
    subject: str
    at: str | None
    paused: bool
    waiting_on: list[str]
    waiting_on_explicit: bool
    reason: str | None
    #: The start of the followup's text at the list's preview size; None when off.
    preview_html: str | None = None
    #: [before, hit, after] around a search word found only in the text.
    excerpt: list[str] | None = None


class FollowupCounts(BaseModel):
    open: int
    blocked: int
    done: int
    all: int


class WaitingCounts(BaseModel):
    originator: int
    external: int
    none: int


class FollowupList(BaseModel):
    items: list[FollowupItem]
    next_cursor: str | None = None
    total: int
    counts: FollowupCounts
    waiting_counts: WaitingCounts
    tracks: list[str]
    #: The list's preview size (the commitments_preview cookie).
    preview: PreviewSize = "off"
    #: Followups in the state tab, whatever the search, date, track and waiting filter.
    state_total: int = 0
    #: With facets=1: per track, the followups that would show with it picked.
    facets: list[TrackCount] | None = None


class Followup(BaseModel):
    name: str
    track: str
    instance: int | None
    state: State
    subject: str
    kind: str | None
    sender: str | None
    recipient: str | None
    sent_at: str | None
    consumed_at: str | None
    auto_created: bool
    details: list[HeaderDetail]
    body_html: str


def _s(v) -> str | None:
    return None if v in (None, "") else str(v)


def list_inputs(dirs: dict[str, Path]) -> tuple[list[dict], list[str]]:
    """(followup entries, what GET /followups depends on). The parts are
    also the "followups" change topic."""
    found, parts = core.entries(dirs)
    return found, [*parts, *core.file_parts(found)]


def build_router(require_user, render_md: Callable[[str], str],
                 track_dirs: Callable[[], dict[str, Path]]) -> APIRouter:
    router = APIRouter()

    @router.get("/followups", response_model=FollowupList, operation_id="list_followups",
                responses={304: {"description": "Not modified"}})
    def list_followups(request: Request,
                       state: str = "open", track: str = "", waiting_on: str = "",
                       cursor: str = "", limit: int = Query(50, ge=1, le=200),
                       q: str = Query("", max_length=200),
                       range_: str = Query("", alias="range"),
                       since: str = "", until: str = "",
                       facets: bool = False,
                       order: Literal["oldest", "newest"] = "oldest",
                       _email: str = Depends(require_user)):
        """Followups of one state, oldest first, or newest first with
        ``order=newest``. Filters (combined with
        "and"): ``track`` (comma-separated), ``waiting_on``, ``range``
        (1h, 3h, 24h, 7d, 30d back from now) or ``since`` and ``until``
        (ISO 8601, [since, until)) on the followup's time, and ``q``:
        words, each of which must start some word of the track, the file
        name or the followup's text. ``facets`` adds the count beside
        each track."""
        state_ = state if state in (*core.STATES, "all") else "open"
        try:
            offset = max(0, int(cursor)) if cursor else 0
        except ValueError:
            raise ApiError(422, "invalid_request", "cursor: not a cursor from this endpoint")
        bounds = date_bounds_or_422(range_, since, until)
        size = ls.preview_size(request.cookies, "commitments")
        search = ls.Search(q)
        dirs = track_dirs()
        found, parts = list_inputs(dirs)

        def head(e: dict) -> str:
            return f"{e['track']}\n{e['name']}".lower()

        def read() -> FollowupList:
            core.prune(found)
            # One track, or several separated by commas; a name that is no track is ignored.
            picked = track_selection(track, dirs)
            wo = waiting_on if waiting_on in core.WAITING or waiting_on in dirs else ""
            lo, hi = bounds()
            dated = lo is not None or hi is not None
            state_total = sum(1 for e in found if state_ == "all" or e["state"] == state_)
            # Date and search narrow every count; the track picks narrow all but the track counts.
            base = found
            if dated:
                base = [r for r in (core.light(e) for e in base)
                        if ls.in_range(r["when"].timestamp() if r["when"] else None, lo, hi)]
            if search:
                base = [e for e in base if search.matches(head(e), e["path"])]
            scoped = [e for e in base if e["track"] in picked] if picked else base
            counts = {s: 0 for s in core.STATES}
            for e in scoped:
                counts[e["state"]] += 1
            in_state = scoped if state_ == "all" else [e for e in scoped if e["state"] == state_]
            lit = [core.light(e) for e in in_state]
            waiting = {w: sum(1 for r in lit if w in r["waiting_on"]) for w in core.WAITING}
            shown = [r for r in lit if wo in r["waiting_on"]] if wo else lit
            shown.sort(key=core.sort_key, reverse=order == "newest")
            by_track: dict[str, int] = {}
            if facets:
                for r in (core.light(e) for e in base if state_ == "all" or e["state"] == state_):
                    if not wo or wo in r["waiting_on"]:
                        by_track[r["track"]] = by_track.get(r["track"], 0) + 1
            items = []
            for r in (core.full(r) for r in shown[offset:offset + limit]):
                hit = ls.text_excerpt(r["path"], head(r), search.words) if search else None
                preview = None
                if size != "off" and not hit:
                    f = core.read_followup(Path(r["path"]))
                    preview = ls.preview_of(f["markdown"], size, render_md)
                items.append(FollowupItem(
                    name=r["name"], track=r["track"], instance=r["instance"], state=r["state"],
                    subject=r["subj"], at=core.iso(r["when"]), paused=r["paused"],
                    waiting_on=r["waiting_on"], waiting_on_explicit=not r["waiting_on_heuristic"],
                    reason=r["reason"][:400] or None, preview_html=preview, excerpt=hit))
            nxt = str(offset + limit) if offset + limit < len(shown) else None
            return FollowupList(items=items, next_cursor=nxt, total=len(shown),
                                counts=FollowupCounts(**counts, all=len(scoped)),
                                waiting_counts=WaitingCounts(**waiting), tracks=sorted(dirs),
                                preview=size, state_total=state_total,
                                facets=track_counts(by_track) if facets else None)

        # A relative range moves with the clock: one answer a minute.
        clock = str(int(time.time() // 60)) if range_ else ""
        etag = ["followups", state_, track, waiting_on, str(offset), str(limit), size,
                " ".join(search.words), range_, clock, since, until, str(facets), order,
                *parts]
        return conditional_json(request, etag, read)

    @router.get("/tracks/{track}/followups/{name}", response_model=Followup,
                operation_id="get_followup",
                responses={304: {"description": "Not modified"},
                           404: {"description": "No such followup"}})
    def get_followup(request: Request, track: str, name: str,
                     _email: str = Depends(require_user)):
        d = track_dirs().get(track) if NAME_RE.match(track) else None
        hit = core.find(d, name) if d is not None else None
        if hit is None:
            raise ApiError(404, "not_found", "No such followup.")
        p, instance = hit

        def read() -> Followup:
            f = core.read_followup(p)
            emb = f["embedded"]
            details = [HeaderDetail(key=str(k), value=v if isinstance(v, str) else json.dumps(v, default=str))
                       for k, v in emb.items() if k not in HEADER_SKIP]
            html = render_md(f["markdown"]) if f["plain"] or f["markdown"].strip() else ""
            return Followup(name=name, track=track, instance=instance, state=f["state"],
                            subject=f["subj"], kind=_s(read_kind(emb.get("kind"))), sender=_s(emb.get("from")),
                            recipient=_s(emb.get("to")), sent_at=core.iso(f["sent"]),
                            consumed_at=core.iso(f["consumed"]), auto_created=f["auto_created"],
                            details=details, body_html=html)

        return conditional_json(request, ["followup", track, name, str(p), file_fingerprint([p])], read)

    return router
