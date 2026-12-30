"""Tests for the managed PR suite's story selection and runner outputs."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from methodology_framework.check_story_lint import BINDINGS_PATH
from methodology_framework.pr_suite_selector import main, select_pr_suite

LANE = "owner/runway/.github/workflows/suite.yml@v1"
TITLE = "Implement story (PROJ-12)"


def _bindings(repo: Path, mode: str | None, *, lane: str | None = LANE) -> None:
    path = repo / BINDINGS_PATH
    path.parent.mkdir(exist_ok=True)
    settings = {"TEST_FOLDER": "tests/scenarios"}
    if mode is not None:
        settings["TEST_STORY_MODE"] = mode
    if lane is not None:
        settings["RUNWAY_SUITE_LANE"] = lane
    path.write_text(yaml.safe_dump(settings), encoding="utf-8")


def _story(repo: Path, files: str, *, regression: dict[str, str] | None = None) -> None:
    path = repo / "docs/stories/group/my-story.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata: dict[str, object] = {"title": "My story", "jira_key": "PROJ-12"}
    if regression is not None:
        metadata["regression_test"] = regression
    path.write_text(f"---\n{yaml.safe_dump(metadata)}---\n\n## Files\n{files}", encoding="utf-8")


def _select(repo: Path, title: str = TITLE, *, pin: str = LANE) -> dict[str, str]:
    return select_pr_suite(repo, "docs/stories", title, rendered_lane=pin)


@pytest.mark.parametrize("mode", [None, "off", "rules"])
def test_inactive_modes_do_not_select(tmp_path: Path, mode: str | None) -> None:
    _bindings(tmp_path, mode, lane=None)
    _story(tmp_path, "- `tests/scenarios/order.feature` — new\n")
    assert _select(tmp_path, pin="") == {}


def test_missing_bindings_are_off(tmp_path: Path) -> None:
    _story(tmp_path, "- `tests/scenarios/order.feature` — new\n")
    assert _select(tmp_path, pin="") == {}


def test_test_story_selected_by_literal_files_bullet_and_title_key(tmp_path: Path) -> None:
    _bindings(tmp_path, "run")
    _story(tmp_path, "- `tests/scenarios/order.feature` — new\n")
    assert _select(tmp_path) == {
        "story_slug": "my-story",
        "story_kind": "test",
        "scenario_path": "",
        "scenario_name": "",
    }
    assert _select(tmp_path, "Unrelated (PROJ-99)") == {}
    assert _select(tmp_path, "My story") == {}
    path = tmp_path / "docs/stories"
    (path / "group").rename(path / "done")
    assert _select(tmp_path) == {}


@pytest.mark.parametrize("kind", ["scenario", "unit"])
def test_code_story_selection(tmp_path: Path, kind: str) -> None:
    _bindings(tmp_path, "run")
    path = "tests/scenarios/order.feature" if kind == "scenario" else "tests/test_order.py"
    _story(
        tmp_path,
        "- `tests/scenarios-extra/order.feature` — modified\n",
        regression={"kind": kind, "path": path, "name": "Place an order"},
    )
    expected = (
        {
            "story_slug": "my-story",
            "story_kind": "code",
            "scenario_path": path,
            "scenario_name": "Place an order",
        }
        if kind == "scenario"
        else {}
    )
    assert _select(tmp_path) == expected


def test_code_story_without_regression_does_not_select(tmp_path: Path) -> None:
    _bindings(tmp_path, "run")
    _story(tmp_path, "- `src/order.py` — modified\n")
    assert _select(tmp_path) == {}


@pytest.mark.parametrize(
    ("lane", "pin"),
    [(None, ""), (None, LANE), (LANE, ""), (LANE, LANE + "-other")],
)
def test_run_needs_a_matching_materialized_lane(
    tmp_path: Path, lane: str | None, pin: str
) -> None:
    _bindings(tmp_path, "run", lane=lane)
    _story(tmp_path, "- `tests/scenarios/order.feature` — new\n")
    with pytest.raises(ValueError, match="RUNWAY_SUITE_LANE"):
        _select(tmp_path, "Unrelated" if not pin or not lane else TITLE, pin=pin)


def test_cli_emits_one_github_output_with_escaped_scenario(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _bindings(tmp_path, "run")
    path = "tests/scenarios/order.feature"
    name = "Place an order\nwith two lines"
    _story(
        tmp_path,
        "- `src/order.py` — modified\n",
        regression={
            "kind": "scenario",
            "path": path,
            "name": name,
        },
    )
    output = tmp_path / "output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setenv("RENDERED_RUNWAY_SUITE_LANE", LANE)
    args = ["--repo-root", str(tmp_path)]
    assert main([*args, "--pr-title", TITLE]) == 0
    assert main(args) == 0
    selected, unselected = output.read_text(encoding="utf-8").splitlines()
    assert unselected == "selection="
    assert json.loads(selected.removeprefix("selection=")) == {
        "story_slug": "my-story",
        "story_kind": "code",
        "scenario_path": path,
        "scenario_name": name,
    }


def test_cli_missing_lane_fails_without_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _bindings(tmp_path, "run", lane=None)
    output = tmp_path / "output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.delenv("RENDERED_RUNWAY_SUITE_LANE", raising=False)
    assert main(["--repo-root", str(tmp_path)]) == 1
    assert "RUNWAY_SUITE_LANE" in capsys.readouterr().err
    assert not output.exists()
