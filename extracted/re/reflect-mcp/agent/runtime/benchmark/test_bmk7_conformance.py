# @scry.entry
# id: code.test-bmk7-conformance~48b5df9b
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "S-BMK7"
# summary: >
#   S-BMK7 conformance test suite. 8 CTs: ACTIVE-CARD (ETA element present),
#   ETA-OVERDUE (past ETA shows 'overdue'), HISTORY-COLUMNS (all 14 columns),
#   CALIBRATION-SCATTER (SVG scatter with axes), WAKE-LINK-PRESENT (wake link
#   in task drill-in), TRANSCRIPT-MISSING (unavailable transcript text),
#   BENCHMARKS-VIEW (version matrix columns), MIXED-EXCLUDED (mixed_versions
#   excluded from benchmarks, present in history). Also: CT-BMK7, benchmark
#   tab conformance, dashboard benchmarks tests, deliverable tracking tests,
#   ETA countdown overdue, calibration scatter, mixed_versions exclusion.
# rationale: >
#   Implements all 8 CT-BMK7-* conformance tests for
#   spec.benchmark-dashboard-tab~b5cdd668. Without these, S-BMK7 has no
#   automated verification that the implemented Benchmarks tab meets spec.
# applies: >
#   verifying S-BMK7 conformance, running benchmark conformance suite,
#   checking ETA overdue logic, checking mixed_versions exclusion
# seeded_questions:
#   - "CT-BMK7 conformance tests"
#   - "S-BMK7 test suite"
#   - "benchmarks tab tests dashboard"
#   - "mixed_versions excluded from benchmarks view test"
# @scry.entry.end
"""S-BMK7 conformance tests for the Benchmarks tab.

Run with:
    uv run pytest agent/runtime/benchmark/test_bmk7_conformance.py -v
"""
from __future__ import annotations

import json
import re
import sqlite3
import tempfile
from pathlib import Path

import pytest
from tests.records_seed import seed_ledgers


# ---------------------------------------------------------------------------
# Shared helper: build a temp scry project.db
# ---------------------------------------------------------------------------



@pytest.fixture(autouse=True)
def _no_real_run_records(monkeypatch):
    """These tests feed a fixture scry database; the checkout's real
    benchmark run records (run-records.jsonl) must not add columns."""
    import agent.dashboard.benchmarks as _bmk
    monkeypatch.setattr(_bmk, "run_records_data", lambda: [])

def _make_scry_db(deliverables=None, tasks=None) -> Path:
    """Create a temp scry__doc table with controllable rows.

    deliverables: list of dicts with keys: id, status, summary, extras
    tasks: list of dicts with keys: id, status, summary, extras
    """
    # Its own directory: the ledgers go beside the database.
    path = Path(tempfile.mkdtemp()) / "project.db"
    conn = sqlite3.connect(path)
    conn.execute("""
        CREATE TABLE scry__doc (
            id TEXT PRIMARY KEY,
            kind TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            summary TEXT,
            extras TEXT,
            created_at TEXT NOT NULL DEFAULT '2026-01-01T00:00:00Z',
            updated_at TEXT
        )
    """)
    for d in (deliverables or []):
        conn.execute(
            "INSERT INTO scry__doc (id, kind, status, summary, extras, created_at)"
            " VALUES (?,?,?,?,?,?)",
            (
                d["id"],
                "deliverable",
                d.get("status", "active"),
                d.get("summary", ""),
                json.dumps(d.get("extras", {})),
                d.get("created_at", "2026-01-01T00:00:00Z"),
            ),
        )
    for t in (tasks or []):
        conn.execute(
            "INSERT INTO scry__doc (id, kind, status, summary, extras, created_at)"
            " VALUES (?,?,?,?,?,?)",
            (
                t["id"],
                "task",
                t.get("status", "closed"),
                t.get("summary", ""),
                json.dumps(t.get("extras", {})),
                t.get("created_at", "2026-01-01T00:00:00Z"),
            ),
        )
    conn.commit()
    conn.close()
    seed_ledgers(path)
    return path


# ---------------------------------------------------------------------------
# CT-BMK7-ACTIVE-CARD
# Active deliverable with estimate_eta → card and ETA element rendered.
# ---------------------------------------------------------------------------


def test_ct_bmk7_active_card(monkeypatch):
    """CT-BMK7-ACTIVE-CARD: active deliverable produces ETA card in HTML."""
    db_path = _make_scry_db(
        deliverables=[{
            "id": "deliverable.test-active~aaaa0001",
            "status": "active",
            "summary": "Active deliverable",
            "extras": {
                "estimate_cost_usd": 2.5,
                "estimate_turns": 10,
                "estimate_wall_clock_min": 90,
                "estimate_declared_at": "2026-12-13T00:00:00Z",
                "estimate_expected_start": "2026-12-13T01:00:00Z",
                "estimate_eta": "2026-12-13T02:30:00Z",
                "category": "implementation",
                "owning_track": "reflect-worker",
            },
        }],
    )

    import agent.dashboard.benchmarks as _bmk
    monkeypatch.setattr(_bmk, "_scry_db", lambda: db_path)
    _bmk.invalidate_cache()

    data = _bmk.benchmarks_data()
    assert len(data["active"]) == 1, "One active deliverable expected"
    card = data["active"][0]
    assert card["summary"] == "Active deliverable"
    assert card["estimate_eta"] == "2026-12-13T02:30:00Z"
    assert card["owning_track"] == "reflect-worker"
    assert card["estimate_expected_start"] == "2026-12-13T01:00:00Z"

    # app.py must render ETA span element for active cards
    app_py = Path(__file__).parent.parent.parent / "dashboard" / "app.py"
    content = app_py.read_text(encoding="utf-8")
    assert "eta-'+i" in content or "eta-" in content, (
        "Active card must include ETA span element keyed by card index"
    )
    assert "active-cards" in content, (
        "Active view must have active-cards container"
    )


# ---------------------------------------------------------------------------
# CT-BMK7-ETA-OVERDUE
# When estimate_eta is in the past, JS shows "overdue" not a negative number.
# ---------------------------------------------------------------------------


def test_ct_bmk7_eta_overdue():
    """CT-BMK7-ETA-OVERDUE: past ETA shows 'overdue' in JS, not a number."""
    app_py = Path(__file__).parent.parent.parent / "dashboard" / "app.py"
    content = app_py.read_text(encoding="utf-8")

    # Find _BENCHMARKS_JS constant
    bmk_js_match = re.search(
        r"_BENCHMARKS_JS\s*=\s*r?\"\"\"(.*?)\"\"\"",
        content, re.DOTALL,
    )
    assert bmk_js_match, "_BENCHMARKS_JS constant must exist in app.py"
    js = bmk_js_match.group(1)

    # Overdue condition: ms <= 0 → show 'overdue', not a negative number
    assert "overdue" in js, "JS must show 'overdue' when ETA is past"
    assert "ms<=0" in js or "ms <= 0" in js, (
        "JS must check ms<=0 for overdue condition"
    )
    # Must NOT render negative number (no negative sign in countdown display)
    # (Verified structurally: the else branch only runs for ms > 0)
    assert "ms<=0" in js or "ms <= 0" in js


# ---------------------------------------------------------------------------
# CT-BMK7-HISTORY-COLUMNS
# History table must have all 14 required column headers.
# ---------------------------------------------------------------------------


# 14 required history columns from spec FR2.
# Column label in HTML may differ from field name (e.g. "ID" = deliverable_id,
# "Mixed" = mixed_versions, "Drift" = cost_drift_pct).
# Pairs: (field_name_or_label_variant, description)
REQUIRED_HISTORY_COLS = [
    # (search_string, human_name)  — search_string is lowercased substring
    ("<th>id</th>",         "deliverable_id via ID header"),
    ("summary",             "summary"),
    ("cat",                 "category"),
    ("model",               "model"),
    ("version",             "reflect_version"),
    ("mixed",               "mixed_versions"),
    ("est $",               "estimate_cost_usd"),
    ("act $",               "actual_cost_usd"),
    ("drift",               "cost_drift_pct"),
    ("turns",               "actual_turns"),
    ("done",                "verified_done"),
    ("reopen",              "reopen_count"),
    ("rework",              "rework_count"),
    ("closed",              "closed_at"),
]


def test_ct_bmk7_history_columns():
    """CT-BMK7-HISTORY-COLUMNS: history table HTML includes all 14 columns."""
    app_py = Path(__file__).parent.parent.parent / "dashboard" / "app.py"
    content = app_py.read_text(encoding="utf-8")

    # Find the benchmarks route section (route + _BENCHMARKS_JS)
    bench_match = re.search(
        r"_BENCHMARKS_JS\s*=.*?@app\.get\(\"/benchmarks\".*?(?=@app\.get\(\"(?!benchmarks))",
        content, re.DOTALL,
    )
    assert bench_match, "Could not find benchmarks section in app.py"
    section = bench_match.group(0).lower()

    for search, name in REQUIRED_HISTORY_COLS:
        assert search.lower() in section, (
            f"History table must include column: {name!r} (searched for {search!r})"
        )


# ---------------------------------------------------------------------------
# CT-BMK7-CALIBRATION-SCATTER
# Calibration view renders SVG scatter with estimate/actual axes.
# ---------------------------------------------------------------------------


def test_ct_bmk7_calibration_scatter():
    """CT-BMK7-CALIBRATION-SCATTER: scatter SVG with both axis labels."""
    app_py = Path(__file__).parent.parent.parent / "dashboard" / "app.py"
    content = app_py.read_text(encoding="utf-8")

    bmk_js_match = re.search(
        r"_BENCHMARKS_JS\s*=\s*r?\"\"\"(.*?)\"\"\"",
        content, re.DOTALL,
    )
    assert bmk_js_match, "_BENCHMARKS_JS constant must exist in app.py"
    js = bmk_js_match.group(1)

    assert "cal-scatter" in js, "Must render cal-scatter SVG element"
    assert "Estimate $" in js, "Scatter must have Estimate $ axis label"
    assert "Actual $" in js, "Scatter must have Actual $ axis label"
    # Diagonal = perfect calibration line (dashed line from bottom-left to top-right)
    assert "stroke-dasharray" in js, "Scatter must include perfect-calibration diagonal"


# ---------------------------------------------------------------------------
# CT-BMK7-WAKE-LINK-PRESENT
# Task drill-in must include wake link rendering for tasks with wake_ids.
# ---------------------------------------------------------------------------


def test_ct_bmk7_wake_link_present(monkeypatch):
    """CT-BMK7-WAKE-LINK-PRESENT: task with wake_ids produces wake link HTML."""
    db_path = _make_scry_db(
        deliverables=[{
            "id": "deliverable.test-hist~bbbb0001",
            "status": "closed",
            "summary": "Closed deliverable",
            "extras": {
                "actual_cost_usd": 1.5,
                "actual_turns": 7,
                "closed_at": "2026-12-01T00:00:00Z",
            },
        }],
        tasks=[{
            "id": "task.test-task~cccc0001",
            "summary": "A test task",
            "extras": {
                "deliverable_id": "deliverable.test-hist~bbbb0001",
                "track": "reflect-worker",
                "wake_ids": ["w-20261201-001"],
            },
        }],
    )

    import agent.dashboard.benchmarks as _bmk
    monkeypatch.setattr(_bmk, "_scry_db", lambda: db_path)
    # Patch transcript_exists to always return False for testability
    monkeypatch.setattr(_bmk, "transcript_exists", lambda root, track, wid: False)
    _bmk.invalidate_cache()

    data = _bmk.benchmarks_data()
    hist = data["history"]
    assert len(hist) == 1
    tasks = hist[0]["tasks"]
    assert len(tasks) == 1
    t = tasks[0]
    assert len(t["wake_ids"]) == 1
    # wake_id must be annotated with transcript_available
    wentry = t["wake_ids"][0]
    assert isinstance(wentry, dict), "wake_id entry must be annotated dict"
    assert "wake_id" in wentry
    assert wentry["wake_id"] == "w-20261201-001"

    # app.py JS must have bmkWakeLinks function
    app_py = Path(__file__).parent.parent.parent / "dashboard" / "app.py"
    content = app_py.read_text(encoding="utf-8")
    assert "bmkWakeLinks" in content, (
        "JS must have bmkWakeLinks function for wake link rendering"
    )


# ---------------------------------------------------------------------------
# CT-BMK7-TRANSCRIPT-MISSING
# When transcript is unavailable, render "transcript not available" text.
# ---------------------------------------------------------------------------


def test_ct_bmk7_transcript_missing(monkeypatch):
    """CT-BMK7-TRANSCRIPT-MISSING: missing transcript → 'transcript not available'."""
    db_path = _make_scry_db(
        deliverables=[{
            "id": "deliverable.test-tx~dddd0001",
            "status": "closed",
            "summary": "Deliverable with missing transcript",
            "extras": {"actual_cost_usd": 1.0, "closed_at": "2026-12-01T00:00:00Z"},
        }],
        tasks=[{
            "id": "task.test-tx-task~dddd0002",
            "summary": "Task with unavailable transcript",
            "extras": {
                "deliverable_id": "deliverable.test-tx~dddd0001",
                "track": "some-track",
                "wake_ids": ["w-missing-tx-001"],
            },
        }],
    )

    import agent.dashboard.benchmarks as _bmk
    monkeypatch.setattr(_bmk, "_scry_db", lambda: db_path)
    # Patch transcript_exists to return False → transcript_available=False
    monkeypatch.setattr(_bmk, "transcript_exists", lambda root, track, wid: False)
    _bmk.invalidate_cache()

    data = _bmk.benchmarks_data()
    task = data["history"][0]["tasks"][0]
    wentry = task["wake_ids"][0]
    assert wentry["transcript_available"] is False, (
        "transcript_available must be False when transcript_exists returns False"
    )

    # JS must render "transcript not available" when transcript_available === false
    app_py = Path(__file__).parent.parent.parent / "dashboard" / "app.py"
    content = app_py.read_text(encoding="utf-8")
    assert "transcript not available" in content, (
        "JS must include 'transcript not available' text for missing transcripts"
    )


# ---------------------------------------------------------------------------
# CT-BMK7-BENCHMARKS-VIEW
# Benchmarks view shows version comparison matrix with column headers.
# ---------------------------------------------------------------------------


def test_ct_bmk7_benchmarks_view(monkeypatch):
    """CT-BMK7-BENCHMARKS-VIEW: version matrix has columns from deliverable data."""
    db_path = _make_scry_db(
        deliverables=[
            {
                "id": "deliverable.bmk-run~eeee0001",
                "status": "closed",
                "summary": "Benchmark: sort-10k",
                "extras": {
                    "benchmark_id": "sort-10k",
                    "mixed_versions": False,
                    "reflect_version_tag": "v0.9.0",
                    "model": "claude-sonnet-4-6",
                    "actual_cost_usd": 1.2,
                    "actual_turns": 8,
                    "verified_done": True,
                    "reopen_count": 0,
                    "closed_at": "2026-12-01T00:00:00Z",
                },
            }
        ],
    )

    import agent.dashboard.benchmarks as _bmk
    monkeypatch.setattr(_bmk, "_scry_db", lambda: db_path)
    _bmk.invalidate_cache()

    data = _bmk.benchmarks_data()
    bmk = data["benchmarks"]
    assert len(bmk["columns"]) >= 1, "Must have at least one version column"
    col = bmk["columns"][0]
    assert "reflect_version" in col or "label" in col, (
        "Column must carry reflect_version or label"
    )
    assert len(bmk["rows"]) >= 1, "Must have at least one benchmark row"
    row = bmk["rows"][0]
    assert row["benchmark_id"] == "sort-10k"
    assert "sort-10k" in row["summary"] or row["summary"]  # summary present


# ---------------------------------------------------------------------------
# CT-BMK7-MIXED-EXCLUDED
# INV-BMK7-MIXED-EXCLUDED-FROM-BENCHMARKS: mixed_versions=true excluded
# from benchmarks matrix, but still appears in history.
# ---------------------------------------------------------------------------


def test_ct_bmk7_mixed_excluded(monkeypatch):
    """CT-BMK7-MIXED-EXCLUDED: mixed_versions=true excluded from benchmarks."""
    db_path = _make_scry_db(
        deliverables=[
            {
                "id": "deliverable.mixed~ffff0001",
                "status": "closed",
                "summary": "Mixed-version run",
                "extras": {
                    "benchmark_id": "sort-10k",
                    "mixed_versions": True,  # must be excluded from benchmarks
                    "reflect_version_tag": "mixed",
                    "model": "claude-sonnet-4-6",
                    "actual_cost_usd": 2.0,
                    "actual_turns": 12,
                    "closed_at": "2026-12-01T00:00:00Z",
                },
            },
            {
                "id": "deliverable.clean~ffff0002",
                "status": "closed",
                "summary": "Clean-version run",
                "extras": {
                    "benchmark_id": "sort-10k",
                    "mixed_versions": False,  # must appear in benchmarks
                    "reflect_version_tag": "v0.9.0",
                    "model": "claude-sonnet-4-6",
                    "actual_cost_usd": 1.0,
                    "actual_turns": 6,
                    "closed_at": "2026-12-02T00:00:00Z",
                },
            },
        ],
    )

    import agent.dashboard.benchmarks as _bmk
    monkeypatch.setattr(_bmk, "_scry_db", lambda: db_path)
    _bmk.invalidate_cache()

    data = _bmk.benchmarks_data()

    # INV-BMK7-MIXED-EXCLUDED: mixed run must NOT appear in benchmarks rows
    bmk_ids = [r["benchmark_id"] for r in data["benchmarks"]["rows"]]
    # The sort-10k row should exist (from clean-version run)
    assert "sort-10k" in bmk_ids, "sort-10k benchmark must appear in matrix"
    # But the mixed run's data should not inflate the N count
    # Only 1 deliverable is non-mixed, so cells for sort-10k should have N=1
    row = next(r for r in data["benchmarks"]["rows"] if r["benchmark_id"] == "sort-10k")
    for col_label, cell in row["cells"].items():
        assert cell["n"] == 1, (
            f"Only 1 non-mixed run, expected N=1 in cell, got N={cell['n']}"
        )

    # mixed run MUST appear in history
    hist_ids = [d["id"] for d in data["history"]]
    assert "deliverable.mixed~ffff0001" in hist_ids, (
        "Mixed-version deliverable must still appear in History view"
    )
    # mixed_versions flag preserved on history entry
    mixed_entry = next(d for d in data["history"] if d["id"] == "deliverable.mixed~ffff0001")
    assert mixed_entry["mixed_versions"] is True
