# @scry.entry
# id: code.dashboard-api-insights~a8139f87
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:insights", "insights", "topic:react-migration",
#        "react-migration", "scope:reflect-mcp", "reflect-mcp",
#        "swimlane", "health-score", "host-metrics"]
# summary: >
#   GET /api/v1/insights (React migration unit P11, design 5.6 row 35;
#   spec.reflect-dashboard-insights FR1, FR3 to FR8, FR10). One read
#   model for both views of the Insights page: the host samples of the
#   range as columns (at as ISO 8601 UTC, then cpu, load, memory, disk
#   and network series, rounded to two decimals), the wake starts in the
#   range, and the health figures (score, status, formula, one score per
#   sample, up to three CPU spike incidents), and disk space per
#   filesystem (disk: thresholds, and for each filesystem its newest
#   figures, fill rate, days until full and percent used at each sample
#   time; agent/dashboard/insights_disk.py). Takes range, from and to
#   with the legacy page's rules: an unknown range is 24h, and custom
#   without both dates reads 24h. machine is the box's specs
#   (agent/dashboard/insights_machine.py). state is ok, empty (no rows) or warming
#   (state.db missing or the read failed). resolution_seconds says which
#   table was read (10, 60, 3600). Conditional GET on the content (first
#   and last sample, counts). Also: insights api, swimlane data json,
#   health score api, proc samples api, host metrics endpoint.
# rationale: >
#   The React Insights page reads only through this endpoint; the read
#   model is agent/dashboard/insights.py (page_data), shared with the
#   legacy page's swimlane_data and health_data.
# applies: >
#   adding a metric to the Insights page, changing the insights range
#   rules, debugging an empty Insights page, reading host samples as JSON
# seeded_questions:
#   - "What does GET /api/v1/insights return?"
#   - "Where does the React Insights page get its samples?"
#   - "insights api range from to resolution_seconds"
# @scry.entry.end
# @scry.bind p11 design.reflect-dashboard-react-migration~5ce94ef1 section 5.6, row 35
"""/api/v1/insights: host samples, wake starts and the health score."""
from __future__ import annotations

import datetime as dt
import os
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel

from agent.dashboard import insights as core
from agent.dashboard import insights_disk, insights_machine
from agent.dashboard.api.http import conditional_json
from agent.dashboard.core.paths import PATHS

Series = list[float | None]


class InsightsSamples(BaseModel):
    """Columns: element i of every list is one sample."""
    at: list[str]
    cpu_pct: Series
    load1: Series
    load5: Series
    load15: Series
    mem_used_pct: Series
    mem_cache_pct: Series
    swap_used_pct: Series
    disk_root_pct: Series
    disk_mnt_pct: Series
    disk_reads_kb: Series
    disk_writes_kb: Series
    net_rx_kb: Series
    net_tx_kb: Series


class InsightsWake(BaseModel):
    at: str
    track: str


class InsightsIncident(BaseModel):
    at: str
    kind: Literal["cpu_spike"]
    peak_pct: float
    duration_seconds: int
    ongoing: bool


class InsightsHealth(BaseModel):
    score: int
    status: Literal["good", "fair", "poor", "critical"]
    formula: str
    score_history: list[int]
    incidents: list[InsightsIncident]


class InsightsFilesystem(BaseModel):
    """One mounted filesystem: its newest sample in the range, and the range."""
    mount: str
    size_bytes: int
    used_bytes: int
    avail_bytes: int
    # used / (used + available), as df prints it.
    used_pct: float
    level: Literal["ok", "warn", "bad"]
    sampled_at: str
    sample_count: int
    # From the first to the last sample of the range; null when they span
    # less than 10 minutes.
    fill_bytes_per_day: float | None
    # At that rate; null when the filesystem is not filling.
    days_until_full: float | None
    # Percent used at each element of samples.at; null where no sample
    # of the filesystem is near that time.
    used_pct_series: Series


class InsightsDisk(BaseModel):
    warn_pct: float
    bad_pct: float
    sample_interval_seconds: int
    filesystems: list[InsightsFilesystem]


class InsightsMount(BaseModel):
    mount: str
    size_bytes: int


class InsightsMachine(BaseModel):
    """The box itself; a field that could not be read is null."""
    cpu_count: int | None
    model_name: str | None
    memory_total_bytes: int | None
    swap_total_bytes: int | None
    filesystems: list[InsightsMount]
    hostname: str | None
    kernel_version: str | None
    uptime_seconds: int | None


class Insights(BaseModel):
    range: str
    resolution_seconds: int
    cpu_count: int
    machine: InsightsMachine
    state: Literal["ok", "empty", "warming"]
    samples: InsightsSamples
    wakes: list[InsightsWake]
    health: InsightsHealth
    disk: InsightsDisk


def _iso(ts: int) -> str:
    return dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _round(values: list) -> Series:
    return [None if v is None else round(v, 2) for v in values]


def read_insights(range_: str, from_: str, to: str) -> Insights:
    """The legacy page's parameter rules (spec FR1), then one read."""
    key = range_ if range_ in core.VALID_RANGES else core.DEFAULT_RANGE
    rf = from_ or None if key == "custom" else None
    rt = to or None if key == "custom" else None
    if key == "custom" and not (rf and rt):
        key, rf, rt = core.DEFAULT_RANGE, None, None
    d = core.page_data(PATHS.runtime / "state.db", key, rf, rt)
    state = "ok" if d["ts"] else ("warming" if d["error"] else "empty")
    cols = {c: _round(d[c]) for c in core._COLS}
    return Insights(
        range=key,
        resolution_seconds=d["resolution_s"],
        cpu_count=os.cpu_count() or 1,
        machine=InsightsMachine(**insights_machine.read_machine()),
        state=state,
        samples=InsightsSamples(at=[_iso(t) for t in d["ts"]], **cols),
        wakes=[InsightsWake(at=_iso(w["ts"]), track=w["track"]) for w in d["wakes"]],
        health=InsightsHealth(
            score=d["score"], status=d["status_label"].lower(), formula=d["formula"],
            score_history=d["score_history"],
            incidents=[InsightsIncident(at=_iso(i["ts"]), kind="cpu_spike",
                                        peak_pct=round(i["peak_pct"], 1),
                                        duration_seconds=int(i["duration_s"]),
                                        ongoing=i["ongoing"]) for i in d["incidents"]]),
        disk=InsightsDisk(
            warn_pct=insights_disk.WARN_PCT, bad_pct=insights_disk.BAD_PCT,
            sample_interval_seconds=insights_disk.SAMPLE_INTERVAL_S,
            filesystems=[InsightsFilesystem(
                mount=f["mount"], size_bytes=f["size_bytes"], used_bytes=f["used_bytes"],
                avail_bytes=f["avail_bytes"], used_pct=f["used_pct"], level=f["level"],
                sampled_at=_iso(f["sampled_ts"]), sample_count=f["sample_count"],
                fill_bytes_per_day=None if f["fill_bytes_per_day"] is None else round(f["fill_bytes_per_day"]),
                days_until_full=None if f["days_until_full"] is None else round(f["days_until_full"], 2),
                used_pct_series=_round(f["used_pct_series"])) for f in d["disk"]]),
    )


def build_router(require_user) -> APIRouter:
    router = APIRouter()

    @router.get("/insights", response_model=Insights, operation_id="get_insights",
                responses={304: {"description": "Not modified"}})
    def get_insights(request: Request,
                     range_: str = Query(core.DEFAULT_RANGE, alias="range"),
                     from_: str = Query("", alias="from"),
                     to: str = "",
                     _email: str = Depends(require_user)):
        # The window moves with the clock, so the ETag is made from what
        # was read, not from a file's mtime: a 304 saves the transfer.
        data = read_insights(range_, from_, to)
        at, wakes = data.samples.at, data.wakes
        # Uptime counts by the hour, so an unchanged page can still be a 304.
        machine = data.machine.model_copy(update={"uptime_seconds": (data.machine.uptime_seconds or 0) // 3600})
        parts = ["insights", data.range, from_, to, data.state, str(len(at)),
                 at[0] if at else "", at[-1] if at else "",
                 str(len(wakes)), wakes[-1].at if wakes else "", str(data.health.score),
                 machine.model_dump_json(),
                 *(f"{f.mount}:{f.sampled_at}:{f.used_bytes}:{f.sample_count}" for f in data.disk.filesystems)]
        return conditional_json(request, parts, lambda: data)

    return router
