# @scry.bind impl.bmk8-est~00000001 spec.benchmark-estimation-engine~af1f9cb6#FR1
# @scry.bind impl.bmk8-est~00000002 spec.benchmark-estimation-engine~af1f9cb6#FR2
# @scry.bind impl.bmk8-est~00000003 spec.benchmark-estimation-engine~af1f9cb6#FR3
# @scry.bind impl.bmk8-est~00000004 spec.benchmark-estimation-engine~af1f9cb6#FR4
# @scry.bind impl.bmk8-est~00000005 spec.benchmark-estimation-engine~af1f9cb6#FR5
# @scry.bind impl.bmk8-est~00000006 spec.benchmark-estimation-engine~af1f9cb6#FR6
# <!-- @scry.entry
# id: code.bmk8-estimation~7627fc71
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:estimation"
#   - "estimation"
#   - "topic:analog-corpus"
#   - "analog-corpus"
#   - "S-BMK8"
# summary: >
#   S-BMK8 estimation engine implementation. Exposes query_analogs (analog
#   corpus query over finished task/deliverable records, read from the
#   benchmark ledgers through records.py, by category + model, returns median actual_cost_usd/turns/wall_clock; finished means
#   lifecycle_status accepted, matched on actual_model, or scry status
#   closed; fewer than MIN_ANALOGS = 3 analogs writes no estimate) and compute_eta
#   (ETA = estimate_expected_start + estimate_wall_clock_min; queue wait from
#   wakes.tsv median). Implements spec.benchmark-estimation-engine~af1f9cb6.
#   Also: S-BMK8, analog corpus, query_analogs, compute_eta, AnalogResult,
#   ETAResult, median actuals, sparsity, INV-BMK8-ETA-COMPONENTS,
#   INV-BMK8-SPARSITY-PROPAGATED, INV-BMK8-CORPUS-EXCLUDES-NULL-COST,
#   accepted deliverables as analogs, actual_model match, actuals_partial
#   excluded, exclude_id, MIN_ANALOGS, enough_analogs,
#   no estimates on the Benchmarks tab, every estimate blank.
# rationale: >
#   Without this module the planning pass (S-BMK9) has no callable surface
#   for analog grounding or ETA computation. The estimation engine must exist
#   as a standalone library so S-BMK9 can import it without circular deps.
# applies: >
#   implementing analog corpus queries, computing ETAs for deliverables,
#   grounding an estimate with past analogues, planning pass S-BMK9 calls
# seeded_questions:
#   - "query_analogs category model analog corpus"
#   - "compute_eta queue wait estimate_expected_start"
#   - "AnalogResult ETAResult estimation engine"
#   - "S-BMK8 implementation"
# @scry.entry.end -->
"""S-BMK8 — Estimation engine: analog corpus query and ETA computation.

Implements spec.benchmark-estimation-engine~af1f9cb6.

Exports:
    AnalogResult   — dataclass: analog query result with match count + medians
    ETAResult      — dataclass: ETA result (expected_start, eta)
    query_analogs  — query the analog corpus by category + model
    compute_eta    — compute ETA from declared_at + queue depth + wall_clock
    MIN_ANALOGS, enough_analogs — the fewest analogs an estimate is written from

Improvement loop (FR6)
----------------------
As more tasks and deliverables close, the analog corpus grows and
query_analogs returns better-grounded medians with no manual recalibration.
Calibration error trend (mean absolute error grouped by time window, S-BMK7)
measures improvement; a descending MAE trend means the corpus is working.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal

from agent.runtime.benchmark.records import Records


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass
class AnalogResult:
    """FR2: result of an analog corpus query.

    When matches == 0 (sparsity), all median fields are None
    (INV-BMK8-SPARSITY-PROPAGATED). The planning pass must never receive
    a synthetic median invented to paper over sparsity.
    """

    matches: int
    median_cost_usd: float | None
    median_turns: int | None
    median_wall_clock_min: int | None
    p25_cost_usd: float | None   # 25th percentile (optional context)
    p75_cost_usd: float | None   # 75th percentile (optional context)


@dataclass
class ETAResult:
    """FR4: result of an ETA computation.

    INV-BMK8-ETA-COMPONENTS:
        estimate_eta == estimate_expected_start + estimate_wall_clock_min
        estimate_eta is NEVER declared_at + estimate_wall_clock_min.
    """

    estimate_expected_start: datetime  # declared_at + estimated queue wait
    estimate_eta: datetime             # estimate_expected_start + wall_clock


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _median_float(values: list[float]) -> float:
    """Return the median of a non-empty sorted-or-unsorted list of floats."""
    n = len(values)
    s = sorted(values)
    mid = n // 2
    if n % 2 == 1:
        return float(s[mid])
    return (s[mid - 1] + s[mid]) / 2.0


def _median_int(values: list[int]) -> int:
    """Return the median of a non-empty list of ints, rounding down."""
    n = len(values)
    s = sorted(values)
    mid = n // 2
    if n % 2 == 1:
        return s[mid]
    return int((s[mid - 1] + s[mid]) / 2.0)


def _percentile_float(values: list[float], pct: float) -> float:
    """Return the pct-th percentile of a list of floats using nearest-rank."""
    s = sorted(values)
    idx = max(0, int(round(pct / 100.0 * len(s))) - 1)
    return float(s[idx])


def _default_db_path() -> Path:
    """Return the system scry project.db path."""
    from agent.lib.root import resolve_project_root
    from agent.lib.scry_path import resolve_project_db
    return resolve_project_db(resolve_project_root())


# ---------------------------------------------------------------------------
# FR2 — query_analogs
# ---------------------------------------------------------------------------


# A record counts as finished work in one of two ways (the reason
# ``is_analog`` has two branches):
#
# * Its lifecycle_status is ``accepted``. The lifecycle reconciler writes
#   that field and leaves the scry status column at ``active``, because
#   the column belongs to the marker. Such a record is matched on
#   ``actual_model``, the model its wakes ran on, which attribution
#   writes. A record with wake entries and no ``actual_model``, or
#   with ``actual_model: "unknown"`` (its last wake ran code from before
#   the field existed, so the field was not brought up to date), is
#   matched on the model of its costliest wake entry. A record whose first wake was
#   not attributed (``actuals_partial``) is left out: its sums are too
#   low.
# * Its scry status is ``closed`` (records closed by hand before the
#   reconciler). These are matched on ``actual_model`` when they have
#   one and on ``estimate_model`` otherwise.
_ACTUALS = ("actual_cost_usd", "actual_turns", "actual_wall_clock_min")


def _model_of(extras: dict) -> str | None:
    """actual_model, else the model of the costliest wake entry that
    names one."""
    model = extras.get("actual_model")
    if model is not None and model != "unknown":
        return model
    wakes = extras.get("wakes")
    named = [w for w in (wakes if isinstance(wakes, list) else [])
             if isinstance(w, dict) and w.get("model") is not None]
    if not named:
        return None
    return max(named, key=lambda w: w.get("cost_usd") or 0)["model"]


def is_analog(record: dict, category: str, model: str) -> bool:
    """Whether a record is finished work of this category on this model,
    with all three actuals (see the note above)."""
    ex = record.get("extras")
    if not isinstance(ex, dict) or ex.get("category") != category:
        return False
    if any(ex.get(k) is None for k in _ACTUALS):
        return False
    partial = ex.get("actuals_partial")
    if (ex.get("lifecycle_status") == "accepted" and (partial is None or partial == 0)
            and _model_of(ex) == model):
        return True
    if record.get("status") != "closed":
        return False
    closed_model = ex.get("actual_model")
    if closed_model is None:
        closed_model = ex.get("estimate_model")
    return closed_model == model


def analogs(
    records: list[dict], category: str, model: str, limit: int,
    exclude_id: str | None = None,
) -> list[tuple[float, int, int]]:
    """(cost, turns, wall clock minutes) of the analogs among ``records``,
    most recently finished first."""
    found = [r for r in records
             if r["id"] != (exclude_id or "") and is_analog(r, category, model)]
    found.sort(key=lambda r: r["id"])
    found.sort(
        key=lambda r: str(r["extras"].get("closed_at") or r.get("updated_at") or ""),
        reverse=True,
    )
    cost, turns, wall = (
        [r["extras"][k] for r in found[:limit]] for k in _ACTUALS
    )
    return [(float(c), int(t), int(w)) for c, t, w in zip(cost, turns, wall)]


# Fewer analogs than this and the planner writes no estimate (S-BMK8 FR3
# names 3 as the sparse limit): the median of one or two records is one
# record's cost, not a forecast.
MIN_ANALOGS = 3


def enough_analogs(result: "AnalogResult") -> bool:
    """True when an analog result is grounded enough to write as an estimate."""
    return result.matches >= MIN_ANALOGS and result.median_cost_usd is not None


def query_analogs(
    category: str,
    model: str,
    kind: Literal["deliverable", "task"],
    limit: int = 20,
    db_path: Path | None = None,
    exclude_id: str | None = None,
) -> AnalogResult:
    """FR2: The finished records matching category + model.

    The analog corpus (FR1) is every finished deliverable/task record in
    the benchmark ledgers with non-null actual_cost_usd, actual_turns, and
    actual_wall_clock_min. A record is finished when its
    lifecycle_status is ``accepted`` or its scry status is ``closed``
    (see the note above ``is_analog``). Records where actual_cost_usd
    IS NULL are excluded (INV-BMK8-CORPUS-EXCLUDES-NULL-COST).

    Args:
        category:  S-BMK3 category enum value (e.g. "spec-writing").
        model:     The model that does the work. Matched against
                   extras.actual_model; a closed record with no
                   actual_model is matched on extras.estimate_model.
        kind:      "deliverable" or "task".
        limit:     Max records to consider (default 20, most recently
                   finished first).
        db_path:   Path to the scry project.db, which says whose ledgers
                   are read; defaults to the project's system DB resolved
                   via resolve_project_db(). The database is not opened.
        exclude_id: A record id to leave out, so a record that is itself
                   finished is not its own analog.

    Returns:
        AnalogResult with match count and median actual values.
        When matches == 0, all median fields are None
        (INV-BMK8-SPARSITY-PROPAGATED).

    Improvement loop (FR6):
        As more tasks close, the analog corpus grows automatically.
        No periodic recalibration is required.
    """
    if db_path is None:
        db_path = _default_db_path()

    held = Records.for_db(db_path)
    select = held.deliverables if kind == "deliverable" else held.tasks
    rows = analogs(
        select(where=lambda ex: ex.get("category") == category),
        category, model, limit, exclude_id,
    )

    if not rows:
        return AnalogResult(
            matches=0,
            median_cost_usd=None,
            median_turns=None,
            median_wall_clock_min=None,
            p25_cost_usd=None,
            p75_cost_usd=None,
        )

    costs: list[float] = [float(r[0]) for r in rows]
    turns: list[int] = [int(r[1]) for r in rows]
    wall_clocks: list[int] = [int(r[2]) for r in rows]

    return AnalogResult(
        matches=len(rows),
        median_cost_usd=_median_float(costs),
        median_turns=_median_int(turns),
        median_wall_clock_min=_median_int(wall_clocks),
        p25_cost_usd=_percentile_float(costs, 25),
        p75_cost_usd=_percentile_float(costs, 75),
    )


def preview_estimate(
    category: str,
    work_model: str,
    kind: Literal["deliverable", "task"] = "deliverable",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """The estimate a record of this category would be declared with
    now, and nothing written.

    For a caller that has no record yet: the accept question of a plan
    shows each unit's estimate before any deliverable exists (plan
    design 4.4). The inputs are the two that plan adoption uses, the
    unit's category and its track's work model, and the lookup and the
    sparse rule are the ones a declaration uses (``query_analogs``,
    ``enough_analogs``), so the preview and the declared estimate differ
    only when finished work was recorded between the two.

    Nothing is written. A missing database gives the sparse answer. No start time or ETA is returned: those depend on
    when the record is declared.
    """
    if db_path is None:
        db_path = _default_db_path()
    out: dict[str, Any] = {
        "estimate_cost_usd": None, "estimate_turns": None,
        "estimate_wall_clock_min": None, "estimate_analogs": 0,
        "estimate_work_model": work_model,
    }
    if not Path(db_path).exists():
        return out
    analog = query_analogs(category=category, model=work_model, kind=kind,
                           db_path=Path(db_path))
    out["estimate_analogs"] = analog.matches
    if enough_analogs(analog):
        out["estimate_cost_usd"] = analog.median_cost_usd
        out["estimate_turns"] = analog.median_turns
        out["estimate_wall_clock_min"] = analog.median_wall_clock_min
    return out


# ---------------------------------------------------------------------------
# FR4 — compute_eta
# ---------------------------------------------------------------------------


def _get_median_wake_duration_min(
    wakes_tsv_path: Path | None,
    track: str | None,
    days: int = 30,
) -> float | None:
    """Return median actual_wall_clock_min per wake in the last *days* days.

    Reads *wakes_tsv_path*, filters to rows where:
      - started_at is within the last *days* days
      - track matches *track* (if provided)

    Returns the median wake duration in minutes, or None if no history.

    Columns used: started_at (index 2), ended_at (index 3), track (index 1).
    Both started_at and ended_at are Unix timestamps (float) in wakes.tsv.
    """
    if wakes_tsv_path is None or not wakes_tsv_path.exists():
        return None

    cutoff_ts = datetime.now(timezone.utc) - timedelta(days=days)
    cutoff_epoch = cutoff_ts.timestamp()

    durations: list[float] = []

    with wakes_tsv_path.open(encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh, delimiter="\t")
        header = next(reader, None)
        if header is None:
            return None

        col = {name: i for i, name in enumerate(header)}
        track_col = col.get("track", 1)
        started_col = col.get("started_at", 2)
        ended_col = col.get("ended_at", 3)

        for row in reader:
            if len(row) < max(track_col, started_col, ended_col) + 1:
                continue
            # Filter by track if requested
            if track is not None and row[track_col] != track:
                continue
            # Parse timestamps
            try:
                started = float(row[started_col])
                ended = float(row[ended_col])
            except (ValueError, IndexError):
                continue
            # Filter to last N days
            if started < cutoff_epoch:
                continue
            duration_min = (ended - started) / 60.0
            if duration_min > 0:
                durations.append(duration_min)

    if not durations:
        return None
    return _median_float(durations)


def compute_eta(
    declared_at: datetime,
    queue_depth: int,
    estimate_wall_clock_min: int,
    wakes_tsv_path: Path | None = None,
    track: str | None = None,
) -> ETAResult:
    """FR4: Compute ETA for a deliverable.

    Queue wait = queue_depth × track's median actual_wall_clock_min per
    wake from the last 30 days (from wakes.tsv). When no history exists,
    queue wait defaults to 0 (the wake fires immediately).

    estimate_expected_start = declared_at + queue wait
    estimate_eta            = estimate_expected_start + estimate_wall_clock_min

    INV-BMK8-ETA-COMPONENTS:
        estimate_eta is NEVER declared_at + estimate_wall_clock_min.
        It is always estimate_expected_start + estimate_wall_clock_min.
        These are equivalent only when queue_wait == 0 (the degenerate case).

    Args:
        declared_at:            When the deliverable was declared.
        queue_depth:            Number of pending inbox/followup items on the
                                owning track (the queue the deliverable waits behind).
        estimate_wall_clock_min: Estimated execution time in minutes.
        wakes_tsv_path:         Optional path to wakes.tsv for queue-wait
                                computation. When None, queue wait defaults to 0.
        track:                  Track name to filter wakes.tsv by. When None,
                                all tracks are included.

    Returns:
        ETAResult with estimate_expected_start and estimate_eta.
    """
    median_wake_min = _get_median_wake_duration_min(wakes_tsv_path, track)

    if median_wake_min is None or queue_depth <= 0:
        queue_wait_min = 0.0
    else:
        queue_wait_min = float(queue_depth) * median_wake_min

    estimate_expected_start = declared_at + timedelta(minutes=queue_wait_min)

    # INV-BMK8-ETA-COMPONENTS: always compute from estimate_expected_start,
    # never from declared_at directly.
    estimate_eta = estimate_expected_start + timedelta(minutes=estimate_wall_clock_min)

    return ETAResult(
        estimate_expected_start=estimate_expected_start,
        estimate_eta=estimate_eta,
    )
