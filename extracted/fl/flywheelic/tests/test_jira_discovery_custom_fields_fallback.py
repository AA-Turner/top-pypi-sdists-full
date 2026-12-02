"""Regression tests for custom-field discovery fallback behavior."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from methodology_framework.jira_discovery import (
    FIELD_NAME_AGENT_ESTIMATE,
    FIELD_NAME_REQUIREMENT_IDS,
    FIELD_NAME_STORY_FILE,
    DiscoveryError,
    discover_custom_fields,
)

BASE_URL = "https://example.atlassian.net"


def test_project_scope_key_matches_without_project_id_lookup() -> None:
    """scope.project.key can resolve team-managed fields without /project lookup."""
    fields = [
        {
            "id": "customfield_201",
            "name": FIELD_NAME_STORY_FILE,
            "scope": {"type": "PROJECT", "project": {"key": "METH"}},
        },
        {
            "id": "customfield_202",
            "name": FIELD_NAME_REQUIREMENT_IDS,
            "scope": {"type": "PROJECT", "project": {"key": "METH"}},
        },
        {
            "id": "customfield_203",
            "name": FIELD_NAME_AGENT_ESTIMATE,
            "scope": {"type": "PROJECT", "project": {"key": "METH"}},
        },
    ]
    session = MagicMock()

    def _get(url: str) -> MagicMock:
        resp = MagicMock()
        if url.endswith("/field"):
            resp.raise_for_status = MagicMock()
            resp.json.return_value = fields
            return resp
        raise AssertionError("project id lookup should not be required")

    session.get.side_effect = _get

    result = discover_custom_fields(session, BASE_URL, "METH")

    assert result[FIELD_NAME_STORY_FILE] == "customfield_201"
    assert result[FIELD_NAME_REQUIREMENT_IDS] == "customfield_202"
    assert result[FIELD_NAME_AGENT_ESTIMATE] == "customfield_203"


def test_project_id_lookup_404_does_not_block_unambiguous_field_resolution() -> None:
    """A masked /project 404 should not block unambiguous field candidates."""
    fields = [
        {
            "id": "customfield_101",
            "name": FIELD_NAME_STORY_FILE,
            "scope": {"type": "PROJECT", "project": {"id": "12561"}},
        },
        {
            "id": "customfield_102",
            "name": FIELD_NAME_REQUIREMENT_IDS,
            "scope": {"type": "PROJECT", "project": {"id": "12561"}},
        },
        {
            "id": "customfield_103",
            "name": FIELD_NAME_AGENT_ESTIMATE,
            "scope": {"type": "PROJECT", "project": {"id": "12561"}},
        },
    ]
    session = MagicMock()

    def _get(url: str) -> MagicMock:
        resp = MagicMock()
        if url.endswith("/field"):
            resp.raise_for_status = MagicMock()
            resp.json.return_value = fields
            return resp
        if "/project/" in url:
            resp.raise_for_status.side_effect = RuntimeError("404 Not Found")
            resp.json.return_value = {}
            return resp
        raise AssertionError(f"unexpected GET {url}")

    session.get.side_effect = _get

    result = discover_custom_fields(session, BASE_URL, "METH")

    assert result[FIELD_NAME_STORY_FILE] == "customfield_101"
    assert result[FIELD_NAME_REQUIREMENT_IDS] == "customfield_102"
    assert result[FIELD_NAME_AGENT_ESTIMATE] == "customfield_103"


def test_unconfirmed_project_scope_falls_back_to_unique_candidates() -> None:
    """PROJECT-scoped fields can resolve when Jira omits scope.project key/id."""
    fields = [
        {
            "id": "customfield_301",
            "name": FIELD_NAME_STORY_FILE,
            "scope": {"type": "PROJECT", "project": {}},
        },
        {
            "id": "customfield_302",
            "name": FIELD_NAME_REQUIREMENT_IDS,
            "scope": {"type": "PROJECT", "project": {"name": "METH"}},
        },
        {
            "id": "customfield_303",
            "name": FIELD_NAME_AGENT_ESTIMATE,
            "scope": {"type": "PROJECT", "project": {"self": f"{BASE_URL}/project/12561"}},
        },
    ]
    session = MagicMock()

    def _get(url: str) -> MagicMock:
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        if url.endswith("/field"):
            resp.json.return_value = fields
            return resp
        if "/project/" in url:
            resp.json.return_value = {"id": "12561"}
            return resp
        raise AssertionError(f"unexpected GET {url}")

    session.get.side_effect = _get

    result = discover_custom_fields(session, BASE_URL, "METH")

    assert result[FIELD_NAME_STORY_FILE] == "customfield_301"
    assert result[FIELD_NAME_REQUIREMENT_IDS] == "customfield_302"
    assert result[FIELD_NAME_AGENT_ESTIMATE] == "customfield_303"


def test_story_create_metadata_resolves_when_global_field_endpoint_omits_fields() -> None:
    fields = {
        "customfield_401": {"name": FIELD_NAME_STORY_FILE},
        "customfield_402": {"name": FIELD_NAME_REQUIREMENT_IDS},
        "customfield_403": {"name": FIELD_NAME_AGENT_ESTIMATE},
    }
    session = MagicMock()

    def _get(url: str) -> MagicMock:
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        if "/issue/createmeta/" in url:
            resp.json.return_value = {"fields": fields}
            return resp
        if url.endswith("/field"):
            resp.json.return_value = []
            return resp
        raise AssertionError(f"unexpected GET {url}")

    session.get.side_effect = _get

    result = discover_custom_fields(
        session,
        BASE_URL,
        "METH",
        story_issue_type_id="10004",
    )

    assert result[FIELD_NAME_STORY_FILE] == "customfield_401"
    assert result[FIELD_NAME_REQUIREMENT_IDS] == "customfield_402"
    assert result[FIELD_NAME_AGENT_ESTIMATE] == "customfield_403"
    assert not any(call.args[0].endswith("/field") for call in session.get.call_args_list)


def test_missing_field_error_includes_create_metadata_and_field_candidates() -> None:
    create_metadata_fields = {
        "customfield_501": {"name": "Story URL"},
        "customfield_502": {"name": FIELD_NAME_REQUIREMENT_IDS},
        "customfield_503": {"name": FIELD_NAME_AGENT_ESTIMATE},
    }
    field_endpoint_fields = [
        {
            "id": "customfield_601",
            "name": "Story File Legacy",
            "scope": {"type": "PROJECT", "project": {"key": "METH", "id": "12561"}},
        }
    ]
    session = MagicMock()

    def _get(url: str) -> MagicMock:
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        if "/issue/createmeta/" in url:
            resp.json.return_value = {"fields": create_metadata_fields}
            return resp
        if url.endswith("/field"):
            resp.json.return_value = field_endpoint_fields
            return resp
        raise AssertionError(f"unexpected GET {url}")

    session.get.side_effect = _get

    with pytest.raises(DiscoveryError) as exc_info:
        discover_custom_fields(
            session,
            BASE_URL,
            "METH",
            story_issue_type_id="10004",
        )

    message = str(exc_info.value)
    assert "Visible Story create metadata fields:" in message
    assert "name='Story URL'" in message
    assert "id=customfield_501" in message
    assert "Visible /field candidates:" in message
    assert "name='Story File Legacy'" in message
    assert "id=customfield_601" in message
    assert "project.key=METH" in message
