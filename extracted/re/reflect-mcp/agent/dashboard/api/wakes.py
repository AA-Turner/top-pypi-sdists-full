# @scry.entry
# id: code.dashboard-api-wakes~cc5fc70d
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:wakes", "wakes",
#        "topic:wake-log", "wake-log", "topic:api", "api",
#        "topic:react-migration", "react-migration",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET /api/v1/wakes, GET /api/v1/tracks/{track}/wakes/{wake} (and its
#   /briefing, the wake view's Briefing tab) and GET
#   /api/v1/tracks/{track}/wakes/{wake}/events (React migration unit P5,
#   design 5.6 rows 18 to 20; spec.reflect-dashboard-wakes FR1 to FR4).
#   The list returns the wakes running now, one page of 40 recorded
#   wakes, every track name for the picker, and the track and cursor it
#   applied (an unknown track or a cursor that is not a wake id is
#   ignored, as the page ignores them). The wake returns its row, the
#   view a bare URL opens (report once it has finished and wrote one,
#   else log) and each report as rendered Markdown with its path. The
#   events route is the log's cursor tail: structured events from a byte
#   offset, about 1 MB of transcript an answer, with `more`, `running`,
#   `report` and the finished wake's cost; it sends no ETag. The first
#   read asks for channel posts with posts=1 and repeats the returned
#   posts_cursor until `more` is false, so posts are placed once.
#   Also: wakes API, wake list endpoint, wake detail endpoint, wake
#   events endpoint, at= cursor, live tail, WakesPage, WakeDetail,
#   WakeEvents, posts_cursor, text_html. GET
#   /api/v1/tracks/{track}/wakes/{wake}/context is the wake page header's
#   facts (WakeContext; core/wake_context.py, request 90e78de0). The
#   detail route answers 404 `other_install` when {track} is the install
#   id of another instance (agent/lib/wake_ref.py, split CS16).
# rationale: >
#   The React Wakes list and wake page read these three routes and
#   nothing else. The log leaves the server as data so the page draws
#   it under any theme.
# applies: >
#   adding a field to the Wakes list or the wake page, changing the wake
#   tail's contract, debugging a wake log that repeats or drops a
#   channel post, debugging a Wakes list that does not refresh
# seeded_questions:
#   - "What does GET /api/v1/wakes return?"
#   - "Which endpoint serves a wake's briefing?"
#   - "How does the React wake page tail a running wake?"
#   - "What is posts_cursor on the wake events endpoint?"
#   - "Why does the wake events endpoint send no ETag?"
#   - "api wakes events at more running report"
# @scry.entry.end
# @scry.bind p5 design.reflect-dashboard-react-migration~5ce94ef1 section 5.6, rows 18 to 20
"""/api/v1/wakes and one wake with its log."""
from __future__ import annotations

import datetime as dt
import html
import re
import time
from typing import Callable, Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from agent.dashboard.api import track_models as M
from agent.dashboard.api.http import ApiError, conditional_json, file_fingerprint, track_selection
from agent.dashboard.api.lists import PreviewSize, TrackCount, date_bounds_or_422, track_counts
from agent.dashboard.core import list_search as ls
from agent.dashboard.core import reports as core_reports
from agent.dashboard.core import tracks as core
from agent.dashboard.core import wake_briefing as core_briefing
from agent.dashboard.core import wake_log
from agent.dashboard.core import wake_context as core_context
from agent.dashboard.core import wake_timeline as core_timeline
from agent.dashboard.core import wakes as core_wakes
from agent.dashboard.core.paths import PATHS
from agent.lib import histref, wake_ref
from agent.lib import wake_id as _wid

_NM = {304: {"description": "Not modified"}}
_NF = {404: {"description": "No such wake"}}


class WakesPage(BaseModel):
    items: list[M.WakeItem]
    live: list[M.WakeItem]
    next_cursor: str | None = None
    tracks: list[str]
    # The filter in use: one track, or several joined by commas; None for no filter.
    track: str | None
    cursor: str | None
    #: The list's preview size (the wakes_preview cookie).
    preview: PreviewSize = "off"
    #: True when a search, date or status filter is on.
    filtered: bool = False
    #: With one track picked and no filter on: the labels (n0, n1 ...) of
    #: its instances that have no wake running. None otherwise.
    idle: list[str] | None = None
    #: With facets=1: per track, the wakes that would show with it picked
    #: (recorded and running, the first page's way of counting).
    facets: list[TrackCount] | None = None
    #: With facets=1: per status, the wakes that would show with it picked.
    status_counts: dict[str, int] | None = None


class TimelineTrack(BaseModel):
    name: str
    max_instances: int


# One wake of the timeline: wake id, index into ``tracks``, instance,
# start, end (None while it runs), slept cleanly (0 or 1), turns, cost
# in cents, a start that did no work (0 or 1). Times are epoch seconds.
TimelineWake = tuple[str, int, int, int, int | None, int, int, int, int]


class WakeTimeline(BaseModel):
    """Every wake that ran inside the window ``start`` to ``now``."""
    range: Literal["1h", "3h", "24h", "7d"]
    start: int
    now: int
    tracks: list[TimelineTrack]
    wakes: list[TimelineWake]
    # The filter in use: one track, or several joined by commas; None for no filter.
    track: str | None


class WakeReport(BaseModel):
    name: str
    title: str
    path: str
    body_html: str


class WakeDetail(BaseModel):
    wake: M.WakeItem
    default_view: Literal["report", "log"]
    reports: list[WakeReport]


class WakeBriefingSession(BaseModel):
    """The briefing of an earlier session of the same wake (briefing.attempt-N.md)."""
    n: int
    path: str
    body_html: str


class WakeBriefing(BaseModel):
    """What the wake was told when it started: the Briefing tab.
    ``kept`` false means there is no briefing.md; ``started_before``
    that the wake is older than the files."""
    kept: bool
    started_before: bool
    path: str | None
    body_html: str | None
    #: Newest first; empty unless the wake started its session again.
    earlier: list[WakeBriefingSession]


class WakeSent(BaseModel):
    """One message the wake sent: the recipient and its inbox file."""
    to: str
    name: str
    href: str


class WakeStarter(BaseModel):
    """One message that started the wake: the wake's Started by tab.
    ``preview`` is the start of the body as plain text (the whole of a
    short one); ``body_html`` the whole body, rendered. ``href`` is null
    when the message file is no longer found."""
    title: str
    href: str | None
    sender: str | None
    kind: str | None
    at: str | None
    preview: str | None
    body_html: str | None


class WakeFiled(M.InstanceFollowup):
    """One commitment the wake filed: the wake's Commitments tab."""
    at: str | None


class WakeCriterion(BaseModel):
    html: str
    #: True or False when the source has a check box; None when it has none.
    done: bool | None


class WakeGoal(BaseModel):
    """What a wake is trying to do: from a directive it works on (``title``
    and ``href`` name it) or as the wake recorded it with set_plan."""
    source: Literal["directive", "wake"]
    title: str | None
    href: str | None
    goal_html: str | None
    criteria: list[WakeCriterion]


class WakeContext(BaseModel):
    """What the wake page's header shows (request 90e78de0). ``source``
    says where it was read from: live (the instance's running wake),
    record (the wake's context.json) or none (an older finished wake:
    focus from the transcript, followups from its window, cost)."""
    wake: str
    track: str
    instance: int
    running: bool
    source: Literal["live", "record", "none"]
    focus: str | None
    summary: M.InstanceSummary | None
    goals: list[WakeGoal]
    started_by: list[WakeStarter]
    followups: list[WakeFiled]
    followups_open: int
    followups_blocked: int
    followups_href: str
    sent: list[WakeSent] | None
    cost_usd: float | None
    turns: int | None


def _sent_href(to: str, name: str) -> str:
    from agent.lib.message_links import message_path  # noqa: PLC0415

    return message_path(to, name)


#: Characters of a starting message shown before its row is opened.
STARTER_PREVIEW = 240


def _plain(body_html: str) -> str:
    """Rendered Markdown as one line of text: no tags, no Markdown marks."""
    spaced = re.sub(r"</(?:p|li|h\d|td|th|tr|pre|blockquote)>|<br\s*/?>", " ", body_html)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", spaced)).split())


def _starter(track: str, x: dict, render_md: Callable[[str], str]) -> WakeStarter:
    body = x.get("body") or ""
    # A first heading that repeats the subject would be read twice.
    head, _, rest = body.partition("\n")
    words = lambda s: re.sub(r"[^a-z0-9]+", "", s.lower())  # noqa: E731
    if head.startswith("#") and words(head) == words(x["title"]):
        body = rest.strip()
    full = render_md(body) if body else None
    text = _plain(full) if full else ""
    if len(text) > STARTER_PREVIEW:
        text = text[:STARTER_PREVIEW].rstrip() + "..."
    return WakeStarter(title=x["title"], href=f"/t/{track}/cm/{x['name']}" if x["name"] else None,
                       sender=x.get("sender"), kind=x.get("kind"), at=M._utc(x.get("at")), preview=text or None, body_html=full)


def wake_context_model(c: dict, render_md: Callable[[str], str]) -> WakeContext:
    t, s = c["track"], c["summary"]
    return WakeContext(
        wake=c["wake"], track=t, instance=c["instance"], running=c["running"], source=c["source"],
        focus=c["focus"],
        summary=M.InstanceSummary(label=s["label"], text=s["text"], at=M._utc(s["at"])) if s else None,
        goals=[WakeGoal(source=g["source"], title=g["title"], href=g["href"],
                        goal_html=render_md(g["goal"]) if g["goal"] else None,
                        criteria=[WakeCriterion(html=render_md(x["text"]), done=x["done"]) for x in g["criteria"]])
               for g in c["goals"]],
        started_by=[_starter(t, x, render_md) for x in c["started_by"]],
        followups=[WakeFiled(name=x["name"], title=x["title"], state=x["state"],
                             href=f"/f/{t}/{x['name']}", at=M._utc(x.get("at"))) for x in c["followups"]],
        followups_open=c["followups_open"], followups_blocked=c["followups_blocked"],
        followups_href=f"/t/{t}?tab=followups",
        sent=None if c["sent"] is None else [WakeSent(to=x["to"], name=x["name"], href=_sent_href(x["to"], x["name"]))
                                             for x in c["sent"]],
        cost_usd=c["cost_usd"], turns=c["turns"])


class WakeEvent(BaseModel):
    """One row of a wake log. ``kind`` says which fields are set."""
    kind: Literal["think", "say", "tool", "result", "prompt", "end", "post"]
    text_html: str | None = None      # think, say
    name: str | None = None           # tool
    preview: str | None = None        # tool
    body: str | None = None           # tool, result, prompt, post
    first: str | None = None          # result
    chars: int | None = None          # result
    error: bool | None = None         # result
    usd: float | None = None          # end
    turns: int | None = None          # end
    channel: str | None = None        # post
    sender: str | None = None         # post
    instance: int | None = None       # post
    at: str | None = None             # post
    tag: Literal["sent", "read", "unread"] | None = None  # post


class WakeEvents(BaseModel):
    items: list[WakeEvent]
    at: int
    more: bool
    running: bool
    report: bool
    cost: M.WakeCost | None
    posts_cursor: str | None = None


def _event(e: dict, render_md: Callable[[str], str]) -> WakeEvent:
    kind = e["kind"]
    if kind in ("think", "say"):
        return WakeEvent(kind=kind, text_html=render_md(e["text"]))
    if kind == "post":
        p = e["post"]
        track, inst = wake_log.sender_of(p)
        at = dt.datetime.fromtimestamp(p["_ts"], dt.timezone.utc)
        return WakeEvent(kind="post", channel=p["_channel_id"], sender=track or "?", instance=inst,
                         at=M.iso(at), tag=p["_tag"], body=str(p.get("body", "")))
    return WakeEvent(**e)


def _posts_cursor(raw: str, size: int, end: float) -> tuple[int, float] | None:
    """(total bytes, window end) the first read fixed; None for no posts."""
    if not raw:
        return None
    if raw == "1":
        return size, end
    try:
        total, stamp = raw.split(":", 1)
        return max(0, int(total)), float(stamp)
    except ValueError:
        raise ApiError(422, "invalid_request", "posts: not a cursor from this endpoint")


def list_inputs(model, picked: list[str]) -> list[str]:
    """What GET /wakes depends on, but for a search, a date range and the
    clock; with no track picked, the "wakes" change topic."""
    names = picked or sorted(model.dirs)
    watched = [*model.wake_roots, *(r.parent / "wakes.tsv" for r in model.wake_roots),
               *(r / n for r in model.wake_roots for n in names)]
    state = ([x for n in picked for x in core.fingerprint(model.root, n, dirs=model.dirs)]
             if picked else core.fingerprint(model.root, dirs=model.dirs))
    return [*state, file_fingerprint(watched)]


def build_router(require_user, render_md: Callable[[str], str]) -> APIRouter:
    router = APIRouter()

    @router.get("/wakes", response_model=WakesPage, operation_id="list_wakes", responses=_NM)
    def list_wakes(request: Request, track: str = "", cursor: str = "",
                   limit: int = Query(core_wakes.PAGE_SIZE, ge=1, le=100),
                   q: str = Query("", max_length=200),
                   status: str = Query("", max_length=200),
                   range_: str = Query("", alias="range"),
                   since: str = "", until: str = "",
                   facets: bool = False,
                   _email: str = Depends(require_user)):
        """Running wakes and one page of recorded wakes, newest first.
        Filters (combined with "and", applied to both): ``track``
        (comma-separated), ``status`` (comma-separated: running,
        finished, stopped, unrecorded), ``range`` (1h, 3h, 24h, 7d, 30d
        back from now) or ``since`` and ``until`` (ISO 8601, [since,
        until)) on the wake's start, and ``q``: words, each of which must
        start some word of the track name, the wake id, the instance
        label (n3), a running wake's focus, or the title or text of a
        wake report it wrote. ``facets`` adds the counts beside each
        track and status."""
        model = core.Tracks(PATHS.root)
        # One track, or several separated by commas; a name that is no track is ignored.
        picked = track_selection(track, model.dirs)
        t = ",".join(picked) or None
        before = cursor if cursor and _wid.is_wake_id(cursor) else None
        bounds = date_bounds_or_422(range_, since, until)
        statuses = frozenset(x for x in (y.strip() for y in status.split(",")) if x in ls.WAKE_STATUSES)
        size = ls.preview_size(request.cookies, "wakes")
        search = ls.Search(q)
        filtering = bool(search or statuses or range_ or since or until)

        def keeper(now: float):
            """keep(wake, track, by_status) for the filter, or None when none is on."""
            if not filtering and not facets:
                return None
            lo, hi = bounds()
            meta = core.wake_meta(model.wake_roots)
            live = {n: set(model.live_ids(d)) for n, d in model.dirs.items()}
            hits = ls.report_wakes(model.root, search, meta, live, now) if search else {}
            found.update(hits)
            focus: dict[tuple[str, str], str] = {}
            if search:
                for n, ws in live.items():
                    for w in ws:
                        focus[(w, n)] = core_wakes.live_focus(model, n, w).lower()

            def keep(w: str, n: str, by_status: bool = True) -> bool:
                if (lo is not None or hi is not None) and not ls.in_range(ls.wake_start(w), lo, hi):
                    return False
                if by_status and statuses and ls.wake_status(w in live.get(n, ()), meta.get((w, n))) not in statuses:
                    return False
                if search:
                    head = f"{n}\n{w}\n{ls.instance_label(w)}\n{focus.get((w, n), '')}".lower()
                    return search.matches(head, None) or (w, n) in hits
                return True
            return keep, meta, live

        # (wake, track) -> the wake report the search matched, filled by keeper().
        found: dict = {}

        def item(r: dict) -> M.WakeItem:
            it = M.wake_item(r)
            first = r["report_paths"][0] if r.get("report_paths") else None
            if search:
                head = f"{r['track']}\n{r['wake']}\n{ls.instance_label(r['wake'])}\n{r['focus'] or ''}".lower()
                hit = found.get((r["wake"], r["track"]), first)
                it.excerpt = ls.text_excerpt(hit, head, search.words) if hit is not None else None
            if first is not None and size != "off" and not it.excerpt:
                it.preview_html = ls.preview_of(ls.file_body(first), size, render_md)
            return it

        def read() -> WakesPage:
            k = keeper(time.time())
            keep = k[0] if k and filtering else None
            page = core_wakes.wakes_page(model, picked, before, limit, keep=keep)
            by_track: dict[str, int] | None = None
            by_status: dict[str, int] | None = None
            if facets and k:
                fn, meta, live = k
                by_track, by_status = {}, {s: 0 for s in ls.WAKE_STATUSES}
                for w, n, _d in core.wake_index(model.wake_roots, None):
                    if not fn(w, n, by_status=False):
                        continue
                    st = ls.wake_status(w in live.get(n, ()), meta.get((w, n)))
                    if not picked or n in picked:
                        by_status[st] += 1
                    if not statuses or st in statuses:
                        by_track[n] = by_track.get(n, 0) + 1
            return WakesPage(items=[item(r) for r in page["items"]],
                             live=[item(r) for r in page["live"]],
                             next_cursor=page["next_cursor"], tracks=sorted(model.dirs),
                             track=t, cursor=before, preview=size, filtered=filtering,
                             idle=core_wakes.idle_instances(model, picked[0])
                             if len(picked) == 1 and not filtering and not before else None,
                             facets=track_counts(by_track) if by_track is not None else None,
                             status_counts=by_status)
        inputs = list_inputs(model, picked)
        # A search also reads the reports; a relative range moves with the clock.
        extra = [*core_reports.fingerprint(model.root)] if search else []
        clock = str(int(time.time() // 60)) if range_ else ""
        parts = ["wakes", t or "", before or "", str(limit), size, " ".join(search.words),
                 ",".join(sorted(statuses)), range_, clock, since, until, str(facets), *inputs, *extra,
                 str(int(time.time() // 300))]
        return conditional_json(request, parts, read)

    @router.get("/wakes/timeline", response_model=WakeTimeline, operation_id="get_wake_timeline",
                responses=_NM)
    def get_wake_timeline(request: Request, track: str = "",
                          range: Literal["1h", "3h", "24h", "7d"] = core_timeline.DEFAULT_RANGE,  # noqa: A002
                          _email: str = Depends(require_user)):
        model = core.Tracks(PATHS.root)
        picked = track_selection(track, model.dirs)
        t = ",".join(picked) or None

        def read() -> WakeTimeline:
            # The window ends on the next whole minute, not at the time of
            # the read: an unchanged timeline then keeps its ETag.
            end = (int(time.time()) // 60 + 1) * 60
            return WakeTimeline(**core_timeline.timeline(model, picked, range, now=end), track=t)
        tsvs = [r.parent / "wakes.tsv" for r in model.wake_roots]
        state = [x for n in picked for x in core.fingerprint(model.root, n)] if picked else core.fingerprint(model.root)
        # The window ends now, so an answer is good for one minute at most.
        parts = ["wake-timeline", t or "", range, *state, file_fingerprint(tsvs), str(int(time.time() // 60))]
        return conditional_json(request, parts, read)

    def find(model: core.Tracks, track: str, wake: str) -> dict:
        # /w/<install-id>/<wake id> of another install: the page says so.
        if wake_ref.is_install_id(track) and not wake_ref.is_mine(wake_ref.WakeRef(track, wake), model.root):
            label = histref.label(histref.Ref("wake", f"{track}/{wake}"))
            raise ApiError(404, "other_install", f"history: {label}")
        w = core_wakes.wake_detail(model, track, wake)
        if w is None:
            raise ApiError(404, "not_found", "No such wake.")
        return w

    @router.get("/tracks/{track}/wakes/{wake}", response_model=WakeDetail, operation_id="get_wake",
                responses={**_NM, **_NF})
    def get_wake(request: Request, track: str, wake: str, _email: str = Depends(require_user)):
        model = core.Tracks(PATHS.root)
        w = find(model, track, wake)
        root = model.root.resolve()

        def read() -> WakeDetail:
            reports = []
            for r in w["reports"]:
                _hdr, body = core_reports.split_report(r.read_text(errors="replace"))
                reports.append(WakeReport(name=r.name, title=core_reports.report_title(r, track),
                                          path=str(r.resolve().relative_to(root)), body_html=render_md(body)))
            view = "report" if reports and not w["running"] else "log"
            return WakeDetail(wake=M.wake_item(w["row"]), default_view=view, reports=reports)
        tsvs = [r.parent / "wakes.tsv" for r in model.wake_roots]
        parts = ["wake", track, wake, *core.fingerprint(model.root, track),
                 file_fingerprint([w["path"], *w["reports"], *tsvs]), str(int(time.time() // 300))]
        return conditional_json(request, parts, read)

    @router.get("/tracks/{track}/wakes/{wake}/briefing", response_model=WakeBriefing,
                operation_id="get_wake_briefing", responses={**_NM, **_NF})
    def get_wake_briefing(request: Request, track: str, wake: str, _email: str = Depends(require_user)):
        model = core.Tracks(PATHS.root)
        w = core_wakes.wake_state(model, track, wake)
        if w is None:
            raise ApiError(404, "not_found", "No such wake.")
        root = model.root.resolve()
        latest, earlier = core_briefing.briefing_files(w["path"].parent)

        def rel(p) -> str:
            # As the report's path is shown: from the project root, when the wake root is under it.
            full = p.resolve()
            return str(full.relative_to(root)) if full.is_relative_to(root) else str(full)

        def html_of(p) -> str:
            return render_md(p.read_text(errors="replace"))

        def read() -> WakeBriefing:
            return WakeBriefing(
                kept=latest is not None,
                started_before=latest is None and core_briefing.started_before(wake),
                path=rel(latest) if latest else None,
                body_html=html_of(latest) if latest else None,
                earlier=[WakeBriefingSession(n=n, path=rel(p), body_html=html_of(p)) for n, p in earlier])
        files = [*([latest] if latest else []), *(p for _n, p in earlier)]
        parts = ["wake-briefing", track, wake, str(latest is not None), file_fingerprint(files),
                 str(int(time.time() // 300))]
        return conditional_json(request, parts, read)

    @router.get("/tracks/{track}/wakes/{wake}/context", response_model=WakeContext,
                operation_id="get_wake_context", responses=_NF)
    def get_wake_context(track: str, wake: str, _email: str = Depends(require_user)):
        c = core_context.wake_context(core.Tracks(PATHS.root), track, wake)
        if c is None:
            raise ApiError(404, "not_found", "No such wake.")
        # A running wake changes every few seconds; the page polls it.
        return JSONResponse(wake_context_model(c, render_md).model_dump(mode="json"), headers={"Cache-Control": "no-store"})

    @router.get("/tracks/{track}/wakes/{wake}/events", response_model=WakeEvents,
                operation_id="list_wake_events", responses=_NF)
    def list_wake_events(track: str, wake: str, at: int = Query(0, ge=0),
                         max_bytes: int = Query(wake_log.CHUNK_BYTES, ge=1024, le=4 * wake_log.CHUNK_BYTES),
                         posts: str = "", _email: str = Depends(require_user)):
        model = core.Tracks(PATHS.root)
        w = core_wakes.wake_state(model, track, wake)
        if w is None:
            raise ApiError(404, "not_found", "No such wake.")
        path = w["path"]
        start, end = core_wakes.window_of(wake, w["meta"], time.time())
        try:
            size = path.stat().st_size
        except OSError:
            size = 0
        fixed = _posts_cursor(posts, size, end)
        lines, new_at, more = wake_log.read_chunk(path, at, max_bytes)
        if fixed is None:
            events = [e for raw in lines for e in wake_log.parse_line(raw)]
        else:
            total, end = fixed
            found = wake_log.wake_channel_posts(PATHS.channels, track, _wid.instance_of(wake), start, end)
            events = wake_log.merge(lines, at, found, start, end, total, final=not more)
        running = w["running"]
        body = WakeEvents(
            items=[_event(e, render_md) for e in events], at=new_at, more=more, running=running,
            report=not running and bool(core_wakes.wake_reports(model.root, path)),
            cost=None if running or not w["meta"] else M.WakeCost(**core_wakes.cost_of(w["meta"])),
            posts_cursor=f"{fixed[0]}:{fixed[1]!r}" if fixed is not None and more else None)
        # A tail: every cursor is a new URL, so an ETag would only fill the client's cache.
        return JSONResponse(body.model_dump(mode="json"), headers={"Cache-Control": "no-store"})

    return router
