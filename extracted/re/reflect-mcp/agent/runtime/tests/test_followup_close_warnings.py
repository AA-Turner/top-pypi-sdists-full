"""Tests for close_followup warnings — Fix C: unfilled-progress detection.

Covers:
  - _detect_unfilled_progress: placeholder present / absent
  - close_followup: warnings present when progress unfilled
  - close_followup: no warnings when progress is filled
  - close_followup: idempotent path includes warnings key
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from agent.cli.ops.followup import _detect_unfilled_progress, close_followup


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _pin_instance_zero(monkeypatch: pytest.MonkeyPatch):
    """close_followup resolves REFLECT_INSTANCE from the env; inside an
    n>=1 wake it would look in .instances/<n>/followup/. Pin n=0."""
    monkeypatch.setenv("REFLECT_INSTANCE", "0")


def _make_track(tmp_path: Path, name: str) -> Path:
    """Create a minimal track directory and return it."""
    track_dir = tmp_path / "tracks" / name
    followup_dir = track_dir / "followup"
    followup_dir.mkdir(parents=True)
    (followup_dir / ".completed").mkdir()
    return tmp_path / "tracks"


def _write_followup(tracks_dir: Path, track: str, name: str, body: str) -> Path:
    path = tracks_dir / track / "followup" / name
    path.write_text(body)
    return path


# ---------------------------------------------------------------------------
# _detect_unfilled_progress unit tests
# ---------------------------------------------------------------------------

class TestDetectUnfilledProgress:
    def test_progress_placeholder_detected(self, tmp_path):
        f = tmp_path / "fu.md"
        f.write_text("## Progress\n\n(empty on creation)\n\n## Remaining\n\n(populated as items ship)\n")
        assert _detect_unfilled_progress(f) is True

    def test_remaining_placeholder_detected(self, tmp_path):
        f = tmp_path / "fu.md"
        f.write_text("## Progress\n\ndid the thing\n\n## Remaining\n\n(populated as items ship)\n")
        assert _detect_unfilled_progress(f) is True

    def test_no_placeholders_no_warning(self, tmp_path):
        f = tmp_path / "fu.md"
        f.write_text("## Progress\n\nshipped step 1\n\n## Remaining\n\nnone\n")
        assert _detect_unfilled_progress(f) is False

    def test_missing_file_returns_false(self, tmp_path):
        assert _detect_unfilled_progress(tmp_path / "nonexistent.md") is False

    def test_placeholder_in_code_block_still_detected(self, tmp_path):
        """Heuristic: we detect the string anywhere in the file."""
        f = tmp_path / "fu.md"
        f.write_text("## Progress\n\n```\n(empty on creation)\n```\n")
        assert _detect_unfilled_progress(f) is True

    def test_empty_file_no_warning(self, tmp_path):
        f = tmp_path / "fu.md"
        f.write_text("")
        assert _detect_unfilled_progress(f) is False


# ---------------------------------------------------------------------------
# close_followup warnings integration tests
# ---------------------------------------------------------------------------

PLACEHOLDER_BODY = """\
---
from: originator
to: test-track
---

## Progress

(empty on creation)

## Remaining

(populated as items ship)
"""

FILLED_BODY = """\
---
from: originator
to: test-track
---

## Progress

Shipped step 1 and step 2.

## Remaining

None.
"""


class TestCloseFollowupWarnings:
    def test_warning_emitted_when_progress_unfilled(self, tmp_path):
        tracks = _make_track(tmp_path, "mytrack")
        _write_followup(tracks, "mytrack", "2026-01-01T00-00-00Z-task.md", PLACEHOLDER_BODY)
        result = close_followup(
            "2026-01-01T00-00-00Z-task.md",
            track="mytrack",
            tracks_dir=tracks,
        )
        assert result["ok"] is True
        assert result["moved"] is True
        assert len(result["warnings"]) == 1
        assert "Progress section appears unfilled" in result["warnings"][0]

    def test_no_warning_when_progress_filled(self, tmp_path):
        tracks = _make_track(tmp_path, "mytrack")
        _write_followup(tracks, "mytrack", "2026-01-01T00-00-00Z-task.md", FILLED_BODY)
        result = close_followup(
            "2026-01-01T00-00-00Z-task.md",
            track="mytrack",
            tracks_dir=tracks,
        )
        assert result["ok"] is True
        assert result["warnings"] == []

    def test_idempotent_path_has_warnings_key(self, tmp_path):
        tracks = _make_track(tmp_path, "mytrack")
        # Pre-place the file in .completed/
        completed = tracks / "mytrack" / "followup" / ".completed"
        (completed / "2026-01-01T00-00-00Z-done.md").write_text(FILLED_BODY)
        result = close_followup(
            "2026-01-01T00-00-00Z-done.md",
            track="mytrack",
            tracks_dir=tracks,
        )
        assert result["ok"] is True
        assert result["moved"] is False
        assert "warnings" in result
        assert result["warnings"] == []

    def test_warnings_key_present_in_success_result(self, tmp_path):
        """Verify 'warnings' key is always present on success."""
        tracks = _make_track(tmp_path, "mytrack")
        _write_followup(tracks, "mytrack", "2026-01-01T00-00-00Z-task.md", FILLED_BODY)
        result = close_followup(
            "2026-01-01T00-00-00Z-task.md",
            track="mytrack",
            tracks_dir=tracks,
        )
        assert "warnings" in result
