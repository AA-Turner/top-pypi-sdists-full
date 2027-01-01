# @scry.bind impl.bmk8-ct~00000001 spec.benchmark-estimation-engine~af1f9cb6
"""S-BMK8 conformance tests for the estimation engine.

Covers all CT-BMK8-* test cases from
spec.benchmark-estimation-engine~af1f9cb6.

Run:
    uv run pytest agent/runtime/benchmark/test_bmk8_conformance.py -v

Conformance tests:
  CT-BMK8-ANALOG-QUERY     — query_analogs returns correct matches + median
  CT-BMK8-SPARSITY-ZERO    — empty category → matches=0 + all None medians
  CT-BMK8-NULL-EXCLUDED    — actual_cost_usd=NULL excluded from corpus
  CT-BMK8-ETA-COMPONENTS   — estimate_eta = expected_start + wall_clock_min
  CT-BMK8-QUEUE-WAIT-ZERO  — no wake history → expected_start = declared_at
"""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from agent.runtime.benchmark.bmk8_estimation import (
    AnalogResult,
    ETAResult,
    compute_eta,
    query_analogs,
)
from tests.records_seed import seed_ledgers


# ---------------------------------------------------------------------------
# DB fixture helpers
# ---------------------------------------------------------------------------


def _create_scry_db(records: list[dict]) -> Path:
    """Create a temporary SQLite DB with scry__doc table containing *records*.

    Returns the path to the DB file (caller must clean up with os.unlink).

    Each record dict should have:
        id (str), kind (str), status (str), extras (dict), updated_at (str)
    """
    # Its own directory: the ledgers go beside the database.
    db_path = Path(tempfile.mkdtemp()) / "project.db"

    with sqlite3.connect(str(db_path)) as conn:
        conn.execute("""
            CREATE TABLE scry__doc (
                id          TEXT PRIMARY KEY,
                kind        TEXT NOT NULL,
                status      TEXT NOT NULL,
                summary     TEXT,
                extras      TEXT,
                updated_at  TEXT
            )
        """)
        for rec in records:
            conn.execute(
                "INSERT INTO scry__doc (id, kind, status, summary, extras, updated_at)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (
                    rec["id"],
                    rec["kind"],
                    rec.get("status", "closed"),
                    rec.get("summary", ""),
                    json.dumps(rec.get("extras", {})),
                    rec.get("updated_at", "2026-12-12T22:00:00Z"),
                ),
            )

    seed_ledgers(db_path)
    return db_path


def _task_extras(
    *,
    category: str = "spec-writing",
    model: str = "claude-sonnet-4-6",
    actual_cost_usd: float | None = 0.30,
    actual_turns: int | None = 15,
    actual_wall_clock_min: int | None = 25,
) -> dict:
    """Minimal extras dict for a closed task fixture."""
    base = {
        "deliverable_id": "deliverable.test~abc00000",
        "category": category,
        "estimate_model": model,
        "estimate_cost_usd": actual_cost_usd,
        "estimate_turns": actual_turns,
        "estimate_wall_clock_min": actual_wall_clock_min,
        "estimate_declared_at": "2026-12-12T20:00:00Z",
        "estimate_expected_start": "2026-12-12T20:00:00Z",
        "estimate_eta": "2026-12-12T21:00:00Z",
        "estimate_reflect_version": "v0.9.29",
        "verified_done": True,
    }
    if actual_cost_usd is not None:
        base["actual_cost_usd"] = actual_cost_usd
    if actual_turns is not None:
        base["actual_turns"] = actual_turns
    if actual_wall_clock_min is not None:
        base["actual_wall_clock_min"] = actual_wall_clock_min
    return base


# ---------------------------------------------------------------------------
# CT-BMK8-ANALOG-QUERY
# ---------------------------------------------------------------------------


def test_analog_query_matches_and_median():
    """CT-BMK8-ANALOG-QUERY: 5 closed spec-writing tasks → matches=5 + correct median."""
    # Build 5 fixtures with known actual_cost_usd values.
    # Sorted: [0.10, 0.20, 0.30, 0.40, 0.50] → median = 0.30 (index 2)
    cost_values = [0.10, 0.20, 0.30, 0.40, 0.50]
    model = "claude-sonnet-4-6"

    records = [
        {
            "id": f"task.bmk8-analog-{i}~0000000{i}",
            "kind": "task",
            "status": "closed",
            "extras": _task_extras(
                category="spec-writing",
                model=model,
                actual_cost_usd=cost,
                actual_turns=10 + i,
                actual_wall_clock_min=20 + i,
            ),
        }
        for i, cost in enumerate(cost_values)
    ]

    db_path = _create_scry_db(records)
    try:
        result = query_analogs(
            category="spec-writing",
            model=model,
            kind="task",
            db_path=db_path,
        )

        assert result.matches == 5, (
            f"Expected matches=5, got {result.matches}"
        )
        assert result.median_cost_usd == pytest.approx(0.30, abs=1e-9), (
            f"Expected median_cost_usd=0.30, got {result.median_cost_usd}"
        )
        assert result.median_cost_usd is not None
        assert result.median_turns is not None
        assert result.median_wall_clock_min is not None
    finally:
        os.unlink(db_path)


# ---------------------------------------------------------------------------
# CT-BMK8-SPARSITY-ZERO
# ---------------------------------------------------------------------------


def test_sparsity_zero_matches_all_none():
    """CT-BMK8-SPARSITY-ZERO: empty category → matches=0, all medians are None.

    Verifies INV-BMK8-SPARSITY-PROPAGATED: when matches == 0, the
    estimation engine returns None for all median fields instead of
    inventing a synthetic median.
    """
    # DB has tasks but in a different category
    records = [
        {
            "id": "task.bmk8-sparsity-other~00000000",
            "kind": "task",
            "status": "closed",
            "extras": _task_extras(category="code-shipping"),
        }
    ]
    db_path = _create_scry_db(records)
    try:
        result = query_analogs(
            category="investigation",  # no records for this category
            model="claude-sonnet-4-6",
            kind="task",
            db_path=db_path,
        )

        assert result.matches == 0, (
            f"Expected matches=0, got {result.matches}"
        )
        assert result.median_cost_usd is None, (
            "INV-BMK8-SPARSITY-PROPAGATED: median_cost_usd must be None when matches=0"
        )
        assert result.median_turns is None, (
            "INV-BMK8-SPARSITY-PROPAGATED: median_turns must be None when matches=0"
        )
        assert result.median_wall_clock_min is None, (
            "INV-BMK8-SPARSITY-PROPAGATED: median_wall_clock_min must be None when matches=0"
        )
        assert result.p25_cost_usd is None
        assert result.p75_cost_usd is None
    finally:
        os.unlink(db_path)


# ---------------------------------------------------------------------------
# CT-BMK8-NULL-EXCLUDED
# ---------------------------------------------------------------------------


def test_null_cost_excluded_from_corpus():
    """CT-BMK8-NULL-EXCLUDED: task with actual_cost_usd=NULL is excluded from corpus.

    Verifies INV-BMK8-CORPUS-EXCLUDES-NULL-COST: records with
    actual_cost_usd IS NULL must not appear in query results or affect
    the median.
    """
    # 3 valid tasks with costs [0.20, 0.40, 0.60] → median = 0.40
    # 1 null-cost task (must be excluded)
    model = "claude-sonnet-4-6"
    valid_costs = [0.20, 0.40, 0.60]

    records = [
        {
            "id": f"task.bmk8-null-valid-{i}~0000000{i}",
            "kind": "task",
            "status": "closed",
            "extras": _task_extras(
                category="spec-writing",
                model=model,
                actual_cost_usd=cost,
                actual_turns=10,
                actual_wall_clock_min=20,
            ),
        }
        for i, cost in enumerate(valid_costs)
    ]
    # Null-cost task: actual_cost_usd intentionally absent (IS NULL in DB)
    null_extras = {
        "deliverable_id": "deliverable.test~abc00000",
        "category": "spec-writing",
        "estimate_model": model,
        "estimate_cost_usd": 0.50,
        "estimate_turns": 10,
        "estimate_wall_clock_min": 20,
        "estimate_declared_at": "2026-12-12T20:00:00Z",
        "estimate_expected_start": "2026-12-12T20:00:00Z",
        "estimate_eta": "2026-12-12T21:00:00Z",
        "estimate_reflect_version": "v0.9.29",
        "verified_done": True,
        # actual_cost_usd intentionally omitted — this record must be excluded
        "actual_turns": 10,
        "actual_wall_clock_min": 20,
    }
    records.append({
        "id": "task.bmk8-null-excluded~00000099",
        "kind": "task",
        "status": "closed",
        "extras": null_extras,
    })

    db_path = _create_scry_db(records)
    try:
        result = query_analogs(
            category="spec-writing",
            model=model,
            kind="task",
            db_path=db_path,
        )

        # Only the 3 valid records should be matched (null-cost excluded)
        assert result.matches == 3, (
            f"INV-BMK8-CORPUS-EXCLUDES-NULL-COST: expected matches=3 "
            f"(null-cost task excluded), got {result.matches}"
        )
        # Median of [0.20, 0.40, 0.60] = 0.40
        assert result.median_cost_usd == pytest.approx(0.40, abs=1e-9), (
            f"Expected median_cost_usd=0.40, got {result.median_cost_usd}"
        )
    finally:
        os.unlink(db_path)


# ---------------------------------------------------------------------------
# CT-BMK8-ETA-COMPONENTS
# ---------------------------------------------------------------------------


def test_eta_components_from_expected_start():
    """CT-BMK8-ETA-COMPONENTS: estimate_eta = expected_start + wall_clock_min.

    Verifies INV-BMK8-ETA-COMPONENTS: estimate_eta must equal
    estimate_expected_start + estimate_wall_clock_min, NOT
    declared_at + estimate_wall_clock_min.
    """
    # Build a minimal wakes.tsv with one entry so there is queue history
    _MODEL = "claude-sonnet-4-6"
    _TRACK = "reflect-worker"

    # Wake started 10 min ago, ended 5 min ago → duration = 5 min
    now_epoch = datetime.now(timezone.utc).timestamp()
    wake_started = now_epoch - 600   # 10 min ago
    wake_ended = now_epoch - 300     # 5 min ago

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".tsv", delete=False, encoding="utf-8"
    ) as fh:
        fh.write(
            "wake_id\ttrack\tstarted_at\tended_at\tslept_clean\t"
            "num_turns\tcost_usd\tearly_break_reason\ttranscript_path\t"
            "model\treflect_commit\treflect_version_tag\twake_md_git_sha\n"
        )
        fh.write(
            f"wake-eta-test\t{_TRACK}\t{wake_started}\t{wake_ended}\t"
            f"1\t5\t0.01\t-\t-\t{_MODEL}\tabc1234\tv0.9.29\t9f1e2d3\n"
        )
        tsv_path = Path(fh.name)

    declared_at = datetime(2026, 12, 12, 22, 0, 0, tzinfo=timezone.utc)
    queue_depth = 2
    estimate_wall_clock_min = 30

    try:
        result = compute_eta(
            declared_at=declared_at,
            queue_depth=queue_depth,
            estimate_wall_clock_min=estimate_wall_clock_min,
            wakes_tsv_path=tsv_path,
            track=_TRACK,
        )

        # Verify INV-BMK8-ETA-COMPONENTS:
        #   estimate_eta = estimate_expected_start + wall_clock_min
        expected_eta_from_start = result.estimate_expected_start + timedelta(
            minutes=estimate_wall_clock_min
        )
        assert result.estimate_eta == expected_eta_from_start, (
            "INV-BMK8-ETA-COMPONENTS: estimate_eta must equal "
            "estimate_expected_start + estimate_wall_clock_min; "
            f"got estimate_eta={result.estimate_eta}, "
            f"expected {expected_eta_from_start}"
        )

        # Also verify estimate_eta != declared_at + wall_clock_min
        # (they differ because queue wait > 0 when history exists)
        naive_eta = declared_at + timedelta(minutes=estimate_wall_clock_min)
        assert result.estimate_eta != naive_eta, (
            "INV-BMK8-ETA-COMPONENTS violated: estimate_eta should not equal "
            "declared_at + estimate_wall_clock_min when queue wait > 0; "
            f"both equal {naive_eta}"
        )
    finally:
        os.unlink(tsv_path)


# ---------------------------------------------------------------------------
# CT-BMK8-QUEUE-WAIT-ZERO
# ---------------------------------------------------------------------------


def test_queue_wait_zero_when_no_history():
    """CT-BMK8-QUEUE-WAIT-ZERO: no wake history → expected_start == declared_at.

    When wakes_tsv_path is None (no history), queue wait defaults to 0 and
    estimate_expected_start equals declared_at exactly.
    """
    declared_at = datetime(2026, 12, 12, 22, 0, 0, tzinfo=timezone.utc)
    queue_depth = 5     # non-zero depth — but no history means wait = 0
    estimate_wall_clock_min = 20

    result = compute_eta(
        declared_at=declared_at,
        queue_depth=queue_depth,
        estimate_wall_clock_min=estimate_wall_clock_min,
        wakes_tsv_path=None,   # no history
    )

    assert result.estimate_expected_start == declared_at, (
        "CT-BMK8-QUEUE-WAIT-ZERO: when no wake history exists, "
        "queue wait defaults to 0 and estimate_expected_start must "
        f"equal declared_at={declared_at}; got {result.estimate_expected_start}"
    )
    # ETA is still correct per INV-BMK8-ETA-COMPONENTS
    expected_eta = declared_at + timedelta(minutes=estimate_wall_clock_min)
    assert result.estimate_eta == expected_eta, (
        f"estimate_eta should be declared_at + {estimate_wall_clock_min}min "
        f"when queue_wait=0; got {result.estimate_eta}, expected {expected_eta}"
    )
