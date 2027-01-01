# @scry.entry
# id: code.test-dormant-cadence-backoff~65d04097
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:dormant-cadence-backoff"
#   - "dormant-cadence-backoff"
#   - "topic:cadence-backoff"
#   - "cadence-backoff"
#   - "topic:tests"
#   - "tests"
#   - "scope:substrate"
#   - "substrate"
#   - "CB"
#   - "spec.dormant-cadence-backoff"
#   - "conformance-tests"
#   - "CT-1"
#   - "CT-2"
#   - "CT-3"
#   - "CT-4"
#   - "CT-5"
#   - "CT-6"
#   - "CT-7"
#   - "CT-8"
#   - "CT-9"
#   - "CT-10"
#   - "CT-12"
# summary: >
#   Conformance tests for spec.dormant-cadence-backoff~9c9e41e7 (S3 CB).
#   Covers CT-1 through CT-10 and CT-12 (unit-testable). Tests:
#   CT-1 (first dormant grace blocks backoff), CT-2 (post-grace exponential
#   backoff), CT-3 (substantive wake resets counter), CT-4 (inbox-arrival
#   reset FR4.1), CT-5 (followup-mutation reset FR4.2), CT-6 (.consumed/
#   vs .completed/ asymmetry), CT-7 (P9 backlog override wins FR7),
#   CT-8 (explicit sleep wins FR8), CT-9 (pause sentinel wins FR8),
#   CT-10 (counter-write failure → default cadence liveness),
#   CT-12 (clamp-up rule preserves longer schedule). CT-11 is
#   integration-only (manual reflect wake start) and is documented
#   but not included here. Also: _apply_dormant_backoff tests,
#   _cb_inbox_reset_trigger, _cb_followup_reset_trigger,
#   _cb_write_counter_atomic, dormant-count.txt, next-wake-by.timestamp,
#   INV-P9-BACKLOG-WINS, INV-EXPLICIT-SLEEP-WINS, INV-COUNTER-FAILURE-LIVENESS,
#   INV-ATOMIC-COUNTER, S3 CB conformance.
# rationale: >
#   Before this file, _apply_dormant_backoff had zero unit tests despite being
#   the per-track cadence-lengthening hook that runs on every wake exit.
#   A broken reset trigger or liveness fallback silently locks a track at
#   3600s or never resets on inbox arrival. These tests catch those regressions.
# applies: >
#   modifying _apply_dormant_backoff or its helpers, auditing CB conformance
#   against spec.dormant-cadence-backoff~9c9e41e7, verifying reset-trigger
#   behavior, checking liveness under counter-write failure, debugging
#   dormant track cadence issues
# seeded_questions:
#   - "Are there tests for _apply_dormant_backoff?"
#   - "Does the inbox-arrival reset trigger have a test?"
#   - "CT-4 inbox reset trigger test"
#   - "CT-10 counter-write failure liveness test"
#   - "dormant cadence backoff conformance tests"
#   - "spec.dormant-cadence-backoff test file"
# @scry.entry.end

"""Conformance tests for spec.dormant-cadence-backoff~9c9e41e7 (S3 CB).

Covers CT-1 through CT-10 and CT-12.

CT-11 (manual `reflect wake start` does not bypass CB) is integration-only:
it requires a live wake harness invoked via the CLI.  It cannot be reduced to
a unit test because the test would have to actually invoke the supervisor's
post-wake hook via the full wake path — not just call the function directly.
Documented here for completeness; verified manually or via future integration
suite.
"""

from __future__ import annotations

import importlib
import os
import sys
import time
from pathlib import Path

import pytest


# ---------------------------------------------------------------------------
# Fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def cb_env(tmp_path, monkeypatch):
    """Build an isolated track directory and reload wake with patched globals.

    Returns: (wake module, track_dir Path)
    """
    track_dir = tmp_path / "agent" / "runtime" / "tracks" / "test-track"
    track_dir.mkdir(parents=True)
    (track_dir / "inbox").mkdir()
    (track_dir / "followup").mkdir()

    monkeypatch.setenv("REFLECT_TRACK", "test-track")
    monkeypatch.chdir(tmp_path)
    sys.modules.pop("agent.runtime.wake", None)
    import agent.runtime.wake as wake
    importlib.reload(wake)
    # Override module globals so helpers use the tmp track_dir.
    wake.TRACK_DIR = track_dir
    # Pin instance 0: CB state lives in _own_state_dir(), which follows
    # REFLECT_INSTANCE. An n>=1 wake running pytest leaks its instance.
    wake.REFLECT_INSTANCE = 0
    wake.NEXT_WAKE_BY = track_dir / "next-wake-by.timestamp"
    wake.REFLECT_TRACK = "test-track"
    return wake, track_dir


def _read_counter(track_dir: Path) -> int | None:
    """Return the integer in dormant-count.txt, or None if absent."""
    f = track_dir / "dormant-count.txt"
    if not f.exists():
        return None
    try:
        return int(f.read_text().strip())
    except ValueError:
        return None


def _read_next_wake_by(track_dir: Path) -> int | None:
    """Return the integer in next-wake-by.timestamp, or None if absent."""
    f = track_dir / "next-wake-by.timestamp"
    if not f.exists():
        return None
    try:
        return int(f.read_text().strip())
    except ValueError:
        return None


def _write_counter(track_dir: Path, value: int) -> None:
    (track_dir / "dormant-count.txt").write_text(f"{value}\n")


def _write_next_wake_by(track_dir: Path, value: int) -> None:
    (track_dir / "next-wake-by.timestamp").write_text(f"{value}\n")


# ---------------------------------------------------------------------------
# CT-1 — first dormant wake: counter increments, grace blocks backoff
# ---------------------------------------------------------------------------

def test_ct1_first_dormant_grace_no_backoff(cb_env):
    """CT-1: dormant-count.txt absent (counter=0). Wake exits dormant.
    Counter must become 1. next-wake-by must NOT be written (within grace).
    """
    wake, track_dir = cb_env
    assert not (track_dir / "dormant-count.txt").exists()
    assert not (track_dir / "next-wake-by.timestamp").exists()

    wake._apply_dormant_backoff(is_dormant=True)

    assert _read_counter(track_dir) == 1
    # Grace: next-wake-by.timestamp MUST remain absent.
    assert _read_next_wake_by(track_dir) is None


def test_ct1_second_dormant_grace_no_backoff(cb_env):
    """CT-1 variant: counter=1, wake dormant → counter=2, still in grace."""
    wake, track_dir = cb_env
    _write_counter(track_dir, 1)

    wake._apply_dormant_backoff(is_dormant=True)

    assert _read_counter(track_dir) == 2
    assert _read_next_wake_by(track_dir) is None


def test_ct1_third_dormant_grace_no_backoff(cb_env):
    """CT-1 variant: counter=2, wake dormant → counter=3, still in grace."""
    wake, track_dir = cb_env
    _write_counter(track_dir, 2)

    wake._apply_dormant_backoff(is_dormant=True)

    assert _read_counter(track_dir) == 3
    assert _read_next_wake_by(track_dir) is None


# ---------------------------------------------------------------------------
# CT-2 — post-grace dormant: applies exponential backoff
# ---------------------------------------------------------------------------

def test_ct2_post_grace_first_backoff_step(cb_env):
    """CT-2: counter=3 (end of grace). Wake dormant → counter=4, 120s backoff.

    Pre-writes next-wake-by with a short baseline (+60s) so CB can clamp upward
    (spec: CB is a clamp-up hook; if file is absent it treats it as pause sentinel).
    """
    wake, track_dir = cb_env
    _write_counter(track_dir, 3)
    now = int(time.time())
    _write_next_wake_by(track_dir, now + 60)  # baseline for CB to clamp against

    wake._apply_dormant_backoff(is_dormant=True)

    assert _read_counter(track_dir) == 4
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    # Expected: now + 120s (first post-grace step: base×2^0 = 120)
    assert abs(ts - (now + 120)) <= 5


def test_ct2_post_grace_second_step(cb_env):
    """CT-2: counter=4 → 5, 240s backoff."""
    wake, track_dir = cb_env
    _write_counter(track_dir, 4)
    now = int(time.time())
    _write_next_wake_by(track_dir, now + 60)

    wake._apply_dormant_backoff(is_dormant=True)

    assert _read_counter(track_dir) == 5
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    assert abs(ts - (now + 240)) <= 5


def test_ct2_post_grace_third_step(cb_env):
    """CT-2: counter=5 → 6, 480s (8m)."""
    wake, track_dir = cb_env
    _write_counter(track_dir, 5)
    now = int(time.time())
    _write_next_wake_by(track_dir, now + 60)
    wake._apply_dormant_backoff(is_dormant=True)
    assert _read_counter(track_dir) == 6
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    assert abs(ts - (now + 480)) <= 5


def test_ct2_post_grace_fourth_step(cb_env):
    """CT-2: counter=6 → 7, 960s (16m)."""
    wake, track_dir = cb_env
    _write_counter(track_dir, 6)
    now = int(time.time())
    _write_next_wake_by(track_dir, now + 60)
    wake._apply_dormant_backoff(is_dormant=True)
    assert _read_counter(track_dir) == 7
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    assert abs(ts - (now + 960)) <= 5


def test_ct2_post_grace_fifth_step(cb_env):
    """CT-2: counter=7 → 8, 1920s (32m)."""
    wake, track_dir = cb_env
    _write_counter(track_dir, 7)
    now = int(time.time())
    _write_next_wake_by(track_dir, now + 60)
    wake._apply_dormant_backoff(is_dormant=True)
    assert _read_counter(track_dir) == 8
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    assert abs(ts - (now + 1920)) <= 5


def test_ct2_post_grace_cap(cb_env):
    """CT-2: counter=8 → 9, capped at 3600s (1h)."""
    wake, track_dir = cb_env
    _write_counter(track_dir, 8)
    now = int(time.time())
    _write_next_wake_by(track_dir, now + 60)
    wake._apply_dormant_backoff(is_dormant=True)
    assert _read_counter(track_dir) == 9
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    assert abs(ts - (now + 3600)) <= 5


def test_ct2_post_grace_cap_stays_capped(cb_env):
    """CT-2: counter=9 → 10, still capped at 3600s."""
    wake, track_dir = cb_env
    _write_counter(track_dir, 9)
    now = int(time.time())
    _write_next_wake_by(track_dir, now + 60)
    wake._apply_dormant_backoff(is_dormant=True)
    assert _read_counter(track_dir) == 10
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    assert abs(ts - (now + 3600)) <= 5


# ---------------------------------------------------------------------------
# CT-3 — substantive wake resets counter (FR4.3)
# ---------------------------------------------------------------------------

def test_ct3_substantive_wake_resets_counter(cb_env):
    """CT-3: counter=5, wake substantive → counter=0, next-wake-by=now+60."""
    wake, track_dir = cb_env
    _write_counter(track_dir, 5)
    now = int(time.time())

    wake._apply_dormant_backoff(is_dormant=False)

    assert _read_counter(track_dir) == 0
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    assert abs(ts - (now + 60)) <= 5


def test_ct3_substantive_wake_from_zero_still_resets(cb_env):
    """CT-3: counter absent (0), wake substantive → counter=0, now+60."""
    wake, track_dir = cb_env
    now = int(time.time())

    wake._apply_dormant_backoff(is_dormant=False)

    assert _read_counter(track_dir) == 0
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    assert abs(ts - (now + 60)) <= 5


# ---------------------------------------------------------------------------
# CT-4 — inbox-arrival reset (FR4.1)
# ---------------------------------------------------------------------------

def test_ct4_inbox_arrival_reset(cb_env):
    """CT-4: counter=6. Inbox has a .md file newer than counter mtime.
    Wake dormant. CB detects FR4.1 reset → counter=0, next-wake-by=now+60.
    """
    wake, track_dir = cb_env
    # Write counter with a known mtime.
    counter_file = track_dir / "dormant-count.txt"
    _write_counter(track_dir, 6)
    # Ensure inbox file has mtime strictly newer than counter.
    time.sleep(0.05)
    (track_dir / "inbox" / "2026-10-01T10-00-00Z-mail.md").write_text("new mail")

    now = int(time.time())
    wake._apply_dormant_backoff(is_dormant=True)

    assert _read_counter(track_dir) == 0
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    assert abs(ts - (now + 60)) <= 5


def test_ct4_inbox_consumed_does_not_reset(cb_env):
    """CT-4/CT-6: .consumed/ subdirectory does NOT trigger FR4.1 reset."""
    wake, track_dir = cb_env
    consumed_dir = track_dir / "inbox" / ".consumed"
    consumed_dir.mkdir()
    _write_counter(track_dir, 6)
    # Inbox file is in .consumed/ — FR4.1 must NOT fire on it.
    time.sleep(0.05)
    (consumed_dir / "old.md").write_text("already consumed")

    now = int(time.time())
    _write_next_wake_by(track_dir, now + 60)  # baseline for CB to clamp against
    wake._apply_dormant_backoff(is_dormant=True)

    # No reset: should increment from 6 → 7 (post-grace, 960s backoff).
    assert _read_counter(track_dir) == 7
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    assert abs(ts - (now + 960)) <= 5


# ---------------------------------------------------------------------------
# CT-5 — followup-mutation reset (FR4.2)
# ---------------------------------------------------------------------------

def test_ct5_followup_pending_reset(cb_env):
    """CT-5: counter=5. followup/ has .md newer than counter mtime.
    Wake dormant → counter=0, next-wake-by=now+60.
    """
    wake, track_dir = cb_env
    _write_counter(track_dir, 5)
    time.sleep(0.05)
    (track_dir / "followup" / "2026-10-01T10-00-00Z-pending.md").write_text("pending")

    now = int(time.time())
    wake._apply_dormant_backoff(is_dormant=True)

    assert _read_counter(track_dir) == 0
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    assert abs(ts - (now + 60)) <= 5


def test_ct5_followup_completed_reset(cb_env):
    """CT-5 variant: followup/.completed/ gains a .md newer than counter mtime.
    Wake dormant → reset.
    """
    wake, track_dir = cb_env
    completed_dir = track_dir / "followup" / ".completed"
    completed_dir.mkdir()
    _write_counter(track_dir, 5)
    time.sleep(0.05)
    (completed_dir / "2026-10-01T10-00-00Z-done.md").write_text("done")

    now = int(time.time())
    wake._apply_dormant_backoff(is_dormant=True)

    assert _read_counter(track_dir) == 0
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    assert abs(ts - (now + 60)) <= 5


# ---------------------------------------------------------------------------
# CT-6 — .consumed/ vs .completed/ asymmetry
# ---------------------------------------------------------------------------

def test_ct6_consumed_no_reset_completed_does_reset(cb_env):
    """CT-6: .consumed/foo.md does NOT reset (FR4.1 direct-child-only).
    .completed/bar.md DOES reset (FR4.2 explicitly includes .completed/).
    """
    wake, track_dir = cb_env
    consumed_dir = track_dir / "inbox" / ".consumed"
    consumed_dir.mkdir()
    completed_dir = track_dir / "followup" / ".completed"
    completed_dir.mkdir()

    _write_counter(track_dir, 6)
    time.sleep(0.05)
    (consumed_dir / "foo.md").write_text("consumed")
    (completed_dir / "bar.md").write_text("completed")

    now = int(time.time())
    wake._apply_dormant_backoff(is_dormant=True)

    # .completed/ fires FR4.2 reset.
    assert _read_counter(track_dir) == 0
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    assert abs(ts - (now + 60)) <= 5


def test_ct6_only_consumed_no_reset(cb_env):
    """CT-6 pure: only .consumed/ mail (no .completed/). Counter increments."""
    wake, track_dir = cb_env
    consumed_dir = track_dir / "inbox" / ".consumed"
    consumed_dir.mkdir()

    _write_counter(track_dir, 6)
    time.sleep(0.05)
    (consumed_dir / "foo.md").write_text("consumed")

    now = int(time.time())
    _write_next_wake_by(track_dir, now + 60)  # baseline for CB to clamp against
    wake._apply_dormant_backoff(is_dormant=True)

    # No reset — should increment 6 → 7 (post-grace, 960s).
    assert _read_counter(track_dir) == 7
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    assert abs(ts - (now + 960)) <= 5


# ---------------------------------------------------------------------------
# CT-7 — P9 backlog override wins (FR7 / INV-P9-BACKLOG-WINS)
# ---------------------------------------------------------------------------

def test_ct7_p9_fired_cb_skips(cb_env):
    """CT-7: p9_fired=True → CB does NOT execute. Counter unchanged."""
    wake, track_dir = cb_env
    _write_counter(track_dir, 7)

    wake._apply_dormant_backoff(is_dormant=True, p9_fired=True)

    # Counter must be unchanged (CB skipped).
    assert _read_counter(track_dir) == 7
    # next-wake-by.timestamp must not be written by CB.
    assert _read_next_wake_by(track_dir) is None


def test_ct7_p9_fired_substantive_still_skips(cb_env):
    """CT-7: even if wake was substantive, p9_fired=True → CB skips entirely."""
    wake, track_dir = cb_env
    _write_counter(track_dir, 3)

    wake._apply_dormant_backoff(is_dormant=False, p9_fired=True)

    assert _read_counter(track_dir) == 3
    assert _read_next_wake_by(track_dir) is None


# ---------------------------------------------------------------------------
# CT-8 — explicit non-zero next_wake_in_seconds wins (FR8 / INV-EXPLICIT-SLEEP-WINS)
# ---------------------------------------------------------------------------

def test_ct8_explicit_sleep_cb_skips(cb_env):
    """CT-8: explicit_next_wake_passed=True → CB skips. Counter unchanged."""
    wake, track_dir = cb_env
    _write_counter(track_dir, 5)
    # Simulate the sleep tool having written next-wake-by already.
    now = int(time.time())
    _write_next_wake_by(track_dir, now + 600)

    wake._apply_dormant_backoff(is_dormant=True, explicit_next_wake_passed=True)

    # Counter unchanged, timestamp unchanged.
    assert _read_counter(track_dir) == 5
    assert _read_next_wake_by(track_dir) == now + 600


# ---------------------------------------------------------------------------
# CT-9 — pause sentinel (next_wake_in_seconds=0) wins; timestamp NOT written
# ---------------------------------------------------------------------------

def test_ct9_pause_sentinel_cb_skips(cb_env):
    """CT-9: explicit_next_wake_passed=True with pause sentinel (0).
    next-wake-by.timestamp was NOT written by the sleep tool (delta>0 guard).
    CB must NOT write it either.
    """
    wake, track_dir = cb_env
    _write_counter(track_dir, 6)
    # Do NOT write next-wake-by.timestamp (sleep tool skipped it for delta=0).
    assert not (track_dir / "next-wake-by.timestamp").exists()

    wake._apply_dormant_backoff(is_dormant=True, explicit_next_wake_passed=True)

    # Counter unchanged, timestamp still absent.
    assert _read_counter(track_dir) == 6
    assert not (track_dir / "next-wake-by.timestamp").exists()


# ---------------------------------------------------------------------------
# CT-10 — counter-write failure → default cadence (INV-COUNTER-FAILURE-LIVENESS)
# ---------------------------------------------------------------------------

def test_ct10_counter_write_failure_falls_back_to_default(cb_env, monkeypatch):
    """CT-10: atomic counter write fails. CB falls back to now+60, not now+240.

    Setup: counter=5 (post-grace). CB would normally write counter=6 and 240s.
    We mock _cb_write_counter_atomic to raise OSError.
    CB must then write now+60 to next-wake-by (INV-COUNTER-FAILURE-LIVENESS).
    """
    wake, track_dir = cb_env
    _write_counter(track_dir, 5)

    def _failing_write(track_dir: Path, value: int) -> None:
        raise OSError("ENOSPC: simulated disk-full")

    monkeypatch.setattr(wake, "_cb_write_counter_atomic", _failing_write)

    now = int(time.time())
    wake._apply_dormant_backoff(is_dormant=True)

    # Counter file should still be at 5 (failed write did not land).
    assert _read_counter(track_dir) == 5
    # next-wake-by must be now+60 (liveness fallback), NOT now+240.
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    assert abs(ts - (now + 60)) <= 5


# ---------------------------------------------------------------------------
# CT-12 — clamp-up rule preserves an explicitly longer schedule (FR3)
# ---------------------------------------------------------------------------

def test_ct12_clamp_up_preserves_longer_schedule(cb_env):
    """CT-12: counter=5 (post-grace), but next-wake-by is already now+7200.
    CB computes 240s. Clamp-up rule: 7200 > 240, so CB must NOT overwrite.
    Counter still increments to 6 (audit trail).
    """
    wake, track_dir = cb_env
    _write_counter(track_dir, 5)
    now = int(time.time())
    future_ts = now + 7200
    _write_next_wake_by(track_dir, future_ts)

    wake._apply_dormant_backoff(is_dormant=True)

    # Counter increments for audit, even though timestamp is unchanged.
    assert _read_counter(track_dir) == 6
    # Timestamp must NOT have been shortened.
    ts = _read_next_wake_by(track_dir)
    assert ts == future_ts


def test_ct12_clamp_up_does_overwrite_when_shorter(cb_env):
    """CT-12 inverse: next-wake-by is now+10 (very soon). CB's 240s is longer.
    CB MUST overwrite with now+240 (clamp-up applies upward).

    Uses counter=4 → 5 (step=1, backoff=240s) so the expected value is unambiguous.
    """
    wake, track_dir = cb_env
    _write_counter(track_dir, 4)
    now = int(time.time())
    _write_next_wake_by(track_dir, now + 10)

    wake._apply_dormant_backoff(is_dormant=True)

    assert _read_counter(track_dir) == 5
    ts = _read_next_wake_by(track_dir)
    assert ts is not None
    # counter=4→5, step = 5-3-1 = 1, backoff = 120 × 2^1 = 240s
    assert abs(ts - (now + 240)) <= 5


# ---------------------------------------------------------------------------
# INV-ACYCLIC-WITH-S1-S2 mechanical check
# ---------------------------------------------------------------------------

def test_inv_acyclic_no_s1_s2_references():
    """INV-ACYCLIC-WITH-S1-S2: CB implementation must not reference S1 / S2.

    Reads wake.py source and asserts that 'spec.dispatch-precheck' and
    'spec.light-orientation' do not appear in the CB implementation section
    (lines spanning _apply_dormant_backoff and its helper functions).
    Equivalent to the git grep check described in the spec.
    """
    import inspect
    import agent.runtime.wake as wake
    # Collect source of the CB functions.
    cb_functions = [
        wake._apply_dormant_backoff,
        wake._cb_write_counter_atomic,
        wake._cb_inbox_reset_trigger,
        wake._cb_followup_reset_trigger,
    ]
    for fn in cb_functions:
        src = inspect.getsource(fn)
        assert "spec.dispatch-precheck" not in src, (
            f"{fn.__name__} references S1 spec — violates INV-ACYCLIC-WITH-S1-S2"
        )
        assert "spec.light-orientation" not in src, (
            f"{fn.__name__} references S2 spec — violates INV-ACYCLIC-WITH-S1-S2"
        )
