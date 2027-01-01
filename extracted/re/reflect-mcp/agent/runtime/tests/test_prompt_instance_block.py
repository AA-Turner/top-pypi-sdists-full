# @scry.entry
# id: code.test-prompt-instance-block~6aeba34e
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:runtime", "runtime", "topic:prompt", "prompt",
#        "topic:multi-instance", "multi-instance", "topic:siblings", "siblings",
#        "topic:tests", "tests", "instance-context", "pytest"]
# summary: >
#   Tests for _instance_context_block in agent/runtime/prompt.py.
#   Covers single-instance (no SIBLINGS), multi-instance n=0 (SIBLINGS only),
#   multi-instance n>=1 (path block + SIBLINGS), sibling detection via
#   wake.lock + status.yaml, subject extraction from consumed inbox, and
#   worktree default rule text. Also: SIBLINGS block, instance context,
#   sibling awareness, worktree per work-item.
# rationale: >
#   Sibling awareness was added 2026-12-07 to prevent duplicate work in
#   multi-instance tracks. These tests guard the new behaviour so a future
#   edit to _instance_context_block can verify it did not break detection
#   or the worktree rule text.
# applies: >
#   changing _instance_context_block, testing sibling prompt injection,
#   multi-instance track prompt, debugging SIBLINGS block missing/wrong
# seeded_questions:
#   - "Why is the SIBLINGS block missing from the prompt?"
#   - "Test sibling awareness instance context block"
#   - "_instance_context_block unit test"
#   - "worktree default rule test"
#   - "How is sibling detection tested?"
# @scry.entry.end

"""Unit tests for _instance_context_block (sibling awareness, 2026-12-07)."""
from __future__ import annotations

import os
from pathlib import Path
from textwrap import dedent

import pytest

import agent.runtime.prompt as prompt_mod
from agent.runtime.prompt import _instance_context_block


# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

def _make_track(tmp: Path, name: str = "demo-worker", max_instances: int = 1) -> Path:
    """Return a minimal track directory tree inside tmp."""
    root = tmp / "agent" / "runtime" / "tracks"
    track = root / name
    track.mkdir(parents=True)
    (track / "config.yaml").write_text(f"max_instances: {max_instances}\n")
    return track


def _make_inst(track: Path, n: int) -> Path:
    """Create the .instances/n directory."""
    if n == 0:
        return track
    d = track / ".instances" / str(n)
    d.mkdir(parents=True, exist_ok=True)
    return d


def _set_live(state_dir: Path, started_at: str = "2026-12-07T18-41-07Z") -> None:
    """Write a wake.lock with the current PID + status.yaml as running."""
    (state_dir / "wake.lock").write_text(str(os.getpid()))
    (state_dir / "status.yaml").write_text(
        f"state: running\nstarted_at: {started_at}\n"
    )


def _write_consumed(state_dir: Path, subject: str) -> None:
    """Write a consumed inbox message with a subject header."""
    consumed = state_dir / "inbox" / ".consumed"
    consumed.mkdir(parents=True, exist_ok=True)
    msg = consumed / "2026-12-07T18-41-07Z-task.md"
    msg.write_text(
        dedent(f"""\
            ---
            from: originator
            to: demo-worker
            kind: request
            subject: {subject}
            ---
            body
        """)
    )


@pytest.fixture(autouse=True)
def patch_project_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Point PROJECT_ROOT at a tmp directory for all tests in this module."""
    monkeypatch.setattr(prompt_mod, "PROJECT_ROOT", tmp_path)
    yield tmp_path


# ---------------------------------------------------------------------------
# Single-instance tracks (max_instances == 1)
# ---------------------------------------------------------------------------

class TestSingleInstanceTrack:
    def test_n0_returns_empty(self, tmp_path: Path):
        _make_track(tmp_path, max_instances=1)
        result = _instance_context_block("demo-worker", 0)
        assert result == ""

    def test_n1_returns_path_block_only(self, tmp_path: Path):
        _make_track(tmp_path, max_instances=1)
        result = _instance_context_block("demo-worker", 1)
        assert "INSTANCE CONTEXT" in result
        assert "SIBLINGS" not in result

    def test_n1_path_block_contains_correct_base(self, tmp_path: Path):
        _make_track(tmp_path, max_instances=1)
        result = _instance_context_block("demo-worker", 1)
        assert "agent/runtime/tracks/demo-worker/.instances/1/" in result

    def test_missing_config_treated_as_single_instance(self, tmp_path: Path):
        # Track with no config.yaml → defaults to max_instances=1
        track = tmp_path / "agent" / "runtime" / "tracks" / "no-config"
        track.mkdir(parents=True)
        result = _instance_context_block("no-config", 0)
        assert result == ""


# ---------------------------------------------------------------------------
# Multi-instance tracks (max_instances > 1) — n=0
# ---------------------------------------------------------------------------

class TestMultiInstanceN0:
    def test_n0_no_siblings_returns_siblings_block(self, tmp_path: Path):
        _make_track(tmp_path, max_instances=3)
        result = _instance_context_block("demo-worker", 0)
        assert "SIBLINGS" in result
        assert "no siblings running at wake start" in result

    def test_n0_does_not_contain_instance_context(self, tmp_path: Path):
        _make_track(tmp_path, max_instances=3)
        result = _instance_context_block("demo-worker", 0)
        assert "INSTANCE CONTEXT" not in result

    def test_n0_sees_running_n1_sibling(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=3)
        inst1 = _make_inst(track, 1)
        _set_live(inst1, started_at="2026-12-07T10-00-00Z")
        result = _instance_context_block("demo-worker", 0)
        assert "n=1" in result
        assert "2026-12-07T10-00-00Z" in result

    def test_n0_sees_multiple_running_siblings_sorted(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=5)
        inst2 = _make_inst(track, 2)
        inst4 = _make_inst(track, 4)
        _set_live(inst4, "2026-12-07T10-05-00Z")
        _set_live(inst2, "2026-12-07T10-00-00Z")
        result = _instance_context_block("demo-worker", 0)
        assert "n=2" in result
        assert "n=4" in result
        # n=2 should appear before n=4 (sorted)
        assert result.index("n=2") < result.index("n=4")

    def test_n0_does_not_see_dead_instance(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=3)
        inst1 = _make_inst(track, 1)
        inst1.mkdir(parents=True, exist_ok=True)
        # No wake.lock written → dead
        result = _instance_context_block("demo-worker", 0)
        assert "n=1" not in result

    def test_n0_sibling_subject_shown(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=3)
        inst1 = _make_inst(track, 1)
        _set_live(inst1)
        _write_consumed(inst1, subject="Fix payment webhook")
        result = _instance_context_block("demo-worker", 0)
        assert "Fix payment webhook" in result

    def test_siblings_block_contains_worktree_rule(self, tmp_path: Path):
        _make_track(tmp_path, max_instances=2)
        result = _instance_context_block("demo-worker", 0)
        assert "worktree" in result
        assert "work item" in result
        assert "claim" in result.lower()

    def test_siblings_block_contains_duplicate_check(self, tmp_path: Path):
        _make_track(tmp_path, max_instances=2)
        result = _instance_context_block("demo-worker", 0)
        assert "followup/.completed" in result


# ---------------------------------------------------------------------------
# Multi-instance tracks (max_instances > 1) — n>=1
# ---------------------------------------------------------------------------

class TestMultiInstanceNGeq1:
    def test_n1_contains_both_blocks(self, tmp_path: Path):
        _make_track(tmp_path, max_instances=3)
        result = _instance_context_block("demo-worker", 1)
        assert "INSTANCE CONTEXT" in result
        assert "SIBLINGS" in result

    def test_n1_no_siblings_running(self, tmp_path: Path):
        _make_track(tmp_path, max_instances=3)
        result = _instance_context_block("demo-worker", 1)
        assert "no siblings running at wake start" in result

    def test_n1_sees_running_n0_sibling(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=3)
        # n=0 is track root; set it live
        _set_live(track, started_at="2026-12-07T09-00-00Z")
        result = _instance_context_block("demo-worker", 1)
        assert "n=0" in result
        assert "2026-12-07T09-00-00Z" in result

    def test_n1_does_not_see_self(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=3)
        inst1 = _make_inst(track, 1)
        _set_live(inst1)
        result = _instance_context_block("demo-worker", 1)
        # Only siblings; self must not appear in SIBLINGS section
        siblings_section = result.split("SIBLINGS")[1] if "SIBLINGS" in result else ""
        # The n=1 entry must not be in the sibling listing lines
        assert "no siblings running at wake start" in result

    def test_n2_sees_n0_and_n1_siblings(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=5)
        _set_live(track, "2026-12-07T08-00-00Z")
        inst1 = _make_inst(track, 1)
        _set_live(inst1, "2026-12-07T08-05-00Z")
        result = _instance_context_block("demo-worker", 2)
        assert "n=0" in result
        assert "n=1" in result
        # n=2 is self; should not be listed as a sibling
        # Count occurrences in the SIBLINGS section only
        sib_section = result.split("SIBLINGS:")[1] if "SIBLINGS:" in result else ""
        lines_with_n2 = [l for l in sib_section.splitlines() if "n=2" in l]
        assert lines_with_n2 == []

    def test_n1_path_block_names_correct_track_and_instance(self, tmp_path: Path):
        _make_track(tmp_path, max_instances=2)
        result = _instance_context_block("demo-worker", 1)
        assert "demo-worker/.instances/1/" in result
        assert "demo-worker/.instances/0" not in result

    def test_n1_sibling_subject_in_siblings_block(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=3)
        _set_live(track, "2026-12-07T07-00-00Z")
        _write_consumed(track, subject="Deploy email ingest")
        result = _instance_context_block("demo-worker", 1)
        assert "Deploy email ingest" in result


# ---------------------------------------------------------------------------
# Start paragraph: routed message vs. no routed message (2026-12-16)
# ---------------------------------------------------------------------------

def _write_unread(state_dir: Path) -> None:
    inbox = state_dir / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    (inbox / "2026-12-16T17-42-55Z-task.md").write_text("---\nsubject: x\n---\nbody\n")


def _write_followup(state_dir: Path, sub: str = "") -> None:
    d = state_dir / "followup" / sub if sub else state_dir / "followup"
    d.mkdir(parents=True, exist_ok=True)
    (d / "2026-12-16T17-00-00Z-work.md").write_text("# Followup\n")


class TestInstanceStartParagraph:
    def test_n1_routed_message_names_followup_as_work_order(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=3)
        _write_unread(_make_inst(track, 1))
        result = _instance_context_block("demo-worker", 1)
        assert "routed a message to `agent/runtime/tracks/demo-worker/.instances/1/inbox/`" in result
        assert "That followup is your work order" in result
        assert "not started by a new message" not in result

    def test_n1_no_message_followup_open_continues_followup(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=3)
        inst = _make_inst(track, 1)
        (inst / "inbox" / ".consumed").mkdir(parents=True)
        (inst / "inbox" / ".consumed" / "old.md").write_text("old")
        _write_followup(inst)
        result = _instance_context_block("demo-worker", 1)
        assert "pre-routed" not in result
        assert "routed a message" not in result
        assert "not started by a new message" in result
        assert "left unfinished in an earlier wake. Continue" in result
        assert "Progress section" in result

    def test_n1_no_message_no_open_followup_reads_report_and_pauses(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=3)
        inst = _make_inst(track, 1)
        _write_followup(inst, ".completed")
        _write_followup(inst, "blocked-on-trigger")
        result = _instance_context_block("demo-worker", 1)
        assert "pre-routed" not in result
        assert "routed a message" not in result
        assert "no open followup" in result
        assert "latest wake report" in result
        assert "next_wake_in_seconds=0" in result
        assert "Do not\nsearch for a lost message" in result

    def test_n1_no_instance_dir_treated_as_no_message(self, tmp_path: Path):
        _make_track(tmp_path, max_instances=1)
        result = _instance_context_block("demo-worker", 1)
        assert "pre-routed" not in result
        assert "no open followup" in result

    def test_n0_output_unchanged_by_inbox_and_followup_state(self, tmp_path: Path):
        track = _make_track(tmp_path, max_instances=3)
        before = _instance_context_block("demo-worker", 0)
        _write_unread(track)
        _write_followup(track)
        after = _instance_context_block("demo-worker", 0)
        assert before == after
        assert "INSTANCE CONTEXT" not in after
        single = _make_track(tmp_path, name="solo", max_instances=1)
        _write_unread(single)
        assert _instance_context_block("solo", 0) == ""
