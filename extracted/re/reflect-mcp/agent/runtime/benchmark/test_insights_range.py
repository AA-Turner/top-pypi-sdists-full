"""Tests for insights range-to-resolution selection.

Covers _pick_table and _build_where for all supported range keys,
including the new range-scale widget ranges (3h, all-time, this-month,
last-month, custom).
"""
import time
import pytest
from agent.dashboard.insights import (
    VALID_RANGES,
    DEFAULT_RANGE,
    _pick_table,
    _build_where,
)


# ── _pick_table ──────────────────────────────────────────────────────────────

class TestPickTable:
    """Range-to-resolution mapping."""

    def test_1h_uses_proc_samples(self):
        assert _pick_table("1h") == "proc_samples"

    def test_3h_uses_proc_samples(self):
        assert _pick_table("3h") == "proc_samples"

    def test_24h_uses_proc_samples(self):
        assert _pick_table("24h") == "proc_samples"

    def test_7d_uses_proc_samples_minute(self):
        assert _pick_table("7d") == "proc_samples_minute"

    def test_30d_uses_proc_samples_minute(self):
        assert _pick_table("30d") == "proc_samples_minute"

    def test_this_month_uses_proc_samples_minute(self):
        assert _pick_table("this-month") == "proc_samples_minute"

    def test_last_month_uses_proc_samples_minute(self):
        assert _pick_table("last-month") == "proc_samples_minute"

    def test_all_time_uses_proc_samples_hour(self):
        assert _pick_table("all-time") == "proc_samples_hour"

    def test_custom_1_day_uses_proc_samples(self):
        # Today in UTC-7: the 10-second table holds it.
        day = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 7 * 3600))
        assert _pick_table("custom", day, day) == "proc_samples"

    def test_custom_1_day_older_than_24h_uses_proc_samples_minute(self):
        # The 10-second table holds the newest 24 hours only.
        assert _pick_table("custom", "2020-12-01", "2020-12-01") == "proc_samples_minute"

    def test_custom_7_days_uses_proc_samples_minute(self):
        assert _pick_table("custom", "2026-12-01", "2026-12-07") == "proc_samples_minute"

    def test_custom_60_days_uses_proc_samples_hour(self):
        # 60 days > 30-day boundary → hour averages
        assert _pick_table("custom", "2026-10-01", "2026-11-30") == "proc_samples_hour"

    def test_custom_long_uses_proc_samples_hour(self):
        assert _pick_table("custom", "2026-01-01", "2026-12-31") == "proc_samples_hour"

    def test_custom_no_dates_falls_back_to_hour(self):
        assert _pick_table("custom") == "proc_samples_hour"


# ── _build_where ─────────────────────────────────────────────────────────────

class TestBuildWhere:
    """WHERE clause + params correctness."""

    def _now(self):
        return int(time.time())

    def test_1h_lookback(self):
        where, params = _build_where("1h")
        assert where == "ts >= ?"
        assert len(params) == 1
        # cutoff should be ~3600s ago
        assert abs(self._now() - params[0] - 3600) < 5

    def test_3h_lookback(self):
        where, params = _build_where("3h")
        assert where == "ts >= ?"
        assert len(params) == 1
        assert abs(self._now() - params[0] - 3 * 3600) < 5

    def test_24h_lookback(self):
        where, params = _build_where("24h")
        assert where == "ts >= ?"
        assert abs(self._now() - params[0] - 86400) < 5

    def test_7d_lookback(self):
        where, params = _build_where("7d")
        assert where == "ts >= ?"
        assert abs(self._now() - params[0] - 7 * 86400) < 5

    def test_30d_lookback(self):
        where, params = _build_where("30d")
        assert where == "ts >= ?"
        assert abs(self._now() - params[0] - 30 * 86400) < 5

    def test_all_time_no_filter(self):
        where, params = _build_where("all-time")
        assert where == "1=1"
        assert params == []

    def test_this_month_returns_single_cutoff(self):
        where, params = _build_where("this-month")
        assert where == "ts >= ?"
        assert len(params) == 1
        # cutoff should be in the past
        assert params[0] < self._now()

    def test_last_month_returns_range(self):
        where, params = _build_where("last-month")
        assert "ts >= ?" in where
        assert "ts < ?" in where
        assert len(params) == 2
        assert params[0] < params[1]

    def test_custom_valid_dates(self):
        where, params = _build_where("custom", "2026-12-01", "2026-12-07")
        assert "ts >= ?" in where
        assert "ts <=" in where
        assert len(params) == 2
        assert params[0] < params[1]

    def test_custom_missing_dates_falls_through(self):
        # custom with no dates → falls through to all-time (1=1)
        where, params = _build_where("custom", None, None)
        assert where == "1=1"
        assert params == []

    def test_custom_partial_dates_falls_through(self):
        where, params = _build_where("custom", "2026-12-01", None)
        assert where == "1=1"


# ── VALID_RANGES and DEFAULT_RANGE ────────────────────────────────────────────

class TestValidRanges:
    """The module's public constants."""

    def test_all_range_scale_stops_present(self):
        # Must include every stop from analytics range-scale.js
        for key in ("1h", "3h", "24h", "7d", "30d", "all-time",
                    "this-month", "last-month", "custom"):
            assert key in VALID_RANGES, f"missing: {key}"

    def test_default_range_is_valid(self):
        assert DEFAULT_RANGE in VALID_RANGES

    def test_6h_not_valid(self):
        # 6h was the old default; must be absent since there is no scale stop for it
        assert "6h" not in VALID_RANGES
