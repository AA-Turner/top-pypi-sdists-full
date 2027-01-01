# @scry.entry
# id: code.dashboard-api-benchmarks~98bb148a
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:benchmarks", "benchmarks", "topic:react-migration",
#        "react-migration", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET /api/v1/benchmarks (React migration unit P12, design 5.6 row 30;
#   spec.reflect-dashboard-benchmarks~91227988 FR1 to FR5). One read for
#   the four views of the Benchmarks page: active (deliverables with
#   status active, each with its tasks), history (closed deliverables with
#   their tasks and each task's wakes), calibration (estimate and actual
#   cost points at deliverable and task level) and matrix (benchmark rows
#   against version and model columns, cells in column order). The read
#   model is agent/dashboard/benchmarks.py, shared with the legacy page.
#   Numbers are coerced and times are normalised to ISO 8601 UTC, so a
#   record with an odd field does not fail the whole answer. A missing or
#   unreadable scry database answers 503 with code "unavailable". It is a
#   conditional GET; the ETag is the database's path, mtime and size.
#   Also: benchmarks api, benchmarks json, deliverables api, calibration
#   points api, benchmarks matrix api, wake href, Benchmarks unavailable.
# rationale: >
#   The React Benchmarks page reads only through this endpoint; typed
#   models put the record fields in the OpenAPI schema the UI build checks.
# applies: >
#   adding a field to the benchmarks page, debugging a 503 from
#   /api/v1/benchmarks, changing what a deliverable or task row carries,
#   finding why a wake link is missing in the task drill-in
# seeded_questions:
#   - "What does GET /api/v1/benchmarks return?"
#   - "Why does /api/v1/benchmarks answer 503?"
#   - "benchmarks api active history calibration matrix"
# implements: ["design.reflect-dashboard-react-migration~5ce94ef1"]
# @scry.entry.end
"""/api/v1/benchmarks: everything the Benchmarks page shows, in one read."""
from __future__ import annotations

import datetime as dt
import re

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from agent.dashboard import benchmarks as model
from agent.dashboard.api.http import ApiError, ErrorResponse, conditional_json

_SAFE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class WakeRef(BaseModel):
    wake_id: str
    transcript_available: bool
    href: str | None


class Task(BaseModel):
    id: str
    summary: str
    category: str
    track: str
    estimate_cost_usd: float | None
    estimate_turns: float | None
    actual_cost_usd: float | None
    actual_turns: float | None
    verified_done: bool
    wakes: list[WakeRef]


class Deliverable(BaseModel):
    id: str
    summary: str
    category: str
    owning_track: str
    model: str
    reflect_version: str
    mixed_versions: bool
    estimate_cost_usd: float | None
    estimate_turns: float | None
    estimate_declared_at: str | None
    estimate_expected_start: str | None
    estimate_eta: str | None
    estimate_wall_clock_min: float | None
    received_at: str | None
    started_at: str | None
    actual_cost_usd: float | None
    actual_turns: float | None
    actual_wall_clock_min: float | None
    actual_wakes: int
    land_queue_s: float | None
    land_queue_lands: int
    land_queue_open_since: str | None
    # Running wakes' turns and cost so far, read from their transcripts
    # and times this deliverable's share of each wake. Not in actual_*
    # until the wake ends. live_cost_usd is None when no running wake
    # holds it or a model's price is not known.
    live_turns: float | None = None
    live_cost_usd: float | None = None
    live_wakes: int = 0
    verified_done: bool
    reopen_count: int
    rework_count: int
    closed_at: str | None
    tasks: list[Task]


class CalibrationPoint(BaseModel):
    id: str
    summary: str
    category: str
    estimate: float
    actual: float
    closed_at: str | None


class Calibration(BaseModel):
    deliverable: list[CalibrationPoint]
    task: list[CalibrationPoint]


class MatrixColumn(BaseModel):
    label: str
    reflect_version: str
    model: str


class MatrixCell(BaseModel):
    n: int
    median_cost: float | None
    median_turns: float | None
    success_rate: float | None
    # Advanced rows only (design.advanced-benchmark-suite~c41949b3, 6.3).
    median_score: float | None = None
    older_spec: bool = False
    spec_hash: str | None = None
    grader_version: str | None = None
    web_policy: str | None = None
    excluded: int = 0


class MatrixRow(BaseModel):
    benchmark_id: str
    summary: str
    group: str = "standard"           # "standard" or "advanced"
    cells: list[MatrixCell]


class Matrix(BaseModel):
    columns: list[MatrixColumn]
    rows: list[MatrixRow]


class BenchmarkRun(BaseModel):
    """One benchmark item in one run (agent/runtime/benchmark-runs/run-records.jsonl)."""
    run_id: str
    item: str
    item_spec_id: str | None
    model: str
    reflect_version: str
    passed: bool
    cost_usd: float | None
    turns: int
    minutes: float | None
    date: str
    source: str
    notes: str | None


class Benchmarks(BaseModel):
    active: list[Deliverable]
    history: list[Deliverable]
    calibration: Calibration
    matrix: Matrix
    runs: list[BenchmarkRun]
    generated_at: str


def _num(v) -> float | None:
    if isinstance(v, bool) or v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f == f and abs(f) != float("inf") else None


def _int(v) -> int:
    n = _num(v)
    return int(n) if n is not None else 0


def _iso(v) -> str | None:
    """A record's time as ISO 8601 UTC, or None when it is not a time."""
    if not isinstance(v, str) or not v.strip():
        return None
    try:
        d = dt.datetime.fromisoformat(v.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _wakes(t: dict) -> list[WakeRef]:
    track = str(t.get("track") or "")
    out = []
    for w in t.get("wake_ids") or []:
        wid = str((w.get("wake_id") if isinstance(w, dict) else w) or "")
        if not wid:
            continue
        ok = bool(_SAFE.match(track) and _SAFE.match(wid))
        avail = bool(w.get("transcript_available")) if isinstance(w, dict) else False
        out.append(WakeRef(wake_id=wid, transcript_available=avail,
                           href=f"/w/{track}/{wid}" if ok else None))
    return out


def _task(t: dict) -> Task:
    return Task(id=str(t.get("id") or ""), summary=str(t.get("summary") or ""),
                category=str(t.get("category") or ""), track=str(t.get("track") or ""),
                estimate_cost_usd=_num(t.get("estimate_cost_usd")),
                estimate_turns=_num(t.get("estimate_turns")),
                actual_cost_usd=_num(t.get("actual_cost_usd")),
                actual_turns=_num(t.get("actual_turns")),
                verified_done=bool(t.get("verified_done")), wakes=_wakes(t))


def _deliverable(d: dict) -> Deliverable:
    return Deliverable(
        id=str(d.get("id") or ""), summary=str(d.get("summary") or ""),
        category=str(d.get("category") or ""), owning_track=str(d.get("owning_track") or ""),
        model=str(d.get("model") or ""), reflect_version=str(d.get("reflect_version") or ""),
        mixed_versions=bool(d.get("mixed_versions")),
        estimate_cost_usd=_num(d.get("estimate_cost_usd")),
        estimate_turns=_num(d.get("estimate_turns")),
        estimate_declared_at=_iso(d.get("estimate_declared_at")),
        estimate_expected_start=_iso(d.get("estimate_expected_start")),
        estimate_eta=_iso(d.get("estimate_eta")),
        estimate_wall_clock_min=_num(d.get("estimate_wall_clock_min")),
        received_at=_iso(d.get("received_at")), started_at=_iso(d.get("started_at")),
        actual_cost_usd=_num(d.get("actual_cost_usd")), actual_turns=_num(d.get("actual_turns")),
        actual_wall_clock_min=_num(d.get("actual_wall_clock_min")),
        actual_wakes=_int(d.get("actual_wakes")),
        land_queue_s=_num(d.get("land_queue_s")),
        land_queue_lands=_int(d.get("land_queue_lands")),
        land_queue_open_since=_iso(d.get("land_queue_open_since")),
        live_turns=_num(d.get("live_turns")),
        live_cost_usd=_num(d.get("live_cost_usd")),
        live_wakes=_int(d.get("live_wakes")),
        verified_done=bool(d.get("verified_done")),
        reopen_count=_int(d.get("reopen_count")), rework_count=_int(d.get("rework_count")),
        closed_at=_iso(d.get("closed_at")),
        tasks=[_task(t) for t in d.get("tasks") or []])


def _point(p: dict) -> CalibrationPoint | None:
    est, act = _num(p.get("estimate")), _num(p.get("actual"))
    if not est or not act or est <= 0 or act <= 0:
        return None
    return CalibrationPoint(id=str(p.get("id") or ""), summary=str(p.get("summary") or ""),
                            category=str(p.get("category") or ""), estimate=est, actual=act,
                            closed_at=_iso(p.get("closed_at")))


def _matrix(m: dict) -> Matrix:
    columns = [MatrixColumn(label=str(c.get("label") or ""),
                            reflect_version=str(c.get("reflect_version") or ""),
                            model=str(c.get("model") or "")) for c in m.get("columns") or []]
    rows = []
    for r in m.get("rows") or []:
        cells = []
        for c in columns:
            cell = (r.get("cells") or {}).get(c.label) or {}
            cells.append(MatrixCell(n=_int(cell.get("n")), median_cost=_num(cell.get("median_cost")),
                                    median_turns=_num(cell.get("median_turns")),
                                    success_rate=_num(cell.get("success_rate")),
                                    median_score=_num(cell.get("median_score")),
                                    older_spec=bool(cell.get("older_spec")),
                                    spec_hash=cell.get("spec_hash") or None,
                                    grader_version=cell.get("grader_version") or None,
                                    web_policy=cell.get("web_policy") or None,
                                    excluded=_int(cell.get("excluded"))))
        rows.append(MatrixRow(benchmark_id=str(r.get("benchmark_id") or ""),
                              summary=str(r.get("summary") or ""),
                              group=str(r.get("group") or "standard"), cells=cells))
    return Matrix(columns=columns, rows=rows)


def _run(r: dict) -> BenchmarkRun:
    return BenchmarkRun(
        run_id=str(r.get("run_id") or ""), item=str(r.get("item") or ""),
        item_spec_id=str(r["item_spec_id"]) if r.get("item_spec_id") else None,
        model=str(r.get("model") or ""), reflect_version=str(r.get("reflect_version") or ""),
        passed=bool(r.get("passed")), cost_usd=_num(r.get("cost_usd")),
        turns=_int(r.get("turns")), minutes=_num(r.get("minutes")),
        date=str(r.get("date") or ""), source=str(r.get("source") or ""),
        notes=str(r["notes"]) if r.get("notes") else None)


def to_response(data: dict) -> Benchmarks:
    cal = data.get("calibration") or {}
    return Benchmarks(
        active=[_deliverable(d) for d in data.get("active") or []],
        history=[_deliverable(d) for d in data.get("history") or []],
        calibration=Calibration(
            deliverable=[p for p in map(_point, cal.get("deliverable") or []) if p],
            task=[p for p in map(_point, cal.get("task") or []) if p]),
        matrix=_matrix(data.get("benchmarks") or {}),
        runs=[_run(r) for r in data.get("runs") or []],
        # To the hour: the model stamps the time of its read, and the ETag is
        # a hash of the body.
        generated_at=((_iso(data.get("generated_at")) or "")[:13] + ":00:00Z")
        if _iso(data.get("generated_at")) else "")


def build_router(require_user) -> APIRouter:
    router = APIRouter()

    @router.get("/benchmarks", response_model=Benchmarks, operation_id="get_benchmarks",
                responses={304: {"description": "Not modified"},
                           503: {"model": ErrorResponse, "description": "The scry database cannot be read"}})
    def get_benchmarks(request: Request, _email: str = Depends(require_user)):
        def read() -> Benchmarks:
            data = model.benchmarks_data()
            if data.get("error"):
                raise ApiError(503, "unavailable", str(data["error"]))
            return to_response(data)

        return conditional_json(request, ["benchmarks", model.db_stamp()], read)

    return router
