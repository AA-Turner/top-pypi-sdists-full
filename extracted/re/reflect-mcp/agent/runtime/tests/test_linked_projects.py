# @scry.entry id: code.linked-projects-tests~3c91d847 kind: code status: active weight: 0.6 tags: ["scope:tests", "topic:tests", "topic:multi-project", "multi-project", "linked-projects", "phase-2"] summary: "Regression tests for agent/runtime/lib/linked_projects.py. Covers orchestrator-first ordering, dedup, broken symlink skipping, include_orchestrator=False, and REFLECT_REFLECTION_ROOT env override. Also: linked-projects tests, each_linked_project_root tests, cross-project aggregation tests, phase-2 regression." rationale: "Locks the helper contract so future refactors of read-mirror / dashboard / dispatcher can rely on a stable cross-project iterator." applies: "modifying linked_projects.py, debugging cross-project aggregation, adding a new aggregation consumer" seeded_questions: ["How is each_linked_project_root tested?", "linked_projects.py regression test", "test broken symlink handling cross-project"]
"""Unit tests for agent.runtime.lib.linked_projects."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from agent.runtime.lib import linked_projects


def _make_project(root: Path, name: str) -> Path:
    p = root / name
    (p / "agent" / "runtime" / "tracks").mkdir(parents=True)
    return p


def _link(reflection: Path, project: Path) -> Path:
    projects = reflection / "agent" / "projects"
    projects.mkdir(parents=True, exist_ok=True)
    link = projects / project.name
    link.symlink_to(project)
    return link


@pytest.fixture
def reflection_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A standalone reflection tree with two linked projects + a broken link."""
    reflection = tmp_path / "reflection"
    (reflection / "agent" / "projects").mkdir(parents=True)

    p1 = _make_project(tmp_path, "alpha")
    p2 = _make_project(tmp_path, "beta")
    _link(reflection, p1)
    _link(reflection, p2)

    # broken symlink
    (reflection / "agent" / "projects" / "ghost").symlink_to(
        tmp_path / "does-not-exist"
    )

    monkeypatch.setenv("REFLECT_REFLECTION_ROOT", str(reflection))
    return reflection


def test_orchestrator_first(reflection_root: Path) -> None:
    roots = linked_projects.linked_project_roots()
    assert roots[0] == reflection_root.resolve(), \
        "reflection root must be first"


def test_includes_linked_projects(reflection_root: Path) -> None:
    roots = linked_projects.linked_project_roots()
    names = {p.name for p in roots}
    assert "alpha" in names
    assert "beta" in names


def test_skips_broken_symlinks(reflection_root: Path, capsys: pytest.CaptureFixture) -> None:
    roots = linked_projects.linked_project_roots()
    names = {p.name for p in roots}
    assert "ghost" not in names
    captured = capsys.readouterr()
    assert "ghost" in captured.err


def test_dedup_when_link_resolves_to_orchestrator(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    reflection = tmp_path / "reflection"
    (reflection / "agent" / "projects").mkdir(parents=True)
    # Link to reflection itself
    (reflection / "agent" / "projects" / "self").symlink_to(reflection)
    monkeypatch.setenv("REFLECT_REFLECTION_ROOT", str(reflection))

    roots = linked_projects.linked_project_roots()
    assert roots.count(reflection.resolve()) == 1, "must dedup"


def test_include_orchestrator_false(reflection_root: Path) -> None:
    roots = linked_projects.linked_project_roots(include_orchestrator=False)
    assert reflection_root.resolve() not in roots


def test_explicit_reflection_root_arg(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    reflection = tmp_path / "explicit"
    (reflection / "agent" / "projects").mkdir(parents=True)
    monkeypatch.delenv("REFLECT_REFLECTION_ROOT", raising=False)
    roots = linked_projects.linked_project_roots(reflection_root=reflection)
    assert roots == [reflection.resolve()]


def test_each_is_iterator(reflection_root: Path) -> None:
    it = linked_projects.each_linked_project_root()
    # Lazy iterator: next() yields orchestrator first
    first = next(it)
    assert first == reflection_root.resolve()
