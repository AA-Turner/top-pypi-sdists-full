# @scry.entry
# id: code.test-tick-cmd-interpreter~628f7231
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:tick"
#   - "tick"
#   - "topic:uv-tool-install"
#   - "uv-tool-install"
#   - "scope:substrate"
#   - "substrate"
#   - "pytest"
# summary: >
#   Regression guard: dispatch._fire_tracks must start tick subprocesses
#   with sys.executable, not "uv run python". Without this, reflect-mcp
#   installed via "uv tool install" fires no wakes (ModuleNotFoundError
#   on agent.lib). Two tests: CT-TICK-CMD-1 (mock Popen, check cmd[0]),
#   CT-TICK-CMD-2 (source inspection). Also: tick command interpreter,
#   sys.executable dispatch, uv tool install, uv run python removed,
#   dispatch._fire_tracks, reflect-mcp install, ModuleNotFoundError fix.
# rationale: >
#   Prevents re-introducing the "uv run python" tick invocation that
#   broke every track wake in a uv tool install (no "agent" module in
#   the tool venv). The fix (sys.executable) landed in v0.9.33.
# applies: >
#   modifying dispatch._fire_tracks, changing how tick subprocess is
#   launched, testing dispatcher tick command, reviewing uv tool installs
# seeded_questions:
#   - "Does dispatch use sys.executable or uv run for the tick command?"
#   - "tick command interpreter test"
#   - "CT-TICK-CMD-1 CT-TICK-CMD-2"
#   - "uv tool install wakes not firing"
# @scry.entry.end
"""Regression guard for the tick subprocess interpreter.

CT-TICK-CMD-1 — mock-Popen: _fire_tracks starts the tick subprocess
  with sys.executable as the interpreter, not "uv run python".

CT-TICK-CMD-2 — source guard: the literal "uv", "run", "python" tick
  invocation is absent from dispatch._fire_tracks source.

Both tests guard against re-introducing the uv run pattern that caused
ModuleNotFoundError in uv tool install environments (fixed v0.9.33).
"""
from __future__ import annotations

import sys
import inspect
from pathlib import Path
from unittest.mock import patch

import pytest


# ---------------------------------------------------------------------------
# CT-TICK-CMD-1 — mock-based: check the actual cmd list at Popen call time
# ---------------------------------------------------------------------------

def test_fire_tracks_tick_uses_sys_executable(tmp_path: Path) -> None:
    """CT-TICK-CMD-1: tick subprocess cmd[0] must be sys.executable."""
    # Minimal track: a directory with a wake.md so _fire_tracks processes it.
    track = tmp_path / "mytrack"
    track.mkdir()
    (track / "wake.md").write_text("# track\n")
    # RN1 (design.secondary-replica-boxes~6455c0c3): a holder with no
    # signal gets no check process. The precheck reads signals under
    # the resolved project root (patched to tmp_path below), so an
    # open followup there makes this holder's check start.
    fu = tmp_path / "agent" / "runtime" / "tracks" / "mytrack" / "followup"
    fu.mkdir(parents=True)
    (fu / "2026-12-28T00-00-00Z-w.md").write_text("work\n")

    captured: list[list] = []

    class _CapturePopen:
        """Fake Popen that records the command list."""
        def __init__(self, cmd, **_kw):  # noqa: D401
            captured.append(list(cmd))

    from agent.runtime.dispatch import _fire_tracks

    with (
        patch("agent.runtime.dispatch.is_manual", return_value=False),
        patch("agent.runtime.dispatch._load_track_config", return_value={}),
        patch(
            "agent.runtime.dispatch._project_root_for_track",
            return_value=tmp_path,
        ),
        patch("agent.runtime.dispatch.subprocess.Popen", _CapturePopen),
    ):
        _fire_tracks(tmp_path)

    assert captured, "_fire_tracks fired no Popen calls for the test track"
    cmd = captured[0]
    # cmd[0] must be sys.executable (the running interpreter)
    assert cmd[0] == sys.executable, (
        f"tick subprocess must start with sys.executable={sys.executable!r},"
        f" got {cmd[0]!r}. This breaks uv tool install environments."
    )
    # Confirm "uv" is not in the command at all
    assert "uv" not in cmd, (
        f"tick subprocess cmd must not reference 'uv': {cmd}"
    )


# ---------------------------------------------------------------------------
# CT-TICK-CMD-2 — source guard: no "uv", "run", "python", tick combo
# ---------------------------------------------------------------------------

def test_fire_tracks_source_has_no_uv_run_tick() -> None:
    """CT-TICK-CMD-2: source of _fire_tracks must not contain uv run tick pattern."""
    import agent.runtime.dispatch as dispatch_mod

    # _fire_tracks builds the command in _start_tick_process.
    src = inspect.getsource(dispatch_mod._fire_tracks) + inspect.getsource(
        dispatch_mod._start_tick_process
    )

    # The old bad pattern: ["uv", "run", "python", "-m", "agent.lib.tick"
    assert '"uv", "run", "python"' not in src, (
        "dispatch._fire_tracks source contains the retired 'uv run python' "
        "tick invocation. Use sys.executable instead."
    )
    # Confirm sys.executable is present (belt-and-suspenders)
    assert "sys.executable" in src, (
        "dispatch._fire_tracks source must reference sys.executable for "
        "the tick subprocess."
    )
