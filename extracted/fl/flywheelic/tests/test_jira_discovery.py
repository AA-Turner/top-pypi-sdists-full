"""Tests for jira_discovery.py.

Unit tests with mocked HTTP responses (VCR-style: response shapes match
real SCRUM project API responses from icpipeline.atlassian.net).
"""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from methodology_framework.jira_discovery import (
    FIELD_NAME_AGENT_ESTIMATE,
    FIELD_NAME_REQUIREMENT_IDS,
    FIELD_NAME_STORY_FILE,
    ISSUE_TYPE_NAME_STORY,
    ISSUE_TYPE_NAME_SUBTASK,
    LINK_TYPE_NAME_BLOCKS,
    STATUS_NAME_BLOCKED,
    STATUS_NAME_DONE,
    STATUS_NAME_IN_PROGRESS,
    STATUS_NAME_IN_REVIEW,
    STATUS_NAME_READY_FOR_AGENT,
    STATUS_NAME_TO_DO,
    STATUS_NAME_WAITING,
    DiscoveryError,
    JiraShape,
    discover_custom_fields,
    discover_issue_types,
    discover_jira_shape,
    discover_link_types,
    discover_statuses,
)

_DISC_MOD = "methodology_framework.jira_discovery"

# Fake transitions map matching the spec's YAML structure
_FAKE_TRANSITIONS = {
    STATUS_NAME_TO_DO: "11",
    STATUS_NAME_READY_FOR_AGENT: "2",
    STATUS_NAME_IN_PROGRESS: "21",
    STATUS_NAME_IN_REVIEW: "31",
    STATUS_NAME_BLOCKED: "3",
    "Won't do": "4",
    STATUS_NAME_WAITING: "5",
    STATUS_NAME_DONE: "41",
}


# ---------------------------------------------------------------------------
# VCR-style response fixtures (shapes match real SCRUM project responses)
# ---------------------------------------------------------------------------

FIELDS_RESPONSE = [
    {"id": "summary", "name": "Summary"},
    {"id": "customfield_10073", "name": "Story File"},
    {"id": "customfield_10141", "name": "Requirement IDs"},
    {"id": "customfield_10074", "name": "Agent Estimate"},
    {"id": "customfield_10999", "name": "Unrelated Field"},
]

STATUSES_RESPONSE = [
    {
        "name": "Story",
        "statuses": [
            {"id": "10000", "name": "To Do"},
            {"id": "10070", "name": "Ready for AI agent"},
            {"id": "10001", "name": "In Progress"},
            {"id": "10002", "name": "In Review"},
            {"id": "10137", "name": "Waiting"},
            {"id": "10103", "name": "Blocked"},
            {"id": "10003", "name": "Done"},
            {"id": "10104", "name": "Won't do"},
        ],
    },
]

LINK_TYPES_RESPONSE = {
    "issueLinkTypes": [
        {"id": "10000", "name": "Blocks"},
        {"id": "10001", "name": "Cloners"},
        {"id": "10003", "name": "Relates"},
    ],
}

ISSUE_TYPES_RESPONSE = [
    {"id": "10004", "name": "Story"},
    {"id": "10002", "name": "Sub-task"},
    {"id": "10001", "name": "Task"},
    {"id": "10000", "name": "Epic"},
]


def _mock_session(
    *,
    fields: list[dict[str, Any]] | None = None,
    statuses: list[dict[str, Any]] | None = None,
    link_types: dict[str, Any] | None = None,
    issue_types: list[dict[str, Any]] | None = None,
) -> MagicMock:
    """Build a mock requests.Session whose .get() returns VCR data."""
    session = MagicMock()

    def _get(url: str) -> MagicMock:
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        if url.endswith("/field"):
            resp.json.return_value = fields or FIELDS_RESPONSE
        elif "/project/" in url and url.endswith("/statuses"):
            resp.json.return_value = statuses or STATUSES_RESPONSE
        elif url.endswith("/issueLinkType"):
            resp.json.return_value = link_types or LINK_TYPES_RESPONSE
        elif "/project/" in url:
            # Project endpoint returns the project object with embedded issueTypes.
            # (v0.3.3 switched discover_issue_types from the global /issuetype
            # endpoint to the project-scoped /project/{key} endpoint to fix
            # cross-project ID collisions.)
            resp.json.return_value = {
                "id": "12561",
                "issueTypes": issue_types or ISSUE_TYPES_RESPONSE,
            }
        return resp

    session.get = _get
    return session


BASE_URL = "https://icpipeline.atlassian.net"


# ---------------------------------------------------------------------------
# discover_custom_fields
# ---------------------------------------------------------------------------


class TestDiscoverCustomFields:
    def test_discovers_all_required_fields(self) -> None:
        session = _mock_session()
        result = discover_custom_fields(session, BASE_URL, "SCRUM")
        assert result[FIELD_NAME_STORY_FILE] == "customfield_10073"
        assert result[FIELD_NAME_REQUIREMENT_IDS] == "customfield_10141"
        assert result[FIELD_NAME_AGENT_ESTIMATE] == "customfield_10074"

    def test_raises_on_missing_field(self) -> None:
        fields = [f for f in FIELDS_RESPONSE if f["name"] != "Story File"]
        session = _mock_session(fields=fields)
        with pytest.raises(DiscoveryError, match="Story File"):
            discover_custom_fields(session, BASE_URL, "SCRUM")

    def test_missing_custom_field_error_includes_visible_candidates(self) -> None:
        fields: list[dict[str, Any]] = [
            {"id": "summary", "name": "Story File Summary"},
            {
                "id": "customfield_20001",
                "name": "Story File Path",
                "scope": {
                    "type": "PROJECT",
                    "project": {"key": "METH", "id": "12561", "name": "Methodology"},
                },
            },
            {
                "id": "plugin-story-file",
                "name": "Story File Alias",
                "schema": {"custom": "com.example.story-file"},
            },
            {"id": "customfield_20002", "name": "Requirement IDs"},
            {"id": "customfield_20003", "name": "Agent Estimate"},
        ]
        session = _mock_session(fields=fields)

        with pytest.raises(DiscoveryError) as exc_info:
            discover_custom_fields(session, BASE_URL, "METH")

        message = str(exc_info.value)
        assert "Visible Story create metadata fields: <none>" in message
        assert "Visible /field candidates:" in message
        assert "name='Story File Path'" in message
        assert "id=customfield_20001" in message
        assert "scope.type=PROJECT" in message
        assert "project.key=METH" in message
        assert "project.id=12561" in message
        assert "project.name=Methodology" in message
        assert "name='Story File Alias'" in message
        assert "id=plugin-story-file" in message
        assert "Story File Summary" not in message


# ---------------------------------------------------------------------------
# discover_statuses
# ---------------------------------------------------------------------------


class TestDiscoverStatuses:
    def test_discovers_all_required_statuses(self) -> None:
        session = _mock_session()
        result = discover_statuses(session, BASE_URL, "SCRUM")
        assert result["To Do"] == "10000"
        assert result["Done"] == "10003"
        assert result["Won't do"] == "10104"
        assert result["Blocked"] == "10103"

    def test_discovers_statuses_ignoring_case(self) -> None:
        statuses = [
            {
                "name": "Story",
                "statuses": [
                    {**status, "name": "Won't Do"} if status["name"] == "Won't do" else status
                    for status in STATUSES_RESPONSE[0]["statuses"]
                ],
            },
            {"name": "Task", "statuses": [{"id": "10104", "name": "Won't Do"}]},
        ]
        session = _mock_session(statuses=statuses)
        result = discover_statuses(session, BASE_URL, "SCRUM")
        assert result["Won't do"] == "10104"
        assert "Won't Do" not in result

    def test_raises_on_case_collision(self) -> None:
        statuses = [
            *STATUSES_RESPONSE,
            {"name": "Task", "statuses": [{"id": "10268", "name": "Won't Do"}]},
        ]
        session = _mock_session(statuses=statuses)
        with pytest.raises(DiscoveryError) as exc_info:
            discover_statuses(session, BASE_URL, "SCRUM")
        message = str(exc_info.value)
        assert "Won't do" in message and "10104" in message
        assert "Won't Do" in message and "10268" in message

    def test_raises_on_empty_status_list(self) -> None:
        session = _mock_session(statuses=[{"name": "Story", "statuses": []}])
        with pytest.raises(DiscoveryError) as exc_info:
            discover_statuses(session, BASE_URL, "SCRUM")
        assert str(exc_info.value) == (
            "Required status 'To Do' not found in Jira project SCRUM; "
            "run 'methodology-framework bootstrap-jira --verify --project-key=SCRUM' "
            "to identify the gap."
        )

    def test_raises_on_missing_status(self) -> None:
        statuses = [
            {
                "name": "Story",
                "statuses": [
                    {"id": "10000", "name": "To Do"},
                ],
            },
        ]
        session = _mock_session(statuses=statuses)
        with pytest.raises(DiscoveryError, match="Ready for AI agent"):
            discover_statuses(session, BASE_URL, "SCRUM")


# ---------------------------------------------------------------------------
# discover_link_types
# ---------------------------------------------------------------------------


class TestDiscoverLinkTypes:
    def test_discovers_blocks(self) -> None:
        session = _mock_session()
        result = discover_link_types(session, BASE_URL, "SCRUM")
        assert result[LINK_TYPE_NAME_BLOCKS] == "10000"

    def test_raises_on_missing_blocks(self) -> None:
        link_types = {
            "issueLinkTypes": [
                {"id": "10001", "name": "Cloners"},
            ],
        }
        session = _mock_session(link_types=link_types)
        with pytest.raises(DiscoveryError, match="Blocks"):
            discover_link_types(session, BASE_URL, "SCRUM")


# ---------------------------------------------------------------------------
# discover_issue_types
# ---------------------------------------------------------------------------


class TestDiscoverIssueTypes:
    def test_discovers_story_and_subtask_from_create_metadata(self) -> None:
        session = MagicMock()

        def _get(url: str) -> MagicMock:
            resp = MagicMock()
            resp.raise_for_status = MagicMock()
            if url.endswith("/issue/createmeta/METH/issuetypes"):
                resp.json.return_value = {
                    "values": [
                        {"id": "10004", "name": "Story"},
                        {"id": "10042", "name": "Subtask"},
                    ]
                }
                return resp
            if url.endswith("/project/METH"):
                raise AssertionError("/project/METH should not be required")
            raise AssertionError(f"unexpected GET {url}")

        session.get.side_effect = _get

        result = discover_issue_types(session, BASE_URL, "METH")

        assert result[ISSUE_TYPE_NAME_STORY] == "10004"
        assert result[ISSUE_TYPE_NAME_SUBTASK] == "10042"
        assert result["Subtask"] == "10042"
        assert not any("/project/METH" in call.args[0] for call in session.get.call_args_list)

    def test_falls_back_to_project_when_create_metadata_empty(self) -> None:
        session = MagicMock()

        def _get(url: str) -> MagicMock:
            resp = MagicMock()
            resp.raise_for_status = MagicMock()
            if url.endswith("/issue/createmeta/METH/issuetypes"):
                resp.json.return_value = {"issueTypes": []}
                return resp
            if url.endswith("/project/METH"):
                resp.json.return_value = {
                    "issueTypes": [
                        {"id": "10004", "name": "Story"},
                        {"id": "10002", "name": "Sub-task"},
                    ]
                }
                return resp
            raise AssertionError(f"unexpected GET {url}")

        session.get.side_effect = _get

        result = discover_issue_types(session, BASE_URL, "METH")

        assert result[ISSUE_TYPE_NAME_STORY] == "10004"
        assert result[ISSUE_TYPE_NAME_SUBTASK] == "10002"

    def test_raises_clear_error_when_create_metadata_and_project_fail(self) -> None:
        session = MagicMock()

        def _get(url: str) -> MagicMock:
            resp = MagicMock()
            if url.endswith("/issue/createmeta/METH/issuetypes"):
                resp.raise_for_status.side_effect = RuntimeError("404 create metadata")
                return resp
            if url.endswith("/project/METH"):
                resp.raise_for_status.side_effect = RuntimeError("404 project")
                return resp
            raise AssertionError(f"unexpected GET {url}")

        session.get.side_effect = _get

        with pytest.raises(DiscoveryError) as exc_info:
            discover_issue_types(session, BASE_URL, "METH")

        message = str(exc_info.value)
        assert "create metadata issue types" in message
        assert "/project/METH" in message
        assert "Story" in message
        assert "Sub-task" in message

    def test_discovers_story_and_subtask(self) -> None:
        session = _mock_session()
        result = discover_issue_types(session, BASE_URL, "SCRUM")
        assert result[ISSUE_TYPE_NAME_STORY] == "10004"
        assert result[ISSUE_TYPE_NAME_SUBTASK] == "10002"

    def test_tolerates_modern_subtask_alias_no_hyphen(self) -> None:
        """Atlassian's modern UI defaults to 'Subtask' (no hyphen) for newly
        provisioned projects. Discovery shall accept either spelling and
        canonicalize to ISSUE_TYPE_NAME_SUBTASK so downstream code uses one
        stable key."""
        issue_types = [
            {"id": "10004", "name": "Story"},
            {"id": "10042", "name": "Subtask"},  # modern Atlassian default
            {"id": "10001", "name": "Task"},
        ]
        session = _mock_session(issue_types=issue_types)
        result = discover_issue_types(session, BASE_URL, "SCRUM")
        assert result[ISSUE_TYPE_NAME_STORY] == "10004"
        # Canonical key resolves to the modern-spelling ID:
        assert result[ISSUE_TYPE_NAME_SUBTASK] == "10042"
        # Original spelling also present in the map (we didn't remove it):
        assert result["Subtask"] == "10042"

    def test_raises_on_missing_subtask(self) -> None:
        issue_types = [
            {"id": "10004", "name": "Story"},
            {"id": "10001", "name": "Task"},
        ]
        session = _mock_session(issue_types=issue_types)
        with pytest.raises(DiscoveryError, match="Sub-task"):
            discover_issue_types(session, BASE_URL, "SCRUM")


# ---------------------------------------------------------------------------
# discover_jira_shape (orchestrator)
# ---------------------------------------------------------------------------


class TestDiscoverJiraShape:
    def test_returns_populated_shape(self) -> None:
        session = _mock_session()
        with patch(f"{_DISC_MOD}.discover_transitions", return_value=_FAKE_TRANSITIONS):
            shape = discover_jira_shape(session, BASE_URL, "SCRUM")
        assert isinstance(shape, JiraShape)
        assert shape.project_key == "SCRUM"
        assert shape.cf_story_file == "customfield_10073"
        assert shape.status_done == "10003"
        assert shape.link_type_blocks == "10000"
        assert shape.issue_type_story == "10004"

    def test_protected_statuses_property(self) -> None:
        session = _mock_session()
        with patch(f"{_DISC_MOD}.discover_transitions", return_value=_FAKE_TRANSITIONS):
            shape = discover_jira_shape(session, BASE_URL, "SCRUM")
        assert shape.status_done in shape.protected_statuses
        assert shape.status_wont_do in shape.protected_statuses
        assert shape.status_blocked in shape.protected_statuses
        assert shape.status_waiting not in shape.protected_statuses

    def test_fail_fast_on_missing_field(self) -> None:
        fields = [f for f in FIELDS_RESPONSE if f["name"] != "Agent Estimate"]
        session = _mock_session(fields=fields)
        with pytest.raises(DiscoveryError, match="Agent Estimate"):
            discover_jira_shape(session, BASE_URL, "SCRUM")


# ---------------------------------------------------------------------------
# discover_custom_fields — team-managed (project-scoped) field resolution
# Regression: /rest/api/3/field is global; team-managed projects produce
# same-named fields per project. Resolver must pick the field scoped to THIS
# project and never a colliding field from another project.
# ---------------------------------------------------------------------------


def _mock_session_scoped(
    fields: list[dict[str, Any]],
    project_id: str = "12561",
) -> MagicMock:
    session = MagicMock()

    def _get(url: str) -> MagicMock:
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        if url.endswith("/field"):
            resp.json.return_value = fields
        elif "/project/" in url and url.endswith("/statuses"):
            resp.json.return_value = STATUSES_RESPONSE
        elif url.endswith("/issueLinkType"):
            resp.json.return_value = LINK_TYPES_RESPONSE
        elif "/project/" in url:
            resp.json.return_value = {"id": project_id, "issueTypes": ISSUE_TYPES_RESPONSE}
        return resp

    session.get = _get
    return session


class TestDiscoverCustomFieldsProjectScoped:
    def test_picks_field_scoped_to_this_project_over_collision(self) -> None:
        fields = [
            {
                "id": "customfield_999",
                "name": "Story File",
                "scope": {"type": "PROJECT", "project": {"id": "99999"}},
            },
            {
                "id": "customfield_101",
                "name": "Story File",
                "scope": {"type": "PROJECT", "project": {"id": "12561"}},
            },
            {
                "id": "customfield_102",
                "name": "Requirement IDs",
                "scope": {"type": "PROJECT", "project": {"id": "12561"}},
            },
            {
                "id": "customfield_103",
                "name": "Agent Estimate",
                "scope": {"type": "PROJECT", "project": {"id": "12561"}},
            },
        ]
        session = _mock_session_scoped(fields)
        result = discover_custom_fields(session, BASE_URL, "METH")
        assert result[FIELD_NAME_STORY_FILE] == "customfield_101"
        assert result[FIELD_NAME_REQUIREMENT_IDS] == "customfield_102"
        assert result[FIELD_NAME_AGENT_ESTIMATE] == "customfield_103"

    def test_global_fields_resolve_when_unscoped(self) -> None:
        fields = [
            {"id": "customfield_201", "name": "Story File"},
            {"id": "customfield_202", "name": "Requirement IDs"},
            {"id": "customfield_203", "name": "Agent Estimate"},
        ]
        session = _mock_session_scoped(fields)
        result = discover_custom_fields(session, BASE_URL, "METH")
        assert result[FIELD_NAME_STORY_FILE] == "customfield_201"

    def test_raises_when_only_other_projects_have_the_field(self) -> None:
        fields = [
            {
                "id": "customfield_301",
                "name": "Story File",
                "scope": {"type": "PROJECT", "project": {"id": "77777"}},
            },
            {
                "id": "customfield_302",
                "name": "Requirement IDs",
                "scope": {"type": "PROJECT", "project": {"id": "77777"}},
            },
            {
                "id": "customfield_303",
                "name": "Agent Estimate",
                "scope": {"type": "PROJECT", "project": {"id": "77777"}},
            },
        ]
        session = _mock_session_scoped(fields)
        with pytest.raises(DiscoveryError):
            discover_custom_fields(session, BASE_URL, "METH")


# ---------------------------------------------------------------------------
# Optional Story Points field (sync-projects-estimate-to-story-points)
# ---------------------------------------------------------------------------


def _mock_session_createmeta(
    createmeta: Any,
    fields: list[dict[str, Any]] | None = None,
) -> MagicMock:
    """``_mock_session`` plus a Story createmeta returning *createmeta*."""
    session = _mock_session(fields=fields)
    base_get = session.get

    def _get(url: str) -> MagicMock:
        if "/issue/createmeta/" not in url:
            return base_get(url)
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        resp.json.return_value = createmeta
        return resp

    session.get = _get
    return session


def _createmeta_list(*extra: tuple[str, str]) -> dict[str, Any]:
    """The paginated createmeta shape Jira Cloud returns: ``fields`` is a list."""
    entries = [
        ("customfield_10073", FIELD_NAME_STORY_FILE),
        ("customfield_10141", FIELD_NAME_REQUIREMENT_IDS),
        ("customfield_10074", FIELD_NAME_AGENT_ESTIMATE),
        *extra,
    ]
    return {
        "startAt": 0,
        "maxResults": 50,
        "total": len(entries),
        "fields": [
            {"fieldId": fid, "key": fid, "name": name, "required": False} for fid, name in entries
        ],
    }


class TestDiscoverStoryPointsField:
    @pytest.mark.parametrize("name", ["Story Points", "Story point estimate"])
    def test_both_name_candidates_discovered_from_field_endpoint(self, name: str) -> None:
        fields = [*FIELDS_RESPONSE, {"id": "customfield_10051", "name": name}]
        session = _mock_session(fields=fields)
        result = discover_custom_fields(session, BASE_URL, "SCRUM")
        assert result[name] == "customfield_10051"
        with patch(f"{_DISC_MOD}.discover_transitions", return_value=_FAKE_TRANSITIONS):
            shape = discover_jira_shape(_mock_session(fields=fields), BASE_URL, "SCRUM")
        assert shape.cf_story_points == "customfield_10051"

    @pytest.mark.parametrize("name", ["Story Points", "Story point estimate"])
    def test_both_name_candidates_discovered_from_createmeta_list(self, name: str) -> None:
        session = _mock_session_createmeta(_createmeta_list(("customfield_10051", name)))
        result = discover_custom_fields(session, BASE_URL, "METH", story_issue_type_id="10004")
        assert result[name] == "customfield_10051"
        assert result[FIELD_NAME_STORY_FILE] == "customfield_10073"

    def test_createmeta_wins_over_a_same_site_global_field_of_the_other_name(self) -> None:
        # A team-managed project whose site also has the company-managed field:
        # only the field on the Story screen may be written.
        fields = [
            *FIELDS_RESPONSE,
            {"id": "customfield_10037", "name": "Story Points"},
            {"id": "customfield_10051", "name": "Story point estimate"},
        ]
        session = _mock_session_createmeta(
            _createmeta_list(("customfield_10051", "Story point estimate")), fields=fields
        )
        with patch(f"{_DISC_MOD}.discover_transitions", return_value=_FAKE_TRANSITIONS):
            shape = discover_jira_shape(session, BASE_URL, "METH")
        assert shape.cf_story_points == "customfield_10051"

    def test_createmeta_without_the_field_means_off_even_if_site_has_it(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        fields = [*FIELDS_RESPONSE, {"id": "customfield_10037", "name": "Story Points"}]
        session = _mock_session_createmeta(_createmeta_list(), fields=fields)
        with caplog.at_level("INFO", logger=_DISC_MOD):
            result = discover_custom_fields(session, BASE_URL, "METH", story_issue_type_id="10004")
        assert "Story Points" not in result
        assert "Story Points field not found in project METH" in caplog.text

    def test_absent_field_degrades_without_raising(self, caplog: pytest.LogCaptureFixture) -> None:
        session = _mock_session()
        with caplog.at_level("INFO", logger=_DISC_MOD):
            with patch(f"{_DISC_MOD}.discover_transitions", return_value=_FAKE_TRANSITIONS):
                shape = discover_jira_shape(session, BASE_URL, "SCRUM")
        assert shape.cf_story_points is None
        lines = [
            r.getMessage()
            for r in caplog.records
            if "Story Points field not found" in r.getMessage()
        ]
        assert lines == [
            "Story Points field not found in project SCRUM; estimate→points projection off"
        ]

    def test_required_fields_still_raise_when_story_points_present(self) -> None:
        fields = [f for f in FIELDS_RESPONSE if f["name"] != FIELD_NAME_AGENT_ESTIMATE] + [
            {"id": "customfield_10051", "name": "Story Points"}
        ]
        session = _mock_session(fields=fields)
        with pytest.raises(DiscoveryError, match="Agent Estimate"):
            discover_custom_fields(session, BASE_URL, "SCRUM")

    def test_dry_run_shape_has_no_story_points_field(self) -> None:
        from methodology_framework.jira_discovery import build_dry_run_shape

        assert build_dry_run_shape("METH").cf_story_points is None
