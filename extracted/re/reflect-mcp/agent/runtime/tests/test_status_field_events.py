"""
Test: set_focus / set_plan / set_blocked_on emit track.*.changed events
      to events.jsonl (Entry 0018 preserved-record guard).

Background
----------
status.yaml is a volatile snapshot cleared at every wake exit. It was
occasionally committed to git via housekeeping sweeps, but those commits
captured only the idle/null state — never the within-wake values. Removing
status.yaml from git tracking loses nothing that was reliably preserved.

The events.jsonl log IS the durable within-machine record for within-wake
declarations (focus, plan, blocked_on). These tests verify that changes to
those fields land in events.jsonl so the reasoning history survives after
status.yaml leaves git.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def fake_tracks(tmp_path, monkeypatch):
    """Patch TRACKS_ROOT in status.py to a temp dir; yield the tracks dir.

    Also neutralises REFLECT_INSTANCE so _status_path always returns the
    root status.yaml (not .instances/<n>/status.yaml). Without this, tests
    run inside a multi-instance wake (REFLECT_INSTANCE=N, N>=1) would write
    to a different path than the fixture populates, producing an empty
    status.yaml and causing wake_id assertions to fail.
    """
    tracks_dir = tmp_path / "tracks"
    tracks_dir.mkdir()
    import agent.lib.status as _status_mod
    monkeypatch.setattr(_status_mod, "TRACKS_ROOT", tracks_dir)
    monkeypatch.setenv("REFLECT_INSTANCE", "0")
    yield tracks_dir


@pytest.fixture()
def runtime_dir(tmp_path, monkeypatch):
    """Temp runtime dir wired into agent.runtime.events."""
    rd = tmp_path / "runtime"
    rd.mkdir()
    (rd / "events").mkdir()
    import agent.runtime.events as _events_mod
    monkeypatch.setattr(_events_mod, "_DEFAULT_RUNTIME_ROOT", rd)
    yield rd


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_track(tracks_dir: Path, track: str, wake_id: str = "test-wake-01") -> Path:
    """Write a minimal status.yaml for a named track."""
    import yaml
    td = tracks_dir / track
    td.mkdir(parents=True, exist_ok=True)
    (td / "status.yaml").write_text(
        yaml.safe_dump({"state": "running", "wake_id": wake_id, "schema_version": 3})
    )
    return td


def _read_events(runtime_dir: Path) -> list[dict]:
    """Collect all events from today's events file."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    events_path = runtime_dir / "events" / f"{today}.jsonl"
    if not events_path.exists():
        return []
    return [json.loads(line) for line in events_path.read_text().splitlines() if line.strip()]


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestFocusEmitsEvent:
    def test_set_focus_emits_event(self, fake_tracks, runtime_dir):
        """set_focus emits track.focus.changed to events.jsonl."""
        _make_track(fake_tracks, "test-track", wake_id="wake-focus-01")

        from agent.lib.status import set_focus
        set_focus("test-track", "working on events emission")

        events = _read_events(runtime_dir)
        focus_events = [e for e in events if e["type"] == "track.focus.changed"]
        assert len(focus_events) == 1
        ev = focus_events[0]
        assert ev["track"] == "test-track"
        assert ev["wake_id"] == "wake-focus-01"
        assert ev["payload"]["field"] == "focus"
        assert ev["payload"]["value"] == "working on events emission"

    def test_clear_focus_emits_null_event(self, fake_tracks, runtime_dir):
        """clear_focus emits track.focus.changed with value=null."""
        _make_track(fake_tracks, "test-track", wake_id="wake-focus-02")

        from agent.lib.status import clear_focus
        clear_focus("test-track")

        events = _read_events(runtime_dir)
        focus_events = [e for e in events if e["type"] == "track.focus.changed"]
        assert len(focus_events) == 1
        assert focus_events[0]["payload"]["value"] is None


class TestPlanEmitsEvent:
    def test_set_plan_emits_event(self, fake_tracks, runtime_dir):
        """set_plan emits track.plan.changed to events.jsonl."""
        _make_track(fake_tracks, "test-track", wake_id="wake-plan-01")

        from agent.lib.status import set_plan
        set_plan("test-track", "1. check\n2. add gitignore\n3. untrack")

        events = _read_events(runtime_dir)
        plan_events = [e for e in events if e["type"] == "track.plan.changed"]
        assert len(plan_events) == 1
        ev = plan_events[0]
        assert ev["track"] == "test-track"
        assert ev["payload"]["field"] == "plan"
        assert "gitignore" in ev["payload"]["value"]

    def test_clear_plan_emits_null_event(self, fake_tracks, runtime_dir):
        """clear_plan emits track.plan.changed with value=null."""
        _make_track(fake_tracks, "test-track", wake_id="wake-plan-02")

        from agent.lib.status import clear_plan
        clear_plan("test-track")

        events = _read_events(runtime_dir)
        plan_events = [e for e in events if e["type"] == "track.plan.changed"]
        assert len(plan_events) == 1
        assert plan_events[0]["payload"]["value"] is None


class TestBlockedOnEmitsEvent:
    def test_set_blocked_on_emits_event(self, fake_tracks, runtime_dir):
        """set_blocked_on emits track.blocked_on.changed to events.jsonl."""
        _make_track(fake_tracks, "test-track", wake_id="wake-blocked-01")

        from agent.lib.status import set_blocked_on
        set_blocked_on("test-track", "waiting for originator to supply creds")

        events = _read_events(runtime_dir)
        blocked_events = [e for e in events if e["type"] == "track.blocked_on.changed"]
        assert len(blocked_events) == 1
        ev = blocked_events[0]
        assert ev["payload"]["field"] == "blocked_on"
        assert "originator" in ev["payload"]["value"]


class TestNoRaiseOnMissingRuntime:
    def test_set_focus_silent_on_import_error(self, fake_tracks, monkeypatch):
        """set_focus does not raise if events is not importable (safe drop)."""
        _make_track(fake_tracks, "test-track")
        # Monkeypatch agent.runtime.events to None so the lazy import fails.
        original = sys.modules.get("agent.runtime.events")
        sys.modules["agent.runtime.events"] = None  # type: ignore[assignment]
        try:
            from agent.lib.status import set_focus
            # Must not raise even with broken events import.
            set_focus("test-track", "this should not raise")
        finally:
            if original is None:
                sys.modules.pop("agent.runtime.events", None)
            else:
                sys.modules["agent.runtime.events"] = original
