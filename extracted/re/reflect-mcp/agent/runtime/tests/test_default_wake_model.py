# @scry.entry
# id: code.test-default-wake-model~9657ff29
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:model-selection"
#   - "model-selection"
#   - "topic:per-track-config"
#   - "per-track-config"
#   - "scope:runtime"
#   - "runtime"
#   - "sonnet-5-5"
# summary: >
#   Tests for the fleet default wake model. With REFLECT_MODEL unset,
#   wake.MODEL is claude-sonnet-5-5; a track with no `model:` key in
#   config.yaml resolves to it, and a track with `model:` keeps its
#   override. Also: DEFAULT_MODEL, _resolve_effective_model, fleet
#   default model, REFLECT_MODEL fallback, per-track model override,
#   claude-sonnet-5-5 default, claude-sonnet-4-6 retired default.
# rationale: >
#   Pins the 2026-12-15 originator decision that non-override tracks run
#   on Sonnet 5.5, and that per-track overrides (Opus trial, Haiku health
#   checks) still win.
# applies: >
#   changing the fleet default model, editing _resolve_effective_model,
#   adding per-track model overrides, debugging which model a wake ran on
# seeded_questions:
#   - "What model does a track without a model override run on?"
#   - "fleet default wake model REFLECT_MODEL fallback"
#   - "Does a per-track model: override beat the default?"
# @scry.entry.end
"""Fleet default wake model + per-track override resolution."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]

# The fleet default is read from its one definition, so a temporary move of
# the whole fleet to another model (2026-12-24, Fable) changes it in one place.
from agent.lib.wake_model import DEFAULT_MODEL as FLEET_DEFAULT  # noqa: E402


def test_default_constant_is_sonnet_5_5() -> None:
    import agent.runtime.wake as wake
    assert wake.DEFAULT_MODEL == FLEET_DEFAULT


def test_model_falls_back_to_sonnet_5_5_without_env(tmp_path: Path) -> None:
    """Fresh interpreter, REFLECT_MODEL unset: MODEL and resolution."""
    no_override = tmp_path / "plain"
    no_override.mkdir()
    (no_override / "config.yaml").write_text("max_instances: 5\n")
    with_override = tmp_path / "opus"
    with_override.mkdir()
    (with_override / "config.yaml").write_text("model: claude-opus-5-5\n")

    env = {k: v for k, v in os.environ.items() if k != "REFLECT_MODEL"}
    code = (
        "import sys; from pathlib import Path\n"
        "import agent.runtime.wake as w\n"
        "print(w.MODEL)\n"
        "print(w._resolve_effective_model(Path(sys.argv[1])))\n"
        "print(w._resolve_effective_model(Path(sys.argv[2])))\n"
    )
    out = subprocess.run(
        [sys.executable, "-c", code, str(no_override), str(with_override)],
        cwd=REPO_ROOT, env=env, capture_output=True, text=True, timeout=120,
    )
    assert out.returncode == 0, out.stderr
    lines = out.stdout.strip().splitlines()[-3:]
    assert lines == [FLEET_DEFAULT, FLEET_DEFAULT, "claude-opus-5-5"]


def test_track_override_preserved(tmp_path: Path, monkeypatch) -> None:
    import agent.runtime.wake as wake
    monkeypatch.setattr(wake, "MODEL", wake.DEFAULT_MODEL)
    (tmp_path / "config.yaml").write_text("model: claude-haiku-5-5\n")
    assert wake._resolve_effective_model(tmp_path) == "claude-haiku-5-5"


def test_track_without_override_gets_default(tmp_path: Path, monkeypatch) -> None:
    import agent.runtime.wake as wake
    monkeypatch.setattr(wake, "MODEL", wake.DEFAULT_MODEL)
    (tmp_path / "config.yaml").write_text("effort: high\n")
    assert wake._resolve_effective_model(tmp_path) == FLEET_DEFAULT
