# @scry.entry
# id: code.test-briefing-instance-scoping~84116973
# kind: code
# status: active
# weight: 0.9
# tags: ["scope:runtime", "runtime", "topic:briefing", "briefing",
#        "topic:multi-instance", "multi-instance", "topic:followup", "followup",
#        "topic:inbox", "inbox", "topic:tests", "tests", "instance-scoping", "pytest"]
# summary: >
#   Regression tests for briefing.py instance-scoped path resolution. Proves
#   that build_briefing_body / build_briefing_content called for n>=1 reads
#   from .instances/{n}/followup/ and .instances/{n}/inbox/ — NOT from the
#   track-level (n=0) directories. Guards the fix for the Dec-12 bug where n1
#   briefings listed n0's open followups, causing duplicate work. Also:
#   instance briefing scoping, _followup_dirs instance, _inbox_base instance,
#   n1 sees n0 followup bug, briefing instance isolation, multi-instance briefing.
# rationale: >
#   Without this test a future refactor of _followup_dirs or _inbox_base could
#   silently reintroduce cross-instance state bleed. The Dec-12 bug caused n1
#   to re-do n0's work and file a duplicate report; this test pins the
#   contract that prevented it.
# applies: >
#   changing _followup_dirs, changing _inbox_base, changing build_briefing_body,
#   multi-instance briefing isolation, debugging cross-instance state bleed
# seeded_questions:
#   - "Why does n1 see n0's followups in the briefing?"
#   - "Test briefing instance scoping"
#   - "Does build_briefing_body respect instance parameter?"
#   - "instance briefing isolation test"
#   - "_followup_dirs instance parameter regression"
# @scry.entry.end

"""Regression tests for briefing.py instance-scoped path resolution.

Each instance of a multi-instance track must see only its own followups
and inbox messages in the briefing. The Dec-12 bug: n1's briefing was
built with _followup_dirs(track) which returned the track-level (n=0)
followup dir, so n1 saw n0's open followups.

Fix: add ``instance`` param to _followup_dirs, _inbox_base, and the
public build_briefing_body / build_briefing_content functions.
"""
from __future__ import annotations

from pathlib import Path

import pytest

import agent.runtime.briefing as briefing_mod
from agent.runtime.briefing import (
    _followup_dirs,
    _inbox_base,
    build_briefing_body,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_track(tmp: Path, name: str = "demo-worker") -> Path:
    """Create a minimal multi-instance track tree under tmp."""
    root = tmp / "agent" / "runtime" / "tracks"
    track = root / name
    track.mkdir(parents=True)
    return track


def _write_followup(state_dir: Path, slug: str, subject: str) -> Path:
    """Write an open followup file into state_dir/followup/."""
    fup_dir = state_dir / "followup"
    fup_dir.mkdir(parents=True, exist_ok=True)
    path = fup_dir / f"2026-12-12T10-00-00Z-{slug}.md"
    path.write_text(
        f"---\nsubject: {subject}\nstatus: open\n---\n\n## Progress\n(empty)\n"
    )
    return path


def _write_inbox(state_dir: Path, slug: str, subject: str) -> Path:
    """Write an unread inbox message directly in state_dir/inbox/."""
    inbox_dir = state_dir / "inbox"
    inbox_dir.mkdir(parents=True, exist_ok=True)
    path = inbox_dir / f"2026-12-12T10-00-00Z-{slug}.md"
    path.write_text(
        f"---\nfrom: originator\nto: demo-worker\nkind: directive\n"
        f"subject: {subject}\n---\n\nbody\n"
    )
    return path


@pytest.fixture(autouse=True)
def patch_project_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Point PROJECT_ROOT at a tmp directory for all tests in this module."""
    monkeypatch.setattr(briefing_mod, "PROJECT_ROOT", tmp_path)
    yield tmp_path


# ---------------------------------------------------------------------------
# _followup_dirs instance scoping
# ---------------------------------------------------------------------------

class TestFollowupDirs:
    def test_n0_returns_track_level_followup(self, tmp_path: Path):
        track = _make_track(tmp_path)
        dirs = _followup_dirs("demo-worker", instance=0)
        assert any(
            str(d) == str(tmp_path / "agent/runtime/tracks/demo-worker/followup")
            for d in dirs
        )

    def test_n1_returns_instance_followup(self, tmp_path: Path):
        _make_track(tmp_path)
        dirs = _followup_dirs("demo-worker", instance=1)
        assert len(dirs) == 1
        assert dirs[0] == (
            tmp_path / "agent/runtime/tracks/demo-worker/.instances/1/followup"
        )

    def test_n1_does_not_return_track_level(self, tmp_path: Path):
        _make_track(tmp_path)
        dirs = _followup_dirs("demo-worker", instance=1)
        track_level = tmp_path / "agent/runtime/tracks/demo-worker/followup"
        assert track_level not in dirs

    def test_n2_returns_instance_2_followup(self, tmp_path: Path):
        _make_track(tmp_path)
        dirs = _followup_dirs("demo-worker", instance=2)
        assert dirs[0] == (
            tmp_path / "agent/runtime/tracks/demo-worker/.instances/2/followup"
        )


# ---------------------------------------------------------------------------
# _inbox_base instance scoping
# ---------------------------------------------------------------------------

class TestInboxBase:
    def test_n0_returns_from_originator_subdir(self, tmp_path: Path):
        _make_track(tmp_path)
        bases = _inbox_base("demo-worker", instance=0)
        assert any("from-originator" in str(b) for b in bases)

    def test_n1_returns_instance_inbox_directly(self, tmp_path: Path):
        _make_track(tmp_path)
        bases = _inbox_base("demo-worker", instance=1)
        assert len(bases) == 1
        assert bases[0] == (
            tmp_path / "agent/runtime/tracks/demo-worker/.instances/1/inbox"
        )

    def test_n1_does_not_return_from_originator(self, tmp_path: Path):
        _make_track(tmp_path)
        bases = _inbox_base("demo-worker", instance=1)
        assert not any("from-originator" in str(b) for b in bases)


# ---------------------------------------------------------------------------
# build_briefing_body — the key regression test
# ---------------------------------------------------------------------------

class TestBriefingBodyInstanceIsolation:
    """Core contract: each instance's briefing shows only its own state."""

    def test_n0_briefing_shows_n0_followup(self, tmp_path: Path):
        track = _make_track(tmp_path)
        _write_followup(track, "n0-task", "Fix auth in n0")
        body = build_briefing_body("demo-worker", instance=0)
        assert "Fix auth in n0" in body or "n0-task" in body

    def test_n1_briefing_shows_n1_followup(self, tmp_path: Path):
        track = _make_track(tmp_path)
        inst1 = track / ".instances" / "1"
        inst1.mkdir(parents=True)
        _write_followup(inst1, "n1-task", "Ship feature for n1")
        body = build_briefing_body("demo-worker", instance=1)
        assert "Ship feature for n1" in body or "n1-task" in body

    def test_n1_briefing_excludes_n0_followup(self, tmp_path: Path):
        """THE KEY REGRESSION: n1 must not see n0's followups."""
        track = _make_track(tmp_path)
        # Write a followup only for n0 (track-level)
        _write_followup(track, "n0-only-task", "Only n0 work here")
        # n1 state dir is empty
        inst1 = track / ".instances" / "1"
        inst1.mkdir(parents=True)

        body = build_briefing_body("demo-worker", instance=1)
        # n1's briefing must not list n0's followup
        assert "Only n0 work here" not in body
        assert "n0-only-task" not in body

    def test_n0_briefing_excludes_n1_followup(self, tmp_path: Path):
        """n0 must not see n1's followups (symmetry check)."""
        track = _make_track(tmp_path)
        inst1 = track / ".instances" / "1"
        inst1.mkdir(parents=True)
        _write_followup(inst1, "n1-only-task", "Only n1 work here")

        body = build_briefing_body("demo-worker", instance=0)
        assert "Only n1 work here" not in body
        assert "n1-only-task" not in body

    def test_two_instances_independent_followups(self, tmp_path: Path):
        """n0 and n1 each have their own followup; each briefing shows only its own."""
        track = _make_track(tmp_path)
        inst1 = track / ".instances" / "1"
        inst1.mkdir(parents=True)

        _write_followup(track, "n0-work", "n0 work item")
        _write_followup(inst1, "n1-work", "n1 work item")

        body_n0 = build_briefing_body("demo-worker", instance=0)
        body_n1 = build_briefing_body("demo-worker", instance=1)

        # Each sees its own
        assert "n0 work item" in body_n0 or "n0-work" in body_n0
        assert "n1 work item" in body_n1 or "n1-work" in body_n1

        # Neither sees the other's
        assert "n1 work item" not in body_n0 and "n1-work" not in body_n0
        assert "n0 work item" not in body_n1 and "n0-work" not in body_n1
