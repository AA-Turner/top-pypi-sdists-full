"""Regression tests: a dependency unkeyed on ``main`` resolves through the prefetch (METH-199).

A ticket's key reaches its story file one merged writeback PR after the ticket exists, so
a dependent filed inside that window saw its dependency as unresolvable and was parked in
Waiting (``invoice-cloud/backstage``, sync run 42591921153: the dependent CTWR-149 parked
behind CTWR-148, already Done). The run's project prefetch already carries every ticket's
Story File URL; ``backfill_dependency_keys_from_index`` resolves the dependency from it.
"""

from __future__ import annotations

import logging
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from methodology_framework.jira_client import JiraClient
from methodology_framework.jira_discovery import JiraShape
from methodology_framework.jira_sync import (
    StatusIndex,
    SyncAction,
    desired_dependency_links,
    determine_transition,
    reconcile_waiting_set,
    run_sync_passes,
)
from methodology_framework.story_model import DEFAULT_PHASE_REGEX, StoryMeta
from methodology_framework.story_parser import build_story_file_url

_SYNC_MOD = "methodology_framework.jira_sync"

_TEST_SHAPE = JiraShape(
    project_key="METH",
    cf_story_file="customfield_10073",
    cf_requirement_ids="customfield_10141",
    cf_agent_estimate="customfield_10074",
    status_to_do="10000",
    status_ready_for_agent="10070",
    status_in_progress="10001",
    status_in_review="10002",
    status_waiting="10137",
    status_blocked="10103",
    status_done="10003",
    status_wont_do="10104",
    transition_to_do="11",
    transition_ready_for_agent="2",
    transition_in_progress="21",
    transition_in_review="31",
    transition_blocked="3",
    transition_wont_do="4",
    transition_waiting="5",
    transition_done="41",
    link_type_blocks="10000",
    issue_type_story="10004",
    issue_type_subtask="10002",
    issue_type_epic="10000",
    project_style="company-managed",
)

_REPO_URL = "https://github.com/invoice-cloud/Flywheel"
_REPO_ROOT = Path("/fake")
_STORIES_DIR = _REPO_ROOT / "docs" / "stories"

_DEP = "chart-security-context"
_DEPENDENT = "chart-run-as-non-root"


def _story(
    slug: str,
    *,
    jira_key: str | None = None,
    depends_on: list[str] | None = None,
    labels: list[str] | None = None,
) -> StoryMeta:
    return StoryMeta(
        slug=slug,
        path=_STORIES_DIR / "stories" / f"{slug}.md",
        title=slug.replace("-", " ").title(),
        story_type="task",
        labels=labels or [],
        requirements=["REQ-1"],
        depends_on=depends_on or [],
        parent=None,
        tasks=[],
        estimate="4h",
        jira_key=jira_key,
        body="Body",
    )


def _story_url(story: StoryMeta) -> str:
    return build_story_file_url(story, _REPO_URL, _REPO_ROOT)


def _client(*, dry_run: bool = False) -> MagicMock:
    mc = MagicMock(spec=JiraClient)
    mc.dry_run = dry_run
    mc.project_key = "METH"
    mc.shape = _TEST_SHAPE
    mc.get_issue_status.side_effect = lambda key: _TEST_SHAPE.status_to_do
    return mc


def _corpus(*, dep_key: str | None = None) -> tuple[StoryMeta, dict[str, StoryMeta]]:
    dependency = _story(_DEP, jira_key=dep_key)
    dependent = _story(_DEPENDENT, jira_key="METH-2", depends_on=[_DEP])
    return dependent, {dependency.slug: dependency, dependent.slug: dependent}


def _index(all_stories: dict[str, StoryMeta], *, dep_status: str | None = None) -> StatusIndex:
    return StatusIndex(
        statuses={
            "METH-1": dep_status or _TEST_SHAPE.status_done,
            "METH-2": _TEST_SHAPE.status_waiting,
        },
        story_file_urls={
            "METH-1": _story_url(all_stories[_DEP]),
            "METH-2": _story_url(all_stories[_DEPENDENT]),
        },
    )


def test_update_pass_promotes_a_dependent_whose_dependency_is_unkeyed_in_its_file() -> None:
    dependent, all_stories = _corpus()
    index = _index(all_stories)
    client = _client()
    actions: list[SyncAction] = []

    with patch(f"{_SYNC_MOD}.prefetch_issue_links", return_value={}):
        run_sync_passes(
            [dependent],
            all_stories,
            client,
            actions,
            _TEST_SHAPE,
            _REPO_URL,
            _REPO_ROOT,
            _STORIES_DIR,
            DEFAULT_PHASE_REGEX,
            status_index=index,
        )

    transitions = [a for a in actions if a.slug == _DEPENDENT and a.action == "transition"]
    assert [a.details["transition_id"] for a in transitions] == [
        _TEST_SHAPE.transition_ready_for_agent
    ], [(a.action, a.details) for a in actions if a.slug == _DEPENDENT]
    client.transition_issue.assert_any_call("METH-2", _TEST_SHAPE.transition_ready_for_agent)
    assert desired_dependency_links(dependent, all_stories) == {"METH-1"}


def test_reconcile_sweep_promotes_a_waiting_dependent_whose_dependency_is_unkeyed_in_its_file():
    dependent, all_stories = _corpus()
    index = _index(all_stories)
    client = _client()
    client.search_waiting_issues_with_story_file.return_value = [("METH-2", _story_url(dependent))]
    actions: list[SyncAction] = []

    reconcile_waiting_set(
        all_stories,
        client,
        actions,
        _TEST_SHAPE,
        _REPO_URL,
        _REPO_ROOT,
        status_index=index,
    )

    sweep = [a for a in actions if a.action.startswith("reconcile_")]
    assert [(a.action, a.slug) for a in sweep] == [("reconcile_promoted", _DEPENDENT)], [
        (a.action, a.details) for a in sweep
    ]
    client.transition_issue.assert_called_once_with(
        "METH-2", _TEST_SHAPE.transition_ready_for_agent
    )


def test_determine_transition_names_the_hold_reason(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger=_SYNC_MOD)

    dependent, all_stories = _corpus()
    determine_transition(
        dependent, all_stories, _client(), _TEST_SHAPE, status_index=_index(all_stories)
    )
    assert "Holding METH-2 in Waiting — dep_unresolved:chart-security-context" in caplog.text

    caplog.clear()
    dependent, all_stories = _corpus(dep_key="METH-1")
    determine_transition(
        dependent,
        all_stories,
        _client(),
        _TEST_SHAPE,
        status_index=_index(all_stories, dep_status=_TEST_SHAPE.status_to_do),
    )
    assert "Holding METH-2 in Waiting — dep_not_done:chart-security-context" in caplog.text
