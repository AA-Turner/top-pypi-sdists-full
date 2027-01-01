# @scry.entry
# id: code.dashboard-api-analytics~03ed1031
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:analytics", "analytics", "topic:react-migration",
#        "react-migration", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET /api/v1/analytics (React migration unit P10, design 5.6 row 28;
#   spec.reflect-dashboard-analytics FR1, FR3 to FR6). Takes range (1h,
#   3h, 24h, 7d, 30d, this-month, last-month, all-time, custom; anything
#   else is 30d) and from, to (dates, used only with custom; custom
#   without both loads 30 days and keeps range "custom"). Returns one
#   object with three read models from agent/dashboard/analytics.py:
#   overview (totals, live additions, per-track cost, wakes, turns,
#   share and cost per bucket), series (top 8 tracks plus Other with a
#   cost per bucket and a color_idx: 1 to 8, 0 for Other) and cumulative
#   (month points, total, measured subscription capacity, pending limit
#   hits). Buckets carry their label and an ISO UTC start time. A read
#   failure is `error` on the object, not an HTTP error, so the page can
#   show "Analytics unavailable" with the reason. Conditional GET: the
#   ETag is built from the parameters, state.db and the capacity files'
#   mtimes and a clock step (10 s for short ranges, 120 s otherwise, the
#   data module's own cache times). Also: analytics api, analytics json,
#   wake_cost api, cumulative spend api, series color_idx, bucket_costs,
#   analytics endpoint.
# rationale: >
#   The React Analytics page reads only through this endpoint; charts get
#   data and are drawn in the client (design 5.1, 7.5).
# applies: >
#   adding a field to the analytics data, changing analytics ranges,
#   debugging the React Analytics page's data, adding a chart to Analytics
# seeded_questions:
#   - "What does GET /api/v1/analytics return?"
#   - "How does the React Analytics page get its data?"
#   - "analytics api range from to bucket_costs color_idx"
# @scry.entry.end
# @scry.bind p10 design.reflect-dashboard-react-migration~5ce94ef1 section 5.6, row 28
"""/api/v1/analytics: cost and efficiency data for the Analytics page."""
from __future__ import annotations

import datetime as dt
import time
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel

from agent.dashboard import analytics as data
from agent.dashboard.api.http import conditional_json, file_fingerprint

UTC = dt.timezone.utc
_now = time.time  # a seam for the conditional-GET test


class Bucket(BaseModel):
    key: str
    at: str | None


class OverviewTrack(BaseModel):
    name: str
    total_cost: float
    wakes: int
    turns: int
    null_pct: float
    partial: bool
    share_pct: float
    bucket_costs: list[float]


class Overview(BaseModel):
    buckets: list[Bucket]
    total_spend: float
    total_wakes: int
    live_cost_usd: float
    live_wake_count: int
    tracks: list[OverviewTrack]


class SeriesTrack(BaseModel):
    name: str
    total: float
    color_idx: int
    costs: list[float]


class RankedTrack(BaseModel):
    name: str
    total: float
    # 0 is the track with the highest total in the range. The By track
    # chart colours a track from its rank (rankStyle in
    # dashboard-ui/src/charts/track.ts), so the colour does not depend
    # on which tracks are picked.
    rank: int
    costs: list[float]


class Series(BaseModel):
    buckets: list[Bucket]
    # The top 8 tracks plus Other (Pie, and the By track default).
    tracks: list[SeriesTrack]
    # Every track with spend in the range, for the By track picker.
    all: list[RankedTrack]
    error: str | None


class CumulativePoint(BaseModel):
    at: str
    total: float


class Capacity(BaseModel):
    week_start: str
    hit_at: str
    capacity_usd: float
    monthly_usd: float
    source: str


class PendingHit(BaseModel):
    hit_at: str


class Cumulative(BaseModel):
    month_label: str
    month_start: str
    month_end: str
    now: str
    points: list[CumulativePoint]
    total: float
    capacity: Capacity | None
    pending: list[PendingHit]
    error: str | None
    capacity_error: str | None


class Analytics(BaseModel):
    range: str
    range_from: str | None
    range_to: str | None
    bucket_type: str
    generated_at: str
    error: str | None
    overview: Overview
    series: Series
    cumulative: Cumulative


def _iso(d: dt.datetime) -> str:
    return d.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ms_iso(ms: float) -> str:
    return _iso(dt.datetime.fromtimestamp(ms / 1000, tz=UTC))


def bucket_start(key: str, btype: str) -> str | None:
    """The UTC start of a bucket label made by analytics._bucket_sql_expr.
    Labels are times in the reader's zone."""
    fmt = {"minute5": "%Y-%m-%d %H:%M", "minute15": "%Y-%m-%d %H:%M",
           "hour": "%Y-%m-%dT%H", "week": "%Y-W%W-%w"}.get(btype, "%Y-%m-%d")
    try:
        if btype == "week":                  # "2026-W50", weeks start on Monday
            key += "-1"
        local = dt.datetime.strptime(key, fmt)
    except ValueError:
        return None
    return _iso(local.replace(tzinfo=ZoneInfo(data._zone())))


def _buckets(keys: list[str], btype: str) -> list[Bucket]:
    return [Bucket(key=k, at=bucket_start(k, btype)) for k in keys]


def _overview(d: dict) -> Overview:
    keys = list(d.get("weeks") or [])
    tracks = [OverviewTrack(
        name=t["name"], total_cost=t["total_cost"], wakes=t["wakes"], turns=t["turns"],
        null_pct=t.get("null_pct") or 0.0, partial=bool(t.get("partial")),
        share_pct=t.get("share_pct") or 0.0,
        bucket_costs=[float((t.get("weekly_cost") or {}).get(k) or 0.0) for k in keys],
    ) for t in d.get("tracks") or []]
    return Overview(buckets=_buckets(keys, d.get("bucket_type") or "day"),
                    total_spend=d.get("total_spend") or 0.0, total_wakes=d.get("total_wakes") or 0,
                    live_cost_usd=d.get("live_cost_usd") or 0.0,
                    live_wake_count=d.get("live_wake_count") or 0, tracks=tracks)


def _window_now_ms(d: dict) -> float:
    """The cumulative chart's "now": rounded up to the hour, so the body
    does not change on every rebuild (the ETag is a hash of the body)."""
    hour = 3_600_000
    return min(-(-d["now_ms"] // hour) * hour, max(d["month_end_ms"], d["now_ms"]))


def _series(d: dict) -> Series:
    keys = list(d.get("buckets") or [])
    tracks = [SeriesTrack(
        name=t["name"], total=t["total"],
        # The data module numbers named tracks 0 to 7 and Other 8; the
        # series tokens are 1 to 8, and anything else draws as "other".
        color_idx=0 if t["color_idx"] >= data._TOP_N_TRACKS else t["color_idx"] + 1,
        costs=[float((t.get("bucket_cost") or {}).get(k) or 0.0) for k in keys],
    ) for t in d.get("tracks") or []]
    every = [RankedTrack(
        name=t["name"], total=t["total"], rank=t["rank"],
        costs=[round(float((t.get("bucket_cost") or {}).get(k) or 0.0), 4) for k in keys],
    ) for t in d.get("all_tracks") or []]
    return Series(buckets=_buckets(keys, d.get("bucket_type") or "day"), tracks=tracks,
                  all=every, error=d.get("error"))


def _cumulative(d: dict) -> Cumulative:
    cap = d.get("capacity")
    capacity = None
    if cap:
        capacity = Capacity(week_start=str(cap.get("week_start") or ""), hit_at=str(cap.get("hit_at") or ""),
                            capacity_usd=float(cap.get("capacity_usd") or 0.0),
                            monthly_usd=float(cap.get("monthly_usd") or 0.0),
                            source=str(cap.get("source") or ""))
    return Cumulative(
        month_label=d["month_label"], month_start=_ms_iso(d["month_start_ms"]),
        month_end=_ms_iso(d["month_end_ms"]), now=_ms_iso(_window_now_ms(d)),
        points=[CumulativePoint(at=_ms_iso(p[0]), total=p[1]) for p in d.get("points") or []],
        total=d.get("total") or 0.0, capacity=capacity,
        pending=[PendingHit(hit_at=str(p.get("hit_at") or "")) for p in d.get("pending") or []],
        error=d.get("error"), capacity_error=d.get("capacity_error"))


def _capacity_files() -> list:
    from agent.lib import subscription_capacity as sc
    return [sc.ratelimit_log_path(data._ROOT), sc.measurements_path(data._ROOT)]


def build_router(require_user) -> APIRouter:
    router = APIRouter()

    @router.get("/analytics", response_model=Analytics, operation_id="get_analytics",
                responses={304: {"description": "Not modified"}})
    def get_analytics(request: Request,
                      range_: str = Query(data.DEFAULT_RANGE, alias="range"),
                      from_: str = Query("", alias="from"),
                      to: str = "",
                      _email: str = Depends(require_user)):
        shown = range_ if range_ in data.VALID_RANGES else data.DEFAULT_RANGE
        r_from = from_ if shown == "custom" and from_ else None
        r_to = to if shown == "custom" and to else None
        # Custom without both dates loads 30 days; the page still shows Custom.
        key = shown
        if shown == "custom" and not (r_from and r_to):
            key, r_from, r_to = data.DEFAULT_RANGE, None, None
        btype = data._get_bucket_type(key, r_from, r_to)
        step = 10 if btype in data._SHORT_RANGE_BTYPES else data._CACHE_TTL

        def read() -> Analytics:
            ov = data.analytics_data(key, r_from, r_to)
            cumulative = _cumulative(data.analytics_cumulative_data(key))
            return Analytics(
                range=shown, range_from=r_from, range_to=r_to,
                bucket_type=ov.get("bucket_type") or btype,
                # Not the time of the read: the hour the figures run to.
                generated_at=cumulative.now, error=ov.get("error"),
                overview=_overview(ov),
                series=_series(data.analytics_track_series_data(key, r_from, r_to)),
                cumulative=cumulative)

        db = data._state_db_path()
        parts = ["analytics", shown, r_from or "", r_to or "",
                 file_fingerprint([db, db.with_name(db.name + "-wal"), *_capacity_files()]),
                 str(int(_now() // step))]
        return conditional_json(request, parts, read)

    return router
