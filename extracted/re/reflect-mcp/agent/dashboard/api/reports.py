# @scry.entry
# id: code.dashboard-api-reports~498c6fa5
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:reports", "reports", "topic:react-migration",
#        "react-migration", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET /api/v1/reports and GET /api/v1/reports/{name} (React migration
#   unit P1, design 5.6 rows 21 and 22; spec.reflect-dashboard-reports
#   FR1, FR2). The list takes tab (wake|other, anything else is wake),
#   track (ignored unless it names a track), cursor (an offset) and limit,
#   and returns {items, next_cursor, total, counts {wake, other}, tracks}.
#   Each item has the file name, the title made from it, the track, the
#   UTC time from the name and the wake link when a wake folder matches.
#   The reader returns the header card fields from the frontmatter (title,
#   sender, recipient, at, kind, details) or null, the time from the file
#   name, and body_html rendered by the server's enriched Markdown
#   renderer (the *_html exception of design 5.1). Both are conditional
#   GETs (ETag from the reports folders' mtimes, or the file's). Also:
#   reports api, report reader api, list reports json, report body_html,
#   reports pagination cursor, reports track filter api.
# rationale: >
#   The React Reports page and report reader read only through these two
#   endpoints; the read model is core/reports.py, shared with the legacy page.
# applies: >
#   adding a field to the reports list, changing report paging, debugging a
#   404 from /api/v1/reports/{name}, reusing the reader endpoint shape for
#   another reader page
# seeded_questions:
#   - "What does GET /api/v1/reports return?"
#   - "How does the React report reader get its Markdown?"
#   - "reports api cursor limit tab track"
# @scry.entry.end
# @scry.bind p1 design.reflect-dashboard-react-migration~5ce94ef1 section 5.6, rows 21 and 22
"""/api/v1/reports: the reports list and one report."""
from __future__ import annotations

import json
from typing import Callable

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel

from agent.dashboard.api.http import ApiError, conditional_json, file_fingerprint, track_selection
from agent.dashboard.api.lists import PreviewSize, TrackCount, date_bounds_or_422, track_counts
from agent.dashboard.core import list_search as ls
from agent.dashboard.core import reports as core
from agent.dashboard.core.paths import PATHS
from agent.lib.inbox_protocol import read_kind


class ReportItem(BaseModel):
    name: str
    title: str
    track: str | None
    at: str | None
    is_wake: bool
    wake_href: str | None
    #: The id of the report's @scry.entry marker (``report.x~2a752fd9``);
    #: None when the file has no marker.
    scry_id: str | None = None
    #: The start of the report's text at the list's preview size; None when off.
    preview_html: str | None = None
    #: [before, hit, after] around a search word found only in the text.
    excerpt: list[str] | None = None


class ReportCounts(BaseModel):
    wake: int
    other: int


class ReportList(BaseModel):
    items: list[ReportItem]
    next_cursor: str | None = None
    total: int
    counts: ReportCounts
    tracks: list[str]
    #: The list's preview size (the reports_preview cookie).
    preview: PreviewSize = "off"
    #: Reports in the tab, whatever the search, date and track filter.
    tab_total: int = 0
    #: With facets=1: per track, the reports that would show with it picked.
    facets: list[TrackCount] | None = None


class HeaderDetail(BaseModel):
    key: str
    value: str


class ReportHeader(BaseModel):
    title: str
    sender: str | None
    recipient: str | None
    at: str | None
    kind: str | None
    details: list[HeaderDetail]


class Report(BaseModel):
    name: str
    title: str
    track: str | None
    at: str | None
    header: ReportHeader | None
    body_html: str
    #: The id of the report's @scry.entry marker; None without one.
    scry_id: str | None = None


def _ts(name: str) -> float | None:
    when = core.report_time(name)
    return when.timestamp() if when else None


def _iso(d) -> str | None:
    return d.strftime("%Y-%m-%dT%H:%M:%SZ") if d else None


def _header(hdr: dict, fallback: str) -> ReportHeader | None:
    if not hdr:
        return None

    def s(v) -> str | None:
        return None if v in (None, "") else str(v)

    when = core.parse_when(hdr.get("at") or hdr.get("date"))
    details = [HeaderDetail(key=str(k), value=v if isinstance(v, str) else json.dumps(v, default=str))
               for k, v in hdr.items() if k not in core.HEADER_SKIP]
    return ReportHeader(title=str(hdr.get("subject") or hdr.get("title") or fallback),
                        sender=s(hdr.get("from")), recipient=s(hdr.get("to")),
                        at=_iso(when.astimezone(core.dt.timezone.utc)) if when else None,
                        kind=s(read_kind(hdr.get("kind"))), details=details)


def build_router(require_user, render_md: Callable[[str], str]) -> APIRouter:
    router = APIRouter()

    @router.get("/reports", response_model=ReportList, operation_id="list_reports",
                responses={304: {"description": "Not modified"}})
    def list_reports(request: Request,
                     tab: str = "wake", track: str = "",
                     cursor: str = "", limit: int = Query(30, ge=1, le=200),
                     q: str = Query("", max_length=200),
                     range_: str = Query("", alias="range"),
                     since: str = "", until: str = "",
                     facets: bool = False,
                     _email: str = Depends(require_user)):
        """Reports of one tab, newest first. Filters (combined with "and"):
        ``track`` (comma-separated), ``range`` (1h, 3h, 24h, 7d, 30d back
        from now) or ``since`` and ``until`` (ISO 8601, [since, until)) on
        the time in the file name, and ``q``: words, each of which must
        start some word of the title, the track or the report's text.
        ``facets`` adds the count beside each track."""
        root = PATHS.root
        tab_ = tab if tab in ("wake", "other") else "wake"
        try:
            offset = max(0, int(cursor)) if cursor else 0
        except ValueError:
            raise ApiError(422, "invalid_request", "cursor: not a cursor from this endpoint")
        bounds = date_bounds_or_422(range_, since, until)
        size = ls.preview_size(request.cookies, "reports")
        search = ls.Search(q)

        def read() -> ReportList:
            names = core.track_names(root)
            # One track, or several separated by commas; a name that is no track is ignored.
            picked = track_selection(track, names)
            lo, hi = bounds()
            entries = core.all_reports(root)
            tab_total = sum(1 for e in entries if e["is_wake"] == (tab_ == "wake"))
            counts = {"wake": 0, "other": 0}
            by_track: dict[str, int] = {}
            shown = []
            heads: dict[str, str] = {}
            for e in entries:
                if (lo is not None or hi is not None) and not ls.in_range(_ts(e["name"]), lo, hi):
                    continue
                t = e.get("track") or ""
                if search:
                    head = f"{core.display_title(e['path'], t)}\n{t}".lower()
                    if not search.matches(head, e["path"]):
                        continue
                    heads[e["name"]] = head
                ok_track = not picked or t in picked
                is_tab = e["is_wake"] == (tab_ == "wake")
                if ok_track:
                    counts["wake" if e["is_wake"] else "other"] += 1
                if is_tab and t:
                    by_track[t] = by_track.get(t, 0) + 1
                if ok_track and is_tab:
                    shown.append(e)
            items = []
            for e in shown[offset:offset + limit]:
                t = e.get("track") or ""
                hit = ls.text_excerpt(e["path"], heads[e["name"]], search.words) if search else None
                preview = None
                if size != "off" and not hit:
                    preview = ls.preview_of(ls.file_body(e["path"]), size, render_md)
                items.append(ReportItem(name=e["name"],
                                        title=core.display_title(e["path"], t) or e["name"],
                                        track=t or None,
                                        at=_iso(core.report_time(e["name"])),
                                        is_wake=e["is_wake"],
                                        wake_href=core.wake_href(root, e),
                                        scry_id=core.scry_id(e["path"]),
                                        preview_html=preview, excerpt=hit))
            nxt = str(offset + limit) if offset + limit < len(shown) else None
            return ReportList(items=items, next_cursor=nxt, total=len(shown),
                              counts=ReportCounts(**counts), tracks=names, preview=size,
                              tab_total=tab_total, facets=track_counts(by_track) if facets else None)

        # A relative range moves with the clock: one answer a minute.
        clock = str(int(core.dt.datetime.now().timestamp() // 60)) if range_ else ""
        parts = ["reports", tab_, track, str(offset), str(limit), size, " ".join(search.words),
                 range_, clock, since, until, str(facets), *core.fingerprint(root)]
        return conditional_json(request, parts, read)

    @router.get("/reports/{name}", response_model=Report, operation_id="get_report",
                responses={304: {"description": "Not modified"},
                           404: {"description": "No such report"}})
    def get_report(request: Request, name: str, _email: str = Depends(require_user)):
        root = PATHS.root
        entries = core.all_reports(root)
        p = core.find_report(root, name, entries)
        if p is None:
            raise ApiError(404, "not_found", "No such report.")
        track = next((e.get("track") or None for e in entries if e["name"] == name), None)

        def read() -> Report:
            hdr, body = core.split_report(p.read_text(errors="replace"))
            when = core.report_time(name)
            return Report(name=name, title=core.display_title(p, track or "") or name,
                          track=track, at=_iso(when), header=_header(hdr, p.stem),
                          body_html=render_md(body), scry_id=core.scry_id(p))

        return conditional_json(request, ["report", name, str(p), file_fingerprint([p])], read)

    return router
