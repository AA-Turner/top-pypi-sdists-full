# <!-- @scry.entry
# id: code.test-running-version~34c1b626
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:version-stamps"
#   - "version-stamps"
#   - "topic:benchmarks"
#   - "benchmarks"
# summary: >
#   Tests for agent.lib.version.running_version (unit H): checkout
#   pyproject.toml wins over package metadata; no pyproject falls back to
#   metadata; neither gives "unknown" without raising; "v" prefix
#   stripped; the planner estimate stamp and the wakes.tsv version column
#   both carry the function's value. Also: test_version, running version
#   test, estimate_reflect_version test, reflect_version_tag test,
#   version stamp acceptance.
# rationale: >
#   Guards against the planner or wakes.tsv drifting back to a stale
#   version source (installed metadata or the last git tag).
# applies: >
#   changing how the reflect version is read, changing the planner
#   estimate stamp, changing the wakes.tsv version column
# seeded_questions:
#   - "Is running_version tested?"
#   - "test planner estimate_reflect_version stamp"
# @scry.entry.end -->
"""Acceptance tests for unit H: one source for the running reflect version."""
from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

import agent.lib.version as V


def _pyproject(root: Path, name: str = "reflect-mcp", version: str = "9.8.7") -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "pyproject.toml").write_text(
        f'[project]\nname = "{name}"\nversion = "{version}"\n'
    )
    return root


def _metadata_says(monkeypatch: Any, value: str | None) -> None:
    import importlib.metadata as md

    def fake(dist: str) -> str:
        if value is None:
            raise md.PackageNotFoundError(dist)
        return value

    monkeypatch.setattr(md, "version", fake)


# 1 — checkout pyproject wins over metadata
def test_pyproject_wins_over_metadata(tmp_path: Path, monkeypatch: Any) -> None:
    _metadata_says(monkeypatch, "0.8.2")
    assert V._compute(_pyproject(tmp_path)) == "9.8.7"


def test_pyproject_for_other_project_is_ignored(tmp_path: Path, monkeypatch: Any) -> None:
    _metadata_says(monkeypatch, "0.8.2")
    assert V._compute(_pyproject(tmp_path, name="something-else")) == "0.8.2"


# 2 — no pyproject → metadata
def test_no_pyproject_uses_metadata(tmp_path: Path, monkeypatch: Any) -> None:
    _metadata_says(monkeypatch, "1.2.3")
    assert V._compute(tmp_path) == "1.2.3"


# 3 — neither → "unknown", no raise
def test_neither_returns_unknown(tmp_path: Path, monkeypatch: Any) -> None:
    _metadata_says(monkeypatch, None)
    assert V._compute(tmp_path) == "unknown"


def test_broken_pyproject_does_not_raise(tmp_path: Path, monkeypatch: Any) -> None:
    _metadata_says(monkeypatch, None)
    (tmp_path / "pyproject.toml").write_text("this is [not toml")
    assert V._compute(tmp_path) == "unknown"


def test_v_prefix_stripped(tmp_path: Path, monkeypatch: Any) -> None:
    _metadata_says(monkeypatch, "v0.9.33")
    assert V._compute(tmp_path) == "0.9.33"


def test_running_version_in_this_checkout_matches_pyproject() -> None:
    import tomllib

    root = Path(V.__file__).resolve().parents[2]
    expected = tomllib.loads((root / "pyproject.toml").read_text())["project"]["version"]
    V.running_version.cache_clear()
    assert V.running_version() == expected


def test_running_version_is_cached(monkeypatch: Any) -> None:
    V.running_version.cache_clear()
    calls: list[int] = []
    monkeypatch.setattr(V, "_compute", lambda root: calls.append(1) or "1.0.0")
    assert V.running_version() == "1.0.0"
    assert V.running_version() == "1.0.0"
    assert len(calls) == 1
    V.running_version.cache_clear()


# 4 — planner estimate stamp is the function's value
def test_planner_estimate_stamp_is_running_version(tmp_path: Path, monkeypatch: Any) -> None:
    import agent.runtime.dispatch as dispatch

    monkeypatch.setattr(V, "running_version", lambda: "4.5.6")
    project_root = tmp_path / "project"
    (project_root / "agent" / "runtime").mkdir(parents=True)
    (project_root / "agent" / "runtime" / "reflect.env").write_text("")
    db = project_root / ".scry" / "data" / "project.db"
    db.parent.mkdir(parents=True)
    db.touch()  # no database, no planning (rule L29)
    track_dir = tmp_path / "tracks" / "t"
    (track_dir / "inbox").mkdir(parents=True)
    (track_dir / "inbox" / "2026-01-01T00-00-00Z-item.md").write_text(
        "---\nfrom: test\nto: t\nat: 2026-01-01T00:00:00Z\n---\nhi"
    )
    bmk9 = MagicMock()
    bmk9.is_item_linked.return_value = False
    bmk9._is_not_planned.return_value = False
    captured: list[str] = []

    def fake_plan_one_holder(job: Any, runtime: Any) -> Any:
        _model_fn, _planner_model, reflect_version = runtime
        captured.append(reflect_version)
        raise RuntimeError("stop after capture")

    with patch.object(dispatch, "PROJECT_ROOT", project_root), \
         patch.dict("sys.modules", {"agent.runtime.benchmark.bmk9_planning_pass": bmk9}), \
         patch("agent.lib.credentials.bootstrap_reflect_credentials"), \
         patch.object(dispatch, "_reconcile_before_planning", lambda *a, **k: None), \
         patch.object(dispatch, "_plan_one_holder", fake_plan_one_holder):
        dispatch._planning_pass_hook(track_dir, "t", project_root)
    assert captured == ["4.5.6"]


# 5 — wakes.tsv version column is the function's value
def test_wakes_tsv_version_column_is_running_version(monkeypatch: Any) -> None:
    from agent.runtime import wake

    monkeypatch.setattr(V, "running_version", lambda: "7.7.7")
    _commit, version_tag, _sha = wake._capture_version_stamps("reflect-worker")
    assert version_tag == "7.7.7"
