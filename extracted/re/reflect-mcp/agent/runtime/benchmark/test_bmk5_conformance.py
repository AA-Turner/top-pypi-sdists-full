# @scry.bind impl.bmk5-ct~00000000 spec.benchmark-cost-aggregator-v2~f4f658c4
"""S-BMK5 conformance tests for cost-aggregator v2.

Covers:
  CT-BMK5-TRACK-COLUMN       FR1 — wakes.tsv header has 14 columns,
                                     column 14 is 'track'
  CT-BMK5-TASK-ATTRIBUTION   FR2 — task extras updated with wake cost
  CT-BMK5-DELIVERABLE-ROLLUP FR3 — deliverable actual = sum of tasks
  CT-BMK5-PLANNING-ISOLATION FR4 — planning_cost_usd not in actuals
  CT-BMK5-NULL-PROPAGATION   FR6 — unknown model → actual_cost_usd NULL
  CT-BMK5-DAILY-CONSTRAINT   FR5 — daily-run timestamp tracked/checked

Run:
    uv run pytest agent/runtime/benchmark/test_bmk5_conformance.py -v
"""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

import pytest

from agent.runtime.benchmark.bmk5_aggregator import (
    DAILY_CONSTRAINT_SECONDS,
    DailyConstraintViolation,
    attribute_task_cost_to_extras,
    check_daily_constraint,
    rollup_deliverable_from_tasks,
    update_last_run_timestamp,
)
from agent.runtime.wake import WAKES_TSV_HEADER


# ---------------------------------------------------------------------------
# CT-BMK5-TRACK-COLUMN
# ---------------------------------------------------------------------------


def test_track_column_in_header():
    """CT-BMK5-TRACK-COLUMN: WAKES_TSV_HEADER has 14 columns; column 14 is
    'track' (INV-BMK5-TRACK-COLUMN).
    """
    columns = WAKES_TSV_HEADER.rstrip("\n").split("\t")
    # S-BMK5 extends the header from 13 to 14 columns.
    assert len(columns) == 14, (
        f"Expected 14 columns in WAKES_TSV_HEADER after S-BMK5, "
        f"got {len(columns)}: {columns}"
    )
    # Column 14 (index 13, 0-based) must be 'track'.
    assert columns[13] == "track", (
        f"Expected column 14 (index 13) to be 'track', "
        f"got {columns[13]!r}. Full header: {columns}"
    )
    # The 'track' column must be non-empty (non-blank header value
    # used here as a proxy for the invariant; actual runtime rows
    # are tested via the wake-end hook integration).
    assert columns[13].strip() != "", (
        "Column 14 header value must not be blank"
    )


# ---------------------------------------------------------------------------
# CT-BMK5-TASK-ATTRIBUTION
# ---------------------------------------------------------------------------


def _task_extras_base() -> dict:
    """Minimal task extras for attribution tests."""
    return {
        "deliverable_id": "deliverable.test~000001",
        "category": "code-shipping",
        "verified_done": False,
    }


def test_task_attribution_updates_actuals():
    """CT-BMK5-TASK-ATTRIBUTION: attribute_task_cost_to_extras updates
    actual_cost_usd, actual_turns, actual_wakes on the task.
    """
    extras = _task_extras_base()
    result = attribute_task_cost_to_extras(extras, cost_usd=0.05, num_turns=10)

    assert result["actual_cost_usd"] == pytest.approx(0.05)
    assert result["actual_turns"] == 10
    assert result["actual_wakes"] == 1


def test_task_attribution_accumulates_across_wakes():
    """Running sum: calling attribution twice adds costs and turns."""
    extras = _task_extras_base()
    after_w1 = attribute_task_cost_to_extras(extras, cost_usd=0.03, num_turns=5)
    after_w2 = attribute_task_cost_to_extras(after_w1, cost_usd=0.07, num_turns=12)

    assert after_w2["actual_cost_usd"] == pytest.approx(0.10)
    assert after_w2["actual_turns"] == 17
    assert after_w2["actual_wakes"] == 2


def test_task_attribution_does_not_modify_original():
    """attribute_task_cost_to_extras returns a new dict."""
    extras = _task_extras_base()
    attribute_task_cost_to_extras(extras, cost_usd=0.01, num_turns=3)
    assert "actual_cost_usd" not in extras


# ---------------------------------------------------------------------------
# CT-BMK5-DELIVERABLE-ROLLUP
# ---------------------------------------------------------------------------


def _task(deliverable_id: str, cost: float, turns: int, wakes: int,
          done: bool = True) -> dict:
    return {
        "deliverable_id": deliverable_id,
        "category": "code-shipping",
        "verified_done": done,
        "actual_cost_usd": cost,
        "actual_turns": turns,
        "actual_wakes": wakes,
    }


def _deliverable_extras() -> dict:
    """Minimal deliverable extras for rollup tests."""
    return {
        "estimate_cost_usd": 1.0,
        "estimate_turns": 50,
        "estimate_wall_clock_min": 30,
        "estimate_declared_at": "2026-12-12T22:00:00Z",
        "estimate_expected_start": "2026-12-12T22:00:00Z",
        "estimate_eta": "2026-12-12T22:30:00Z",
        "estimate_model": "claude-sonnet-4-6",
        "estimate_reflect_version": "v0.9.27",
        "planning_cost_usd": 0.0,
        "category": "code-shipping",
        "owning_track": "reflect-worker",
        "verified_done": False,
        "reopen_count": 0,
        "rework_count": 0,
        "benchmark_id": None,
        "benchmark_run_id": None,
    }


def test_deliverable_rollup_sums_closed_tasks():
    """CT-BMK5-DELIVERABLE-ROLLUP: deliverable actual_cost_usd =
    sum of two closed tasks.
    """
    d_extras = _deliverable_extras()
    tasks = [
        _task("d-01", cost=0.04, turns=8, wakes=1),
        _task("d-01", cost=0.06, turns=12, wakes=2),
    ]
    result = rollup_deliverable_from_tasks(d_extras, tasks)

    assert result["actual_cost_usd"] == pytest.approx(0.10)
    assert result["actual_turns"] == 20
    assert result["actual_wakes"] == 3


def test_deliverable_rollup_excludes_open_tasks():
    """Only verified_done=True tasks are included in the rollup."""
    d_extras = _deliverable_extras()
    tasks = [
        _task("d-01", cost=0.04, turns=8, wakes=1, done=True),
        _task("d-01", cost=0.99, turns=100, wakes=10, done=False),
    ]
    result = rollup_deliverable_from_tasks(d_extras, tasks)

    assert result["actual_cost_usd"] == pytest.approx(0.04)
    assert result["actual_turns"] == 8
    assert result["actual_wakes"] == 1


# ---------------------------------------------------------------------------
# CT-BMK5-PLANNING-ISOLATION
# ---------------------------------------------------------------------------


def test_planning_cost_not_in_deliverable_actual():
    """CT-BMK5-PLANNING-ISOLATION: planning_cost_usd=0.03 on deliverable is
    not included in actual_cost_usd (FR4 / INV-BMK5-NO-PLANNING-IN-ACTUAL).
    """
    d_extras = _deliverable_extras()
    d_extras["planning_cost_usd"] = 0.03

    tasks = [
        _task("d-01", cost=0.10, turns=20, wakes=2),
        _task("d-01", cost=0.15, turns=25, wakes=3),
    ]
    result = rollup_deliverable_from_tasks(d_extras, tasks)

    # actual_cost_usd must be task sum only (0.25), not 0.28
    assert result["actual_cost_usd"] == pytest.approx(0.25), (
        f"actual_cost_usd should be task sum 0.25, "
        f"not 0.28 (which would include planning). "
        f"Got {result['actual_cost_usd']}"
    )
    # planning_cost_usd must not be modified
    assert result["planning_cost_usd"] == pytest.approx(0.03), (
        "planning_cost_usd must not be altered by the rollup"
    )


# ---------------------------------------------------------------------------
# CT-BMK5-NULL-PROPAGATION
# ---------------------------------------------------------------------------


def test_null_propagation_for_unknown_model():
    """CT-BMK5-NULL-PROPAGATION: cost_usd=None (unknown model) →
    task actual_cost_usd is None, not 0.0
    (FR6 / INV-BMK5-NULL-NOT-ZERO).
    """
    extras = _task_extras_base()
    result = attribute_task_cost_to_extras(extras, cost_usd=None, num_turns=7)

    assert result["actual_cost_usd"] is None, (
        f"Expected actual_cost_usd=None for unknown model; "
        f"got {result['actual_cost_usd']!r}"
    )
    # Turns and wakes still increment even with unknown cost
    assert result["actual_turns"] == 7
    assert result["actual_wakes"] == 1


def test_null_propagation_in_deliverable_rollup():
    """A single NULL-cost task makes the deliverable rollup NULL."""
    d_extras = _deliverable_extras()
    tasks = [
        _task("d-01", cost=0.05, turns=10, wakes=1, done=True),
        # NULL cost task
        {
            "deliverable_id": "d-01",
            "category": "code-shipping",
            "verified_done": True,
            "actual_cost_usd": None,
            "actual_turns": 5,
            "actual_wakes": 1,
        },
    ]
    result = rollup_deliverable_from_tasks(d_extras, tasks)
    assert result["actual_cost_usd"] is None, (
        "Deliverable with any NULL-cost closed task should have "
        f"actual_cost_usd=None, got {result['actual_cost_usd']!r}"
    )


# ---------------------------------------------------------------------------
# CT-BMK5-DAILY-CONSTRAINT
# ---------------------------------------------------------------------------


def test_daily_constraint_no_stamp_raises():
    """CT-BMK5-DAILY-CONSTRAINT (a): missing last-run stamp raises
    DailyConstraintViolation.
    """
    with tempfile.TemporaryDirectory() as td:
        stamp = Path(td) / ".aggregator-last-run"
        with pytest.raises(DailyConstraintViolation, match="INV-BMK5-DAILY-RUN"):
            check_daily_constraint(stamp)


def test_daily_constraint_stale_stamp_raises():
    """CT-BMK5-DAILY-CONSTRAINT (b): stamp older than 24h raises
    DailyConstraintViolation.
    """
    with tempfile.TemporaryDirectory() as td:
        stamp = Path(td) / ".aggregator-last-run"
        stale_ts = time.time() - DAILY_CONSTRAINT_SECONDS - 10
        stamp.write_text(str(stale_ts), encoding="utf-8")
        with pytest.raises(DailyConstraintViolation, match="INV-BMK5-DAILY-RUN"):
            check_daily_constraint(stamp)


def test_daily_constraint_fresh_stamp_returns_true():
    """CT-BMK5-DAILY-CONSTRAINT (c): fresh stamp (< 24h ago) returns True.
    """
    with tempfile.TemporaryDirectory() as td:
        stamp = Path(td) / ".aggregator-last-run"
        update_last_run_timestamp(stamp)
        result = check_daily_constraint(stamp)
        assert result is True


def test_update_last_run_writes_readable_timestamp():
    """update_last_run_timestamp writes a float-parseable timestamp."""
    with tempfile.TemporaryDirectory() as td:
        stamp = Path(td) / ".aggregator-last-run"
        before = time.time()
        update_last_run_timestamp(stamp)
        after = time.time()

        assert stamp.exists(), "stamp file must be created"
        ts = float(stamp.read_text(encoding="utf-8").strip())
        assert before <= ts <= after, (
            f"timestamp {ts} not in [{before}, {after}]"
        )
