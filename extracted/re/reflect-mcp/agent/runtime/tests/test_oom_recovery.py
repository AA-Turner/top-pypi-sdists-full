# @scry.entry
# id: code.test-oom-recovery~7882292d
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:runtime", "runtime", "topic:dispatch", "dispatch",
#        "topic:oom-recovery", "oom-recovery", "topic:crash-backoff", "crash-backoff",
#        "topic:multi-instance", "multi-instance", "topic:tests", "tests", "pytest"]
# summary: >
#   Tests for OOM/crash recovery in dispatch.py: crash backoff after stale
#   lock detection (_is_instance_in_crash_backoff) and dead-instance work
#   recovery (_recover_dead_instance_work). Guards the 2026-12-07 fixes
#   where SIGKILL-killed instances left stale locks causing OOM loops and
#   stranded followups/inbox messages were lost. Also: stale lock backoff,
#   crash-backoff.timestamp, dead instance recovery, stranded followup,
#   orphaned inbox, OOM kill loop, _is_instance_busy.
# rationale: >
#   Without this, the OOM backoff and dead-instance recovery bugs can silently
#   regress. Each change to dispatch.py's crash-recovery path can verify the
#   invariants.
# applies: >
#   changing dispatch.py crash/OOM handling, debugging OOM loops,
#   testing stale lock detection, reviewing crash backoff policy
# seeded_questions:
#   - "OOM kill loop dispatch test"
#   - "stale lock crash backoff test"
#   - "_recover_dead_instance_work test"
#   - "stranded followup after OOM kill"
# @scry.entry.end

"""Tests for OOM/crash recovery in dispatch.py:
- _is_instance_in_crash_backoff: backoff after stale lock detected
- _recover_dead_instance_work: stranded followups + inbox moved to track root
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import pytest


# ---------------------------------------------------------------------------
# Helpers (mirror test_inbox_routing.py)
# ---------------------------------------------------------------------------

def _make_track(tmp_path: Path, max_instances: int = 4) -> Path:
    track = tmp_path / "test-track"
    track.mkdir()
    (track / ".instances").mkdir()
    return track


# ---------------------------------------------------------------------------
# _is_instance_in_crash_backoff
# ---------------------------------------------------------------------------

class TestCrashBackoff:
    def test_no_backoff_file_means_not_in_backoff(self, tmp_path: Path):
        from agent.runtime.dispatch import _is_instance_in_crash_backoff
        track = _make_track(tmp_path)
        assert not _is_instance_in_crash_backoff(track, 0)
        assert not _is_instance_in_crash_backoff(track, 1)

    def test_fresh_backoff_file_blocks_instance(self, tmp_path: Path):
        from agent.runtime.dispatch import _is_instance_in_crash_backoff
        track = _make_track(tmp_path)
        marker = track / ".crash-backoff.timestamp"
        marker.write_text(str(int(time.time())))
        assert _is_instance_in_crash_backoff(track, 0)

    def test_instance1_backoff_in_instance_dir(self, tmp_path: Path):
        from agent.runtime.dispatch import _is_instance_in_crash_backoff
        track = _make_track(tmp_path)
        inst1 = track / ".instances" / "1"
        inst1.mkdir(parents=True, exist_ok=True)
        marker = inst1 / ".crash-backoff.timestamp"
        marker.write_text(str(int(time.time())))
        assert _is_instance_in_crash_backoff(track, 1)
        # n=0 is not in backoff
        assert not _is_instance_in_crash_backoff(track, 0)

    def test_expired_backoff_clears_and_unblocks(self, tmp_path: Path):
        from agent.runtime.dispatch import _is_instance_in_crash_backoff, _CRASH_BACKOFF_SECS
        track = _make_track(tmp_path)
        marker = track / ".crash-backoff.timestamp"
        # Write a timestamp from the past
        past = int(time.time()) - _CRASH_BACKOFF_SECS - 10
        marker.write_text(str(past))
        result = _is_instance_in_crash_backoff(track, 0)
        assert not result
        # Sentinel should be cleared
        assert not marker.exists()

    def test_stale_lock_writes_backoff_and_removes_lock(self, tmp_path: Path):
        from agent.runtime.dispatch import _is_instance_busy
        track = _make_track(tmp_path)
        lock = track / "wake.lock"
        lock.write_text("99999999")  # dead PID
        result = _is_instance_busy(track, 0)
        assert not result
        assert not lock.exists()
        backoff = track / ".crash-backoff.timestamp"
        assert backoff.exists()


# ---------------------------------------------------------------------------
# _recover_dead_instance_work
# ---------------------------------------------------------------------------

class TestRecoverDeadInstanceWork:
    def test_no_instance_dir_returns_zero(self, tmp_path: Path):
        from agent.runtime.dispatch import _recover_dead_instance_work
        track = _make_track(tmp_path)
        assert _recover_dead_instance_work(track, 1) == 0

    def test_empty_instance_returns_zero(self, tmp_path: Path):
        from agent.runtime.dispatch import _recover_dead_instance_work
        track = _make_track(tmp_path)
        (track / ".instances" / "1").mkdir(parents=True)
        assert _recover_dead_instance_work(track, 1) == 0

    def test_recovers_open_followup(self, tmp_path: Path):
        from agent.runtime.dispatch import _recover_dead_instance_work
        track = _make_track(tmp_path)
        fup_dir = track / ".instances" / "1" / "followup"
        fup_dir.mkdir(parents=True)
        (fup_dir / "2026-12-07T10-00-00Z-directive.md").write_text("# FUP\nwork")
        count = _recover_dead_instance_work(track, 1)
        assert count == 1
        assert (track / "followup" / "2026-12-07T10-00-00Z-directive.md").exists()

    def test_does_not_duplicate_already_recovered(self, tmp_path: Path):
        from agent.runtime.dispatch import _recover_dead_instance_work
        track = _make_track(tmp_path)
        fup_dir = track / ".instances" / "1" / "followup"
        fup_dir.mkdir(parents=True)
        name = "2026-12-07T10-00-00Z-directive.md"
        (fup_dir / name).write_text("# FUP\nwork")
        track_fup = track / "followup"
        track_fup.mkdir(parents=True)
        # Pre-existing at track level — should be skipped
        (track_fup / name).write_text("already-recovered")
        count = _recover_dead_instance_work(track, 1)
        assert count == 0

    def test_recovers_unconsumed_inbox_message(self, tmp_path: Path):
        from agent.runtime.dispatch import _recover_dead_instance_work
        track = _make_track(tmp_path)
        inbox = track / ".instances" / "1" / "inbox"
        inbox.mkdir(parents=True)
        (inbox / "2026-12-07T10-00-00Z-directive.md").write_text("---\nmsg\n---")
        count = _recover_dead_instance_work(track, 1)
        assert count == 1
        assert (track / "inbox" / "2026-12-07T10-00-00Z-directive.md").exists()

    def test_does_not_recover_consumed_message(self, tmp_path: Path):
        from agent.runtime.dispatch import _recover_dead_instance_work
        track = _make_track(tmp_path)
        inbox = track / ".instances" / "1" / "inbox"
        consumed = inbox / ".consumed"
        consumed.mkdir(parents=True)
        # Message is in .consumed — not unconsumed
        (consumed / "2026-12-07T10-00-00Z-old.md").write_text("archived")
        count = _recover_dead_instance_work(track, 1)
        assert count == 0

    def test_n_equals_zero_returns_zero(self, tmp_path: Path):
        from agent.runtime.dispatch import _recover_dead_instance_work
        track = _make_track(tmp_path)
        assert _recover_dead_instance_work(track, 0) == 0
