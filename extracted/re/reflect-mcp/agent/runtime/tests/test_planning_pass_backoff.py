# <!-- @scry.entry
# id: code.test-planning-pass-backoff~a65fc088
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:planning-pass"
#   - "planning-pass"
#   - "topic:backoff"
#   - "backoff"
#   - "topic:dispatcher"
#   - "dispatcher"
# summary: >
#   Tests for planning pass exponential backoff and default model fix.
#   Covers: first failure records backoff, in-window skip, after-window
#   retry, success clears backoff, failure count accumulates, default
#   model is claude-haiku-4-5. Also: planning-pass backoff, dispatcher
#   backoff, haiku model fix, planning-backoff.json, exponential backoff,
#   claude-haiku-4-5 default.
# rationale: >
#   Without these tests the backoff logic has no conformance verification.
#   The model-name fix (haiku-5-5 → haiku-4-5) also needs a test so a
#   future change doesn't silently revert to the broken default.
# applies: >
#   verifying planning-pass backoff behaviour, checking default planner
#   model name, running dispatch tests
# seeded_questions:
#   - "How is planning pass backoff tested?"
#   - "What is the default planner model?"
#   - "Does a failed planning pass back off exponentially?"
# @scry.entry.end -->
"""Tests for dispatch planning-pass exponential backoff and model default.

Acceptance criteria covered:
  - After a failure, the track enters backoff; subsequent calls within
    the window skip the planning pass silently.
  - After the backoff window expires, the planning pass runs again.
  - Failure count accumulates: each failure doubles the window.
  - A success clears the backoff state so future failures start fresh.
  - Default model is ``claude-haiku-4-5`` (not the old ``claude-haiku-5-5``).
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from agent.lib.llm import Completion

# Imported here, before any test runs, so that the
# patch.dict("sys.modules", ...) blocks below find them already loaded
# and leave them in place on exit.  Loaded first inside such a block,
# they were dropped on exit; a later test's monkeypatch of
# "agent.lib.llm.complete" then patched the dropped copy while dispatch
# imported a fresh one and called the model (architect request
# 83302a17).
import agent.lib.credentials  # noqa: E402,F401
import agent.lib.llm  # noqa: E402,F401


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _fresh_dispatch():
    """Import dispatch.

    The back-off is a file in the holder's state folder
    (planning-backoff.json), so each test's tmp_path starts clean.
    """
    import agent.runtime.dispatch as dispatch
    return dispatch


def _seed(track_dir: Path, seconds_ago: float, failures: int) -> None:
    """Write the back-off file of holder n=0 as it would stand after
    ``failures`` failures, the last one ``seconds_ago`` seconds ago."""
    import json

    from agent.runtime.lib import planning_backoff as pb

    last = time.time() - seconds_ago
    state = track_dir / "state"
    state.mkdir(parents=True, exist_ok=True)
    pb.path_for(state).write_text(json.dumps({
        "failures": failures,
        "last_failure_at": last,
        "until": last + pb.window_seconds(failures),
        "last_error": "seeded by the test",
    }))


def _stored(track_dir: Path):
    """The back-off stored for holder n=0, or None."""
    from agent.runtime.lib import planning_backoff as pb

    return pb.read(track_dir / "state")


def _stub_project(tmp_path: Path) -> Path:
    """Return a minimal project root with the required structure."""
    project_root = tmp_path / "project"
    project_root.mkdir()
    (project_root / "agent" / "runtime").mkdir(parents=True, exist_ok=True)
    (project_root / "agent" / "runtime" / "reflect.env").write_text("")
    # A scry database (empty): without one there is no planning (rule L29).
    db = project_root / ".scry" / "data" / "project.db"
    db.parent.mkdir(parents=True)
    db.touch()
    return project_root


def _stub_track(tmp_path: Path, msg_body: str = "---\nfrom: test\nto: t\nat: 2026-01-01T00:00:00Z\n---\nhi") -> Path:
    """Return a track directory with one inbox item."""
    track_dir = tmp_path / "tracks" / "t"
    inbox_dir = track_dir / "inbox"
    inbox_dir.mkdir(parents=True)
    (inbox_dir / "2026-01-01T00-00-00Z-item.md").write_text(msg_body)
    return track_dir


def _mock_bmk9(*, all_linked: bool = True, raise_exc: Exception | None = None):
    """Return a bmk9 mock that simulates linked or unlinked items."""
    mock = MagicMock()
    mock.is_item_linked.return_value = all_linked
    mock._is_not_planned.return_value = False
    if raise_exc is not None:
        mock.run_planning_pass.side_effect = raise_exc
    else:
        result = MagicMock()
        result.was_skipped = all_linked
        result.new_deliverables = []
        result.all_new_tasks = []
        result.total_planning_cost_usd = 0.0
        result.briefing = ""
        mock.run_planning_pass.return_value = result
    mock.write_briefing_to_state = MagicMock()
    mock.InboxItemRef = MagicMock
    mock.PlannedDeliverable = MagicMock
    mock.PlannedTask = MagicMock
    return mock


def _run_hook(dispatch, track_dir: Path, project_root: Path,
              bmk9_mock=None, track_name: str = "t") -> None:
    """Call _planning_pass_hook with the given mocks."""
    if bmk9_mock is None:
        bmk9_mock = _mock_bmk9()
    with patch.object(dispatch, "PROJECT_ROOT", project_root), \
         patch.dict("sys.modules",
                    {"agent.runtime.benchmark.bmk9_planning_pass": bmk9_mock}), \
         patch("agent.lib.credentials.bootstrap_reflect_credentials"), \
         patch("agent.lib.llm.complete_with_usage",
               return_value=Completion(text='{"action":"open_new",'
               '"summary":"x","category":"impl","acceptance_check":"done",'
               '"task_plans":[],"model_cost_usd":0.0}')):
        dispatch._planning_pass_hook(track_dir, track_name, project_root)


# ---------------------------------------------------------------------------
# Default model
# ---------------------------------------------------------------------------

class TestDefaultPlannerModel:
    """The default planner model is claude-haiku-5-5.

    v0.9.87 set it to claude-haiku-4-5 after the OAuth proxy rejected
    haiku-5-5; v0.9.90 moved it back to claude-haiku-5-5 once the
    rejections were traced to a bad base_url and low credits, not
    the model name. The dispatcher log shows haiku-5-5 planning
    passes succeeding on 2026-12-16.
    """

    def test_default_model_is_haiku_5_5(self, tmp_path: Path,
                                        monkeypatch: Any) -> None:
        """When REFLECT_PLANNER_MODEL and REFLECT_MODEL are unset, the
        fallback is claude-haiku-5-5."""
        monkeypatch.delenv("REFLECT_PLANNER_MODEL", raising=False)
        monkeypatch.delenv("REFLECT_MODEL", raising=False)

        import agent.runtime.dispatch as dispatch

        # Capture which model is passed to _llm_complete inside model_fn.
        captured_model: list[str] = []

        project_root = _stub_project(tmp_path)
        track_dir = _stub_track(tmp_path)

        bmk9 = _mock_bmk9(all_linked=False)
        # Make run_planning_pass inspect the model by raising after capture.
        def fake_run(*, model: str = "", **kw: Any) -> Any:  # noqa: ANN001
            captured_model.append(model)
            result = MagicMock()
            result.was_skipped = True
            result.new_deliverables = []
            result.all_new_tasks = []
            result.total_planning_cost_usd = 0.0
            result.briefing = ""
            return result

        bmk9.run_planning_pass.side_effect = fake_run

        with patch.object(dispatch, "PROJECT_ROOT", project_root), \
             patch.dict("sys.modules",
                        {"agent.runtime.benchmark.bmk9_planning_pass": bmk9}), \
             patch("agent.lib.credentials.bootstrap_reflect_credentials"), \
             patch("agent.lib.llm.complete_with_usage",
                   return_value=Completion(text="{}")):
            dispatch._planning_pass_hook(track_dir, "t", project_root)

        assert captured_model == ["claude-haiku-5-5"], (
            f"Expected claude-haiku-5-5, got {captured_model}"
        )


# ---------------------------------------------------------------------------
# Backoff state
# ---------------------------------------------------------------------------

class TestPlanningPassBackoff:
    """Exponential backoff for failed planning pass runs."""

    def test_first_failure_records_backoff(self, tmp_path: Path) -> None:
        """After a planning pass failure, the track should be in backoff."""
        dispatch = _fresh_dispatch()
        project_root = _stub_project(tmp_path)
        track_dir = _stub_track(tmp_path)

        # Trigger a failure by making run_planning_pass raise.
        bmk9 = _mock_bmk9(all_linked=False,
                          raise_exc=RuntimeError("model 429"))
        _run_hook(dispatch, track_dir, project_root, bmk9_mock=bmk9)

        stored = _stored(track_dir)
        assert stored is not None, (
            "The holder should be in backoff after a failure"
        )
        _last_fail, fail_count = stored.last_failure_at, stored.failures
        assert fail_count == 1
        assert _last_fail > 0

    def test_in_window_hook_skips_silently(self, tmp_path: Path) -> None:
        """While within the backoff window, the hook returns without calling
        run_planning_pass."""
        dispatch = _fresh_dispatch()
        project_root = _stub_project(tmp_path)
        track_dir = _stub_track(tmp_path)

        # Manually set a backoff state: failed 5 seconds ago (window = 60 s).
        _seed(track_dir, 5, 1)

        bmk9 = _mock_bmk9(all_linked=False)
        _run_hook(dispatch, track_dir, project_root, bmk9_mock=bmk9)

        # run_planning_pass must not have been called.
        bmk9.run_planning_pass.assert_not_called()

    def test_after_window_hook_proceeds(self, tmp_path: Path) -> None:
        """After the backoff window expires, the hook proceeds normally."""
        dispatch = _fresh_dispatch()
        project_root = _stub_project(tmp_path)
        track_dir = _stub_track(tmp_path)

        # Window for fail_count=1 is 60 s. Set last failure 120 s ago.
        _seed(track_dir, 120, 1)

        bmk9 = _mock_bmk9(all_linked=False)
        # run_planning_pass succeeds (not raising) → backoff clears.
        _run_hook(dispatch, track_dir, project_root, bmk9_mock=bmk9)

        # run_planning_pass was attempted.
        bmk9.run_planning_pass.assert_called_once()

    def test_failure_count_accumulates(self, tmp_path: Path) -> None:
        """Each failure increments the failure count in the backoff table."""
        dispatch = _fresh_dispatch()
        project_root = _stub_project(tmp_path)
        track_dir = _stub_track(tmp_path)

        bmk9 = _mock_bmk9(all_linked=False,
                          raise_exc=RuntimeError("model 429"))

        # First failure: fail_count → 1, window = 60 s.
        _run_hook(dispatch, track_dir, project_root, bmk9_mock=bmk9)
        assert _stored(track_dir).failures == 1

        # Second failure (force past the window by back-dating).
        _seed(track_dir, 200, 1)
        _run_hook(dispatch, track_dir, project_root, bmk9_mock=bmk9)
        assert _stored(track_dir).failures == 2

        # Third failure — fail_count=2, window = 60*(2^1) = 120 s.
        _seed(track_dir, 300, 2)
        _run_hook(dispatch, track_dir, project_root, bmk9_mock=bmk9)
        assert _stored(track_dir).failures == 3

    def test_success_clears_backoff(self, tmp_path: Path) -> None:
        """A successful planning pass clears the backoff entry."""
        dispatch = _fresh_dispatch()
        project_root = _stub_project(tmp_path)
        track_dir = _stub_track(tmp_path)

        # Pre-seed backoff state.
        _seed(track_dir, 200, 1)

        # run_planning_pass succeeds.
        bmk9 = _mock_bmk9(all_linked=False)
        _run_hook(dispatch, track_dir, project_root, bmk9_mock=bmk9)

        assert _stored(track_dir) is None, (
            "Backoff must be cleared after a successful planning pass"
        )

    def test_backoff_cap_is_one_hour(self, tmp_path: Path) -> None:
        """After many failures the backoff window is capped at 3600 s."""
        dispatch = _fresh_dispatch()

        # fail_count=20 → 60 * 2^19 >> 3600; cap must apply.
        project_root = _stub_project(tmp_path)
        track_dir = _stub_track(tmp_path)
        _seed(track_dir, 10, 20)
        bmk9 = _mock_bmk9(all_linked=False)
        _run_hook(dispatch, track_dir, project_root, bmk9_mock=bmk9)

        # Still within the 3600 s cap (only 10 s elapsed) → skipped.
        bmk9.run_planning_pass.assert_not_called()

    def test_backoff_expires_after_cap(self, tmp_path: Path) -> None:
        """After many failures, the track retries once the 3600 s cap elapses."""
        dispatch = _fresh_dispatch()

        # 3700 s ago → past the cap.
        project_root = _stub_project(tmp_path)
        track_dir = _stub_track(tmp_path)
        _seed(track_dir, 3700, 20)
        bmk9 = _mock_bmk9(all_linked=False)
        _run_hook(dispatch, track_dir, project_root, bmk9_mock=bmk9)

        bmk9.run_planning_pass.assert_called_once()


@pytest.fixture(autouse=True)
def _isolated_providers_root(tmp_path, monkeypatch):
    """Keep the planner's baseline off the box's live providers.yaml
    (directive 306ab606 addendum b08ce37e)."""
    monkeypatch.setenv("REFLECT_PROJECT", str(tmp_path))
