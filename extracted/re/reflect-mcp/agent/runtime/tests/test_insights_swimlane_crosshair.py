# @scry.entry
# id: code.test-insights-swimlane-crosshair~281e9fb0
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:dashboard"
#   - "dashboard"
#   - "topic:insights"
#   - "insights"
#   - "swimlane"
#   - "crosshair"
#   - "topic:tests"
#   - "tests"
#   - "scope:reflect-mcp"
#   - "reflect-mcp"
# summary: >
#   Tests for swimlane.js crosshair logic: findNearestIdx (nearest bucket
#   picker) and formatTs (the browser's local time, tested with
#   TZ=America/Phoenix).
#   Runs the pure JS functions via node. Also covers Python-side helpers
#   used by the insights page. Also: swimlane crosshair test, findNearestIdx,
#   formatTs, insights crosshair, UTC-7 Phoenix timestamp.
# rationale: >
#   Without these tests the nearest-bucket and date-format logic can silently
#   regress. The popover shows exact date/time — wrong formatting is
#   user-visible and hard to notice without an automated check.
# applies: >
#   adding crosshair to swimlane chart, changing date format in popover,
#   changing nearest-index logic in swimlane.js
# seeded_questions:
#   - "test swimlane crosshair findNearestIdx"
#   - "test swimlane formatTs Phoenix UTC-7"
#   - "swimlane.js crosshair test"
# @scry.entry.end
"""
Tests for swimlane crosshair pure functions (findNearestIdx, formatTs).

Runs the functions directly via node — no browser needed.

Run: cd /mnt/ext/reflection && uv run pytest agent/runtime/tests/test_insights_swimlane_crosshair.py -v
"""
from __future__ import annotations

import json
import os
import subprocess
import textwrap
from pathlib import Path

import pytest

_JS_PATH = (
    Path(__file__).resolve().parents[3]
    / "agent/dashboard/static/insights/swimlane.js"
)

# ---------------------------------------------------------------------------
# Node runner
# ---------------------------------------------------------------------------

def _node_eval(setup: str, expr: str) -> object:
    """Run JS in node: inject setup, return JSON.stringify(expr) result."""
    script = textwrap.dedent(f"""
        // Minimal browser stubs
        var window = {{addEventListener: function(){{}}, __slCrosshair: null}};
        var document = {{
            getElementById: function(){{return null;}},
            querySelectorAll: function(){{return [];}},
            addEventListener: function(){{}}
        }};

        // Stub __insightsData so the IIFE doesn't bail out early
        window.__insightsData = {{
            ts: [1734300000, 1734300010, 1734300020, 1734300030, 1734300040],
            cpu_pct: [10, 20, 30, 40, 50],
            load1: [0.5, 0.6, 0.7, 0.8, 0.9],
            load5: [0.4, 0.5, 0.6, 0.7, 0.8],
            load15: [0.3, 0.4, 0.5, 0.6, 0.7],
            mem_used_pct: [60, 61, 62, 63, 64],
            mem_cache_pct: [10, 10, 10, 10, 10],
            swap_used_pct: [0, 0, 0, 0, 0],
            disk_root_pct: [45, 45, 45, 45, 45],
            disk_mnt_pct: [20, 20, 20, 20, 20],
            disk_reads_kb: [100, 110, 120, 130, 140],
            disk_writes_kb: [50, 55, 60, 65, 70],
            net_rx_kb: [200, 210, 220, 230, 240],
            net_tx_kb: [100, 105, 110, 115, 120],
            latest: {{}},
            wakes: [],
            range_key: "6h",
            error: null,
        }};

        {setup}

        // Load the swimlane module (overwrites window.__slCrosshair)
        {_JS_PATH.read_text()}

        // Evaluate and print the result as JSON
        process.stdout.write(JSON.stringify({expr}) + '\\n');
    """)
    result = subprocess.run(
        ["node", "-e", script],
        capture_output=True,
        text=True,
        timeout=10,
        # formatTs writes the browser's local time.
        env={**os.environ, "TZ": "America/Phoenix"},
    )
    if result.returncode != 0:
        raise RuntimeError(f"node failed: {result.stderr}")
    return json.loads(result.stdout.strip())


# ---------------------------------------------------------------------------
# findNearestIdx
# ---------------------------------------------------------------------------

class TestFindNearestIdx:
    """Tests for findNearestIdx(xFraction, n)."""

    def _call(self, x_frac: float, n: int) -> int:
        return _node_eval("", f"window.__slCrosshair.findNearestIdx({x_frac}, {n})")

    def test_left_edge(self):
        assert self._call(0.0, 5) == 0

    def test_right_edge(self):
        assert self._call(1.0, 5) == 4

    def test_midpoint(self):
        # 0.5 × (5-1) = 2.0 → index 2
        assert self._call(0.5, 5) == 2

    def test_rounds_down(self):
        # 0.3 × 4 = 1.2 → rounds to 1
        assert self._call(0.3, 5) == 1

    def test_rounds_up(self):
        # 0.4 × 4 = 1.6 → rounds to 2
        assert self._call(0.4, 5) == 2

    def test_single_sample(self):
        assert self._call(0.0, 1) == 0
        assert self._call(1.0, 1) == 0
        assert self._call(0.5, 1) == 0

    def test_clamp_below_zero(self):
        assert self._call(-0.5, 5) == 0

    def test_clamp_above_one(self):
        assert self._call(1.5, 5) == 4

    def test_two_samples(self):
        assert self._call(0.0, 2) == 0
        assert self._call(0.49, 2) == 0
        assert self._call(0.5, 2) == 1
        assert self._call(1.0, 2) == 1

    def test_many_samples(self):
        # 0.75 × 99 = 74.25 → 74
        assert self._call(0.75, 100) == 74 or self._call(0.75, 100) == 75


# ---------------------------------------------------------------------------
# formatTs
# ---------------------------------------------------------------------------

class TestFormatTs:
    """Tests for formatTs(ts, rangeKey)."""

    def _call(self, ts: int, range_key: str) -> str:
        return _node_eval("", f"window.__slCrosshair.formatTs({ts}, '{range_key}')")

    def test_6h_includes_seconds(self):
        # 2026-12-15T18:00:00Z = 1797357600; Phoenix (UTC-7) = 11:00:00
        ts = 1797357600
        result = self._call(ts, "6h")
        # Should include seconds: "Dec 15, 11:00:00"
        parts = result.split(":")
        assert len(parts) == 3, f"expected HH:MM:SS, got {result!r}"

    def test_1h_includes_seconds(self):
        ts = 1797357600
        result = self._call(ts, "1h")
        parts = result.split(":")
        assert len(parts) == 3

    def test_24h_includes_seconds(self):
        ts = 1797357600
        result = self._call(ts, "24h")
        parts = result.split(":")
        assert len(parts) == 3

    def test_7d_minute_only(self):
        ts = 1797357600
        result = self._call(ts, "7d")
        # Should NOT include seconds: "Dec 15, HH:MM"
        parts = result.split(":")
        assert len(parts) == 2, f"expected HH:MM, got {result!r}"

    def test_30d_minute_only(self):
        ts = 1797357600
        result = self._call(ts, "30d")
        parts = result.split(":")
        assert len(parts) == 2

    def test_phoenix_offset(self):
        # 2026-12-15T07:00:00Z = 1797318000; Phoenix UTC-7 = Dec 15, 00:00:00
        ts = 1797318000
        result = self._call(ts, "6h")
        assert "00:00:00" in result, f"expected midnight Phoenix, got {result!r}"
        assert "Dec 15" in result, f"expected Dec 15, got {result!r}"

    def test_month_name(self):
        # 2026-01-01T08:00:00Z = 1767254400; Phoenix = 2026-01-01T01:00:00
        ts = 1767254400
        result = self._call(ts, "6h")
        assert result.startswith("Jan"), f"expected Jan, got {result!r}"

    def test_hour_padding(self):
        # Phoenix 09:05:03 hour should be "09", not "9"
        # 2026-06-15T16:05:03Z = 1781539503; Phoenix = 09:05:03
        ts = 1781539503
        result = self._call(ts, "6h")
        # Find HH:MM:SS portion
        time_part = result.split(", ")[-1]
        hh = time_part.split(":")[0]
        assert len(hh) == 2, f"expected 2-digit hour, got {hh!r} in {result!r}"
