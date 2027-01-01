# @scry.entry
# id: code.test-backlog-override-instance-scope~55cf01d0
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:backlog-override"
#   - "backlog-override"
#   - "topic:synthetic-instances"
#   - "synthetic-instances"
#   - "topic:tests"
#   - "tests"
#   - "scope:substrate"
#   - "substrate"
#   - "P9"
#   - "dormant-cadence-backoff"
# summary: >
#   Regression tests: the end-of-wake hooks in agent/runtime/wake.py
#   (_apply_backlog_override, _count_remaining_work for the work-produced
#   guard, and _apply_dormant_backoff) count only the exiting instance's
#   own inbox/ and followup/. An instance n>=1 is not re-fired by instance
#   0's followups in the parent track dir. Instance 0 behaviour unchanged.
#   Also: idle instance re-fire loop, empty instance wake loop, parent
#   backlog counted, REFLECT_INSTANCE backlog, .instances/<n>/followup,
#   next-wake-by forced immediate, _own_state_dir, _count_backlog.
# rationale: >
#   Before v0.10.52 the override read TRACK_DIR (the parent) and wrote the
#   instance's own next-wake-by, so idle instances re-fired every tick
#   while instance 0 held a followup (architect n1/n2, 2026-12-16).
# applies: >
#   changing _apply_backlog_override, changing end-of-wake backlog
#   counting, debugging an instance that wakes with nothing to do,
#   changing dormant-count.txt location
# seeded_questions:
#   - "Why does an idle instance n>=1 keep waking with an empty inbox?"
#   - "Does the backlog override count instance 0's followups?"
#   - "backlog override instance scope test"
#   - "Where is dormant-count.txt for instance n?"
# implements:
#   - "design.synthetic-track-instances~e05399ab"
# @scry.entry.end
"""Instance-scoped end-of-wake backlog counting (wake.py)."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

from agent.runtime import wake

# Patch through each function's __globals__: other test modules reload
# agent.runtime.wake, and a reloaded module dict is not the one these
# function objects close over (see tests/test_cb.py _patch_globals).
_G = wake._apply_backlog_override.__globals__


def _setup(tmp_path: Path, monkeypatch, instance: int) -> tuple[Path, Path]:
    """Return (track_dir, own_dir) with globals pointed at a tmp track."""
    track_dir = tmp_path / "agent" / "runtime" / "tracks" / "t"
    own_dir = track_dir if instance == 0 else track_dir / ".instances" / str(instance)
    for d in {track_dir, own_dir}:
        (d / "inbox" / ".consumed").mkdir(parents=True, exist_ok=True)
        (d / "followup" / ".completed").mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("REFLECT_INSTANCE", str(instance))
    monkeypatch.setitem(_G, "REFLECT_INSTANCE", instance)
    monkeypatch.setitem(_G, "TRACK_DIR", track_dir)
    monkeypatch.setitem(_G, "NEXT_WAKE_BY", own_dir / "next-wake-by.timestamp")
    monkeypatch.setitem(_G, "REFLECT_TRACK", "t")
    return track_dir, own_dir


def _touch(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x\n")
    return path


def test_instance_ignores_parent_followup(tmp_path, monkeypatch):
    track_dir, own_dir = _setup(tmp_path, monkeypatch, 2)
    _touch(track_dir / "followup" / "n0-work.md")
    _touch(track_dir / "inbox" / "n0-mail.md")

    assert _G["_apply_backlog_override"]() is False
    assert not (own_dir / "next-wake-by.timestamp").exists()
    assert not (track_dir / "next-wake-by.timestamp").exists()


def test_instance_own_followup_fires(tmp_path, monkeypatch):
    _, own_dir = _setup(tmp_path, monkeypatch, 2)
    _touch(own_dir / "followup" / "mine.md")

    before = int(time.time())
    assert _G["_apply_backlog_override"]() is True
    ts = int((own_dir / "next-wake-by.timestamp").read_text().strip())
    assert ts <= before + 1  # now - 1: already elapsed


def test_instance_own_inbox_fires(tmp_path, monkeypatch):
    _, own_dir = _setup(tmp_path, monkeypatch, 2)
    _touch(own_dir / "inbox" / "routed.md")

    assert _G["_apply_backlog_override"]() is True
    assert (own_dir / "next-wake-by.timestamp").exists()


def test_instance_blocked_and_completed_not_counted(tmp_path, monkeypatch):
    _, own_dir = _setup(tmp_path, monkeypatch, 2)
    _touch(own_dir / "followup" / "blocked-on-trigger" / "waiting.md")
    _touch(own_dir / "followup" / ".completed" / "done.md")
    _touch(own_dir / "inbox" / ".consumed" / "read.md")

    assert _G["_apply_backlog_override"]() is False
    assert not (own_dir / "next-wake-by.timestamp").exists()


def test_instance0_unchanged(tmp_path, monkeypatch):
    track_dir, _ = _setup(tmp_path, monkeypatch, 0)
    _touch(track_dir / "followup" / "work.md")
    # Instance followups are not instance 0's backlog either.
    _touch(track_dir / ".instances" / "1" / "followup" / "n1.md")

    assert _G["_count_backlog"](track_dir) == (0, 1)
    assert _G["_apply_backlog_override"]() is True
    assert (track_dir / "next-wake-by.timestamp").exists()


def test_instance0_from_originator_still_counted(tmp_path, monkeypatch):
    track_dir, _ = _setup(tmp_path, monkeypatch, 0)
    _touch(track_dir / "inbox" / "from-originator" / "legacy.md")
    _touch(track_dir / "inbox" / "from-originator" / ".consumed" / "old.md")
    _touch(track_dir / "inbox" / "from-originator" / "old.md")

    assert _G["_count_backlog"](track_dir) == (1, 0)


def test_remaining_work_scoped_to_instance(tmp_path, monkeypatch):
    track_dir, own_dir = _setup(tmp_path, monkeypatch, 2)
    _touch(track_dir / "followup" / "n0-a.md")
    _touch(track_dir / "followup" / "n0-b.md")
    assert _G["_count_remaining_work"]() == 0

    _touch(own_dir / "followup" / "mine.md")
    assert _G["_count_remaining_work"]() == 1


def test_dormant_counter_per_instance(tmp_path, monkeypatch):
    """Instance 0's followup activity neither resets nor shares n>=1's counter."""
    track_dir, own_dir = _setup(tmp_path, monkeypatch, 2)
    _touch(track_dir / "followup" / "n0-work.md")  # would trip FR4.2 if parent-scoped

    _G["_apply_dormant_backoff"](True)

    assert (own_dir / "dormant-count.txt").read_text().strip() == "1"
    assert not (track_dir / "dormant-count.txt").exists()
