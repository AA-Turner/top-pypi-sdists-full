"""Regression tests for Jira transition discovery."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest

from methodology_framework.jira_discovery import (
    STATUS_NAME_BLOCKED,
    STATUS_NAME_DONE,
    STATUS_NAME_IN_PROGRESS,
    STATUS_NAME_IN_REVIEW,
    STATUS_NAME_READY_FOR_AGENT,
    STATUS_NAME_TO_DO,
    STATUS_NAME_WAITING,
    STATUS_NAME_WONT_DO,
    DiscoveryError,
    discover_transitions,
)

BASE_URL = "https://example.atlassian.net"


def _transition_response() -> dict[str, list[dict[str, str]]]:
    return {
        "transitions": [
            {"name": STATUS_NAME_TO_DO, "id": "11"},
            {"name": STATUS_NAME_READY_FOR_AGENT, "id": "2"},
            {"name": STATUS_NAME_IN_PROGRESS, "id": "21"},
            {"name": STATUS_NAME_IN_REVIEW, "id": "31"},
            {"name": STATUS_NAME_BLOCKED, "id": "3"},
            {"name": STATUS_NAME_WAITING, "id": "5"},
            {"name": STATUS_NAME_DONE, "id": "41"},
            {"name": STATUS_NAME_WONT_DO, "id": "4"},
        ]
    }


def test_discover_transitions_uses_post_search_jql() -> None:
    """Transition discovery must use Jira Cloud's POST /search/jql endpoint."""
    session = MagicMock()

    search_resp = MagicMock()
    search_resp.raise_for_status = MagicMock()
    search_resp.json.return_value = {"issues": [{"key": "METH-1"}]}

    transitions_resp = MagicMock()
    transitions_resp.raise_for_status = MagicMock()
    transitions_resp.json.return_value = _transition_response()

    def _post(url: str, json: dict[str, Any]) -> MagicMock:  # noqa: A002
        assert url == f"{BASE_URL}/rest/api/3/search/jql"
        assert json == {"jql": "project=METH", "fields": ["key"], "maxResults": 1}
        return search_resp

    def _get(url: str) -> MagicMock:
        assert url == f"{BASE_URL}/rest/api/3/issue/METH-1/transitions"
        return transitions_resp

    session.post.side_effect = _post
    session.get.side_effect = _get

    transitions = discover_transitions(session, BASE_URL, "METH")

    assert transitions[STATUS_NAME_READY_FOR_AGENT] == "2"
    assert transitions[STATUS_NAME_WONT_DO] == "4"
    session.post.assert_called_once()
    session.get.assert_called_once()


def _mock_session(response: dict[str, list[dict[str, str]]]) -> MagicMock:
    session = MagicMock()
    session.post.return_value.json.return_value = {"issues": [{"key": "METH-1"}]}
    session.get.return_value.json.return_value = response
    return session


def test_discovers_transitions_ignoring_case() -> None:
    response = _transition_response()
    for transition in response["transitions"]:
        if transition["name"] == STATUS_NAME_WONT_DO:
            transition["name"] = "Won't Do"

    result = discover_transitions(_mock_session(response), BASE_URL, "METH")

    assert result[STATUS_NAME_WONT_DO] == "4"
    assert "Won't Do" not in result


def test_raises_on_transition_case_collision() -> None:
    response = _transition_response()
    response["transitions"].append({"name": "Won't Do", "id": "99"})
    with pytest.raises(DiscoveryError) as exc_info:
        discover_transitions(_mock_session(response), BASE_URL, "METH")
    message = str(exc_info.value)
    assert "Won't do" in message and "id=4" in message
    assert "Won't Do" in message and "id=99" in message


def test_empty_transition_list_names_all_missing_transitions_in_order() -> None:
    with pytest.raises(DiscoveryError) as exc_info:
        discover_transitions(_mock_session({"transitions": []}), BASE_URL, "METH")
    assert str(exc_info.value) == (
        "Project METH's workflow is missing required transition(s): "
        "Blocked, Done, In Progress, In Review, Ready for AI agent, To Do, Waiting, Won't do. "
        "Run 'methodology-framework bootstrap-jira --verify --project-key=METH' "
        "to identify the gaps."
    )
