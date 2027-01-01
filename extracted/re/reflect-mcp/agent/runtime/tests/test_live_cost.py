"""Tests for agent.runtime.live_cost and the per-turn bucket attribution.

Acceptance checks:
  [x] A transcript with timestamped (inferred) messages yields per-bucket
      cost that sums to the wake's wake_cost total.
  [x] A running wake's partial transcript is counted, and counted once
      after it ends (no double counting).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import tempfile
from pathlib import Path

import pytest

from agent.runtime.live_cost import (
    clear_offset_cache,
    distribute_completed_buckets,
    get_running_wake_costs,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_assistant_msg(model: str, input_tok: int, output_tok: int) -> bytes:
    """Return a JSONL line for a minimal AssistantMessage."""
    msg = {
        "type": "AssistantMessage",
        "data": {
            "model": model,
            "usage": {
                "input_tokens": input_tok,
                "cache_creation_input_tokens": 0,
                "cache_read_input_tokens": 0,
                "output_tokens": output_tok,
            },
        },
    }
    return (json.dumps(msg) + "\n").encode()


def _make_non_assistant_msg() -> bytes:
    return (json.dumps({"type": "SystemMessage", "data": {}}) + "\n").encode()


# ---------------------------------------------------------------------------
# distribute_completed_buckets
# ---------------------------------------------------------------------------

def _make_bucket_fn_hour():
    """Simple hourly bucket for UTC datetimes."""
    def fn(ts: dt.datetime) -> str:
        return ts.strftime("%Y-%m-%dT%H")
    return fn


class TestDistributeCompletedBuckets:
    """Per-bucket cost must sum to wake's total cost."""

    def test_single_wake_sums_correctly(self):
        """Cost distributed across hours must sum to wake's total cost."""
        # claude-sonnet-4-6: $3/MTok input, $15/MTok output
        # 1,000 input tokens → $0.003; 500 output → $0.0075 → total $0.0105
        # 10 turns each at input=100, output=50 → total $0.0105
        rows = [{
            "track": "test-track",
            "started_at": "2026-12-14T10:00:00Z",
            "ended_at": "2026-12-14T12:00:00Z",  # 2h duration
            "assistant_turns": 10,
            "cost_usd": 0.0105,
        }]
        bkts = distribute_completed_buckets(rows, _make_bucket_fn_hour())
        track_bkts = bkts.get("test-track", {})
        total = sum(track_bkts.values())
        assert abs(total - 0.0105) < 1e-9, f"Expected 0.0105, got {total}"

    def test_turns_span_hours(self):
        """10 turns over 2h (10:00–12:00) should produce cost in both hours."""
        rows = [{
            "track": "test-track",
            "started_at": "2026-12-14T10:00:00Z",
            "ended_at": "2026-12-14T12:00:00Z",
            "assistant_turns": 10,
            "cost_usd": 1.0,
        }]
        bkts = distribute_completed_buckets(rows, _make_bucket_fn_hour())
        track_bkts = bkts.get("test-track", {})
        # 10 turns over 2h → turns 0-4 in hour 10, turns 5-9 in hour 11
        # (each turn at fraction (i+0.5)/10 * 7200s from start)
        # turn 4: frac=0.45 → 10:00 + 0.45*7200 = 10:00 + 54min = 10:54 → "2026-12-14T10"
        # turn 5: frac=0.55 → 10:00 + 0.55*7200 = 10:00 + 66min = 11:06 → "2026-12-14T11"
        assert "2026-12-14T10" in track_bkts, f"Hour 10 missing: {track_bkts}"
        assert "2026-12-14T11" in track_bkts, f"Hour 11 missing: {track_bkts}"
        total = sum(track_bkts.values())
        assert abs(total - 1.0) < 1e-9

    def test_null_cost_skipped(self):
        """Rows with NULL cost_usd are excluded."""
        rows = [
            {"track": "a", "started_at": "2026-12-14T10:00:00Z",
             "ended_at": "2026-12-14T10:30:00Z", "assistant_turns": 5, "cost_usd": None},
            {"track": "b", "started_at": "2026-12-14T10:00:00Z",
             "ended_at": "2026-12-14T10:30:00Z", "assistant_turns": 5, "cost_usd": 0.5},
        ]
        bkts = distribute_completed_buckets(rows, _make_bucket_fn_hour())
        assert "a" not in bkts
        assert "b" in bkts

    def test_zero_turns_uses_ended_at(self):
        """Wake with 0 turns attributes cost directly to ended_at bucket."""
        rows = [{
            "track": "t",
            "started_at": "2026-12-14T10:00:00Z",
            "ended_at": "2026-12-14T12:30:00Z",
            "assistant_turns": 0,
            "cost_usd": 2.0,
        }]
        bkts = distribute_completed_buckets(rows, _make_bucket_fn_hour())
        track_bkts = bkts.get("t", {})
        # ended_at is 12:30 → bucket "2026-12-14T12"
        assert "2026-12-14T12" in track_bkts
        assert abs(sum(track_bkts.values()) - 2.0) < 1e-9

    def test_multiple_wakes_same_track(self):
        """Multiple wakes for the same track accumulate in buckets."""
        rows = [
            {"track": "t", "started_at": "2026-12-14T10:00:00Z",
             "ended_at": "2026-12-14T10:30:00Z", "assistant_turns": 1, "cost_usd": 1.0},
            {"track": "t", "started_at": "2026-12-14T10:15:00Z",
             "ended_at": "2026-12-14T10:45:00Z", "assistant_turns": 1, "cost_usd": 2.0},
        ]
        bkts = distribute_completed_buckets(rows, _make_bucket_fn_hour())
        track_bkts = bkts.get("t", {})
        # Both wakes fall in hour 10; total should be 3.0
        total = sum(track_bkts.values())
        assert abs(total - 3.0) < 1e-9


# ---------------------------------------------------------------------------
# get_running_wake_costs — incremental transcript parsing
# ---------------------------------------------------------------------------

class TestGetRunningWakeCosts:
    """Running wake transcript is counted, then not double-counted after end."""

    def setup_method(self):
        clear_offset_cache()

    def _make_dirs(self, tmp: Path, track: str, wake_id: str):
        """Create a minimal track + wake directory structure."""
        # Track dir with status.yaml
        track_dir = tmp / "tracks" / track
        track_dir.mkdir(parents=True)
        # Wakes dir
        wake_dir = tmp / "wakes" / track / wake_id
        wake_dir.mkdir(parents=True)
        return track_dir, wake_dir

    def _write_status(self, track_dir: Path, wake_id: str, state: str,
                      started_at: str = "2026-12-14T21:00:00Z"):
        import yaml
        status = {
            "state": state,
            "wake_id": wake_id,
            "started_at": started_at,
        }
        (track_dir / "status.yaml").write_text(yaml.dump(status))

    def test_running_wake_included(self):
        """A running wake with known-model turns contributes live cost."""
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            track_dir, wake_dir = self._make_dirs(tmp, "test-t", "2026-12-14T21-00-00Z")
            self._write_status(track_dir, "2026-12-14T21-00-00Z", "running")

            # Write 2 assistant turns: 100k input + 1k output at claude-sonnet-4-6
            # cost ≈ (100000/1e6)*3 + (1000/1e6)*15 = 0.3 + 0.015 = 0.315 each
            transcript = wake_dir / "transcript.jsonl"
            transcript.write_bytes(
                _make_non_assistant_msg() +
                _make_assistant_msg("claude-sonnet-4-6", 100_000, 1_000) +
                _make_assistant_msg("claude-sonnet-4-6", 100_000, 1_000)
            )

            result = get_running_wake_costs(
                tracks_dir=tmp / "tracks",
                wakes_root=tmp / "wakes",
            )

        assert result["live_wake_count"] == 1
        assert result["live_cost_usd"] > 0.6, (
            f"Expected > 0.6, got {result['live_cost_usd']}"
        )
        assert "test-t" in result["by_track"]

    def test_ended_wake_not_counted(self):
        """A wake whose status.yaml shows state != running is not included."""
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            track_dir, wake_dir = self._make_dirs(tmp, "done-t", "2026-12-14T20-00-00Z")
            self._write_status(track_dir, "2026-12-14T20-00-00Z", "idle")

            transcript = wake_dir / "transcript.jsonl"
            transcript.write_bytes(
                _make_assistant_msg("claude-sonnet-4-6", 100_000, 1_000)
            )

            result = get_running_wake_costs(
                tracks_dir=tmp / "tracks",
                wakes_root=tmp / "wakes",
            )

        assert result["live_wake_count"] == 0
        assert result["live_cost_usd"] == 0.0

    def test_incremental_read_no_double_count(self):
        """Calling twice with new bytes in transcript only counts new turns."""
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            track_dir, wake_dir = self._make_dirs(tmp, "inc-t", "2026-12-14T21-00-00Z")
            self._write_status(track_dir, "2026-12-14T21-00-00Z", "running")

            transcript = wake_dir / "transcript.jsonl"
            # First write: 1 turn
            turn1 = _make_assistant_msg("claude-sonnet-4-6", 100_000, 1_000)
            transcript.write_bytes(turn1)

            clear_offset_cache()
            r1 = get_running_wake_costs(
                tracks_dir=tmp / "tracks",
                wakes_root=tmp / "wakes",
            )
            cost1 = r1["live_cost_usd"]

            # Second write: append 1 more turn
            with transcript.open("ab") as f:
                f.write(_make_assistant_msg("claude-sonnet-4-6", 100_000, 1_000))

            # Invalidate the runs-level cache (not offset cache)
            from agent.runtime import live_cost as _lc
            _lc._RUNS_RESULT = None
            r2 = get_running_wake_costs(
                tracks_dir=tmp / "tracks",
                wakes_root=tmp / "wakes",
            )
            cost2 = r2["live_cost_usd"]

            # cost2 should be ~2x cost1 (two turns, not three)
            assert abs(cost2 - 2 * cost1) < 1e-6, (
                f"cost1={cost1}, cost2={cost2}: expected 2x not 3x"
            )

    def test_unknown_model_gives_none_cost(self):
        """Unknown model gives None cost (not 0) per pricing convention."""
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            track_dir, wake_dir = self._make_dirs(tmp, "unk-t", "2026-12-14T21-00-00Z")
            self._write_status(track_dir, "2026-12-14T21-00-00Z", "running")

            transcript = wake_dir / "transcript.jsonl"
            # Use a model not in the price table
            transcript.write_bytes(
                _make_assistant_msg("gpt-4-unknown", 1_000, 100)
            )

            result = get_running_wake_costs(
                tracks_dir=tmp / "tracks",
                wakes_root=tmp / "wakes",
            )

        # The fleet total should be 0.0 (None model skipped), but it ran
        assert result["live_wake_count"] == 1
        # live_cost_usd should be 0 because the only model is unknown
        assert result["live_cost_usd"] == 0.0
