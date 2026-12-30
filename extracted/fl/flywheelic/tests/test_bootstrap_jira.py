"""Tests for methodology_framework.bootstrap_jira."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, cast
from unittest.mock import MagicMock, patch

import pytest
import requests
import yaml

from methodology_framework.bootstrap_jira import (
    _VALID_STATUS_CATEGORIES,
    EXIT_MISSING,
    EXIT_OK,
    EXIT_UNVERIFIABLE,
    GapItem,
    JiraAdminClient,
    JiraClient,
    _gap,
    build_parser,
    compute_exit_code,
    format_json,
    format_markdown,
    format_text,
    load_all_shapes,
    main,
    resolve_field_type,
    substitute_project_key,
    verify_automation_rules,
    verify_custom_fields,
    verify_environ,
    verify_statuses,
)
from methodology_framework.jira_auth import JiraAuthConfig

# ---------------------------------------------------------------------------
# Shape-def loading tests
# ---------------------------------------------------------------------------


class TestWorkflowYamlLoads:
    """test_workflow_yaml_loads — shape def loads into expected data structure."""

    def test_workflow_yaml_loads(self) -> None:
        shapes = load_all_shapes()
        workflow = shapes["workflow"]
        assert "schema_version" in workflow
        assert "statuses" in workflow
        statuses = workflow["statuses"]
        assert isinstance(statuses, list)
        assert len(statuses) > 0
        status_names = {s["name"] for s in statuses}
        expected = {
            "To Do",
            "Ready for AI agent",
            "In Progress",
            "In Review",
            "Waiting",
            "Blocked",
            "Done",
            "Won't do",
        }
        assert expected == status_names
        for status in statuses:
            assert "name" in status
            assert "description" in status
            assert "status_id" in status
            assert "statusCategory" in status, f"Status '{status['name']}' missing statusCategory"
            assert status["statusCategory"] in _VALID_STATUS_CATEGORIES, (
                f"Status '{status['name']}' has invalid statusCategory "
                f"'{status['statusCategory']}'"
            )
            assert "transitions" in status
            for t in status["transitions"]:
                assert "name" in t
                assert "transition_id" in t
                assert "target" in t
                assert "allowed_actors" in t

    @pytest.mark.parametrize("source", ["In Review", "In Progress", "Blocked"])
    def test_story_can_reach_done_from_eligible_status(self, source: str) -> None:
        statuses = load_all_shapes()["workflow"]["statuses"]
        transitions = next(
            status["transitions"] for status in statuses if status["name"] == source
        )
        assert [edge["transition_id"] for edge in transitions if edge["target"] == "Done"] == [41]


class TestCustomFieldsYamlLoads:
    """test_custom_fields_yaml_loads — shape def loads into expected structure."""

    def test_custom_fields_yaml_loads(self) -> None:
        shapes = load_all_shapes()
        cf = shapes["custom_fields"]
        assert "schema_version" in cf
        assert "custom_fields" in cf
        fields = cf["custom_fields"]
        assert isinstance(fields, list)
        assert len(fields) == 3
        field_names = {f["name"] for f in fields}
        assert field_names == {"Story File", "Requirement IDs", "Agent Estimate"}
        for field in fields:
            assert "name" in field
            assert "key" in field
            assert "type" in field
            assert "description" in field
            assert "required_at_create" in field
            # Every type must be resolvable (shorthand or FQ)
            fq_type, _ = resolve_field_type(field["type"])
            assert fq_type, f"Field '{field['name']}' has unresolvable type"


class TestAutomationRulesYamlLoads:
    """test_automation_rules_yaml_loads — shape def loads into expected structure."""

    def test_automation_rules_yaml_loads(self) -> None:
        shapes = load_all_shapes()
        ar = shapes["automation_rules"]
        assert "schema_version" in ar
        assert "automation_rules" in ar
        rules = ar["automation_rules"]
        assert isinstance(rules, list)
        assert len(rules) == 2
        rule_names = {r["name"] for r in rules}
        assert rule_names == {
            "Dependency resolution → Waiting to Ready for Agent",
            "BLOCKED protection",
        }
        for rule in rules:
            assert "name" in rule
            assert "key" in rule
            assert "description" in rule
            assert "trigger" in rule
            assert "conditions" in rule
            assert "actions" in rule

    def test_blocked_protection_exempts_only_the_closer_targeting_done(self) -> None:
        rules = load_all_shapes()["automation_rules"]["automation_rules"]
        rule = next(rule for rule in rules if rule["key"] == "blocked_protection")
        assert rule["trigger"] == {"type": "issue_transitioned", "source_status": "Blocked"}
        automation, exception = rule["conditions"]
        assert automation["type"] == "actor_is_automation"
        assert exception == {
            "type": "not_all",
            "conditions": [
                {"type": "actor_is", "actor": "jira_close_on_merge"},
                {"type": "destination_status_is", "status": "Done"},
            ],
        }
        assert [action["type"] for action in rule["actions"]] == [
            "revert_transition",
            "add_comment",
        ]

    def test_merge_rules_are_retired(self) -> None:
        """Tickets close through the skeleton's jira-close-on-merge workflow, not a Jira rule."""
        rules = load_all_shapes()["automation_rules"]["automation_rules"]
        keys = {r["key"] for r in rules}
        assert keys.isdisjoint({"pr_merged_to_done", "epic_closed_on_feature_branch_merge"})
        assert all(r["trigger"]["type"] != "pull_request_merged" for r in rules)

    def test_every_rule_key_documented_in_operator_spec(self) -> None:
        """Every rule in the canonical YAML has a section in the operator-facing spec."""
        doc = (
            Path(__file__).resolve().parents[1] / "methodology" / "jira-automation-rules.md"
        ).read_text()
        headings = set(re.findall(r"^## \d+\. Rule: `([^`]+)`", doc, flags=re.MULTILINE))
        rule_keys = {r["key"] for r in load_all_shapes()["automation_rules"]["automation_rules"]}
        undocumented = rule_keys - headings
        assert not undocumented, (
            "automation_rules.yaml rules missing a '## N. Rule: `<key>`' section in "
            f"methodology/jira-automation-rules.md: {sorted(undocumented)}"
        )


# ---------------------------------------------------------------------------
# Substitution test
# ---------------------------------------------------------------------------


class TestSubstituteProjectKey:
    """test_substitute_project_key — {{PROJECT_KEY}} replaced in all three."""

    def test_substitute_project_key(self) -> None:
        shapes = load_all_shapes()
        substituted = substitute_project_key(shapes, "TESTPROJ")
        assert "{{PROJECT_KEY}}" not in yaml.dump(substituted)
        # The shipped shapes carry no token since the PR-merge rules retired, so the
        # mechanism is pinned on a synthetic shape.
        synthetic = substitute_project_key(
            {"automation_rules": {"trigger": {"repository": "{{PROJECT_KEY}}"}}}, "TESTPROJ"
        )
        assert synthetic == {"automation_rules": {"trigger": {"repository": "TESTPROJ"}}}


_OAUTH_ENV = {
    "JIRA_CLOUD_ID": "cloud-123",
    "JIRA_OAUTH_CLIENT_ID": "client-id",
    "JIRA_OAUTH_CLIENT_SECRET": "client-secret",
}


@pytest.fixture(autouse=True)
def _stub_oauth_token_exchange() -> Any:
    """Stub the OAuth client-credentials exchange — the only supported Jira auth path."""
    with patch(
        "methodology_framework.jira_auth._exchange_jira_oauth_client_credentials",
        return_value="fake-access-token",
    ) as exchange:
        yield exchange


# ---------------------------------------------------------------------------
# CLI argument validation tests
# ---------------------------------------------------------------------------


class TestCliRequiresProjectKey:
    """test_cli_requires_project_key — running without --project-key exits with error."""

    def test_cli_requires_project_key(self) -> None:
        with pytest.raises(SystemExit) as exc_info:
            main(["--jira-host=test.atlassian.net", "--verify"])
        assert exc_info.value.code == 2

    def test_cli_requires_project_key_no_args(self) -> None:
        with pytest.raises(SystemExit) as exc_info:
            build_parser().parse_args([])
        assert exc_info.value.code == 2


class TestCliCredentialsRequiredForVerify:
    """--verify without the OAuth client credentials exits 1."""

    def test_cli_credentials_required_for_verify(self, capsys: pytest.CaptureFixture[str]) -> None:
        with patch.dict(os.environ, {"JIRA_CLOUD_ID": "cloud-123"}, clear=True):
            result = main(
                [
                    "--project-key=TESTPROJ",
                    "--jira-host=test.atlassian.net",
                    "--verify",
                ]
            )
        assert result == 1
        captured = capsys.readouterr()
        assert "JIRA_OAUTH_CLIENT_ID" in captured.err
        assert "JIRA_OAUTH_CLIENT_SECRET" in captured.err

    def test_cli_requires_cloud_id_for_verify(self, capsys: pytest.CaptureFixture[str]) -> None:
        env = {
            "JIRA_OAUTH_CLIENT_ID": "client-id",
            "JIRA_OAUTH_CLIENT_SECRET": "client-secret",
        }
        with patch.dict(os.environ, env, clear=True):
            result = main(
                [
                    "--project-key=TESTPROJ",
                    "--jira-host=test.atlassian.net",
                    "--verify",
                ]
            )
        assert result == 1
        assert "JIRA_CLOUD_ID" in capsys.readouterr().err

    def test_retired_basic_credentials_do_not_authenticate(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """METH-61: legacy basic-auth token/email pairs are no longer credentials."""
        env = {
            "JIRA_CLOUD_ID": "cloud-123",
            "JIRA_ADMIN_TOKEN": "legacy",
            "JIRA_EMAIL_LEGACY_VAR": "user@example.com",
        }
        with patch.dict(os.environ, env, clear=True):
            result = main(
                [
                    "--project-key=TESTPROJ",
                    "--jira-host=test.atlassian.net",
                    "--verify",
                ]
            )
        assert result == 1
        assert "JIRA_OAUTH_CLIENT_ID" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# Removed-flag tests
# ---------------------------------------------------------------------------


class TestApplyRemovedMessage:
    """test_apply_removed — --apply exits 1 with redirect message."""

    def test_apply_removed(self, capsys: pytest.CaptureFixture[str]) -> None:
        result = main(
            [
                "--project-key=TESTPROJ",
                "--jira-host=test.atlassian.net",
                "--apply",
            ]
        )
        assert result == 1
        captured = capsys.readouterr()
        assert "--apply was removed in v0.2.0" in captured.err
        assert "--verify" in captured.err

    def test_dry_run_removed(self, capsys: pytest.CaptureFixture[str]) -> None:
        result = main(
            [
                "--project-key=TESTPROJ",
                "--jira-host=test.atlassian.net",
                "--dry-run",
            ]
        )
        assert result == 1
        captured = capsys.readouterr()
        assert "--dry-run was removed in v0.2.0" in captured.err


# ---------------------------------------------------------------------------
# Export tests (preserved from v0.1.x)
# ---------------------------------------------------------------------------


class TestExportDoesNotRequireCredentials:
    """--export succeeds without any Jira credentials in the environment."""

    def test_export_does_not_require_email(self, tmp_path: Path) -> None:
        export_path = str(tmp_path / "test-bundle.yaml")
        env = os.environ.copy()
        env.pop("JIRA_ADMIN_TOKEN", None)
        with patch.dict(os.environ, env, clear=True):
            result = main(
                [
                    "--project-key=TESTPROJ",
                    "--jira-host=test.atlassian.net",
                    "--export",
                    export_path,
                ]
            )
        assert result == 0
        assert Path(export_path).exists()


class TestExportEmitsBundle:
    """test_export_emits_bundle — --export <tmpfile> produces a file."""

    def test_export_emits_bundle(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        export_path = str(tmp_path / "jira-bundle.yaml")
        result = main(
            [
                "--project-key=TESTPROJ",
                "--jira-host=test.atlassian.net",
                "--export",
                export_path,
            ]
        )
        assert result == 0
        assert Path(export_path).exists()
        assert Path(export_path).stat().st_size > 0
        with open(export_path) as fh:
            bundle = yaml.safe_load(fh)
        assert "workflow" in bundle
        assert "custom_fields" in bundle
        assert "automation_rules" in bundle
        exported_rules = bundle["automation_rules"]["automation_rules"]
        assert len(exported_rules) == 2
        assert "epic_closed_on_feature_branch_merge" not in {r["key"] for r in exported_rules}
        assert "{{PROJECT_KEY}}" not in yaml.dump(bundle)
        captured = capsys.readouterr()
        assert export_path in captured.out


# ---------------------------------------------------------------------------
# Gap-report builder tests
# ---------------------------------------------------------------------------


def _all_ok_items() -> list[GapItem]:
    return [
        _gap("status", "To Do", "ok"),
        _gap("status", "In Progress", "ok"),
        _gap("custom_field", "Story File", "ok"),
        _gap("automation_rule", "PR merged → transition to Done", "ok"),
    ]


def _one_missing_items() -> list[GapItem]:
    return [
        _gap("status", "To Do", "ok"),
        _gap("status", "Waiting", "missing", "Not present in METH workflow"),
        _gap("custom_field", "Story File", "ok"),
    ]


def _one_unverifiable_items() -> list[GapItem]:
    return [
        _gap("status", "To Do", "ok"),
        _gap("custom_field", "Story File", "unverifiable", "Screen association unknown"),
        _gap("automation_rule", "PR merged", "ok"),
    ]


def _mixed_items() -> list[GapItem]:
    return [
        _gap("status", "To Do", "ok"),
        _gap("status", "Waiting", "missing", "Not present"),
        _gap("custom_field", "Story File", "unverifiable", "Screen unknown"),
    ]


class TestComputeExitCode:
    """test_compute_exit_code — maps gap items to correct exit codes."""

    def test_all_ok(self) -> None:
        assert compute_exit_code(_all_ok_items()) == EXIT_OK

    def test_one_missing(self) -> None:
        assert compute_exit_code(_one_missing_items()) == EXIT_MISSING

    def test_one_unverifiable(self) -> None:
        assert compute_exit_code(_one_unverifiable_items()) == EXIT_UNVERIFIABLE

    def test_missing_takes_priority_over_unverifiable(self) -> None:
        assert compute_exit_code(_mixed_items()) == EXIT_MISSING

    def test_empty_is_ok(self) -> None:
        assert compute_exit_code([]) == EXIT_OK


# ---------------------------------------------------------------------------
# Output formatter tests
# ---------------------------------------------------------------------------


class TestFormatText:
    """test_format_text — human-readable output with markers."""

    def test_format_text_ok(self) -> None:
        output = format_text(_all_ok_items(), "METH", use_color=False)
        assert "✓" in output
        assert "METH" in output
        assert "Verification complete" in output

    def test_format_text_missing(self) -> None:
        output = format_text(_one_missing_items(), "METH", use_color=False)
        assert "✗" in output
        assert "1 gaps" in output

    def test_format_text_unverifiable(self) -> None:
        output = format_text(_one_unverifiable_items(), "METH", use_color=False)
        assert "⚠" in output


class TestFormatJson:
    """test_format_json — stable JSON schema."""

    def test_format_json_schema(self) -> None:
        output = format_json(_all_ok_items(), "METH", EXIT_OK)
        parsed = json.loads(output)
        assert parsed["spec_version"] == "0.2.0"
        assert parsed["project_key"] == "METH"
        assert "verified_at" in parsed
        assert isinstance(parsed["items"], list)
        assert len(parsed["items"]) == 4
        assert parsed["summary"]["total"] == 4
        assert parsed["summary"]["ok"] == 4
        assert parsed["summary"]["missing"] == 0
        assert parsed["exit_code"] == 0

    def test_format_json_with_gaps(self) -> None:
        output = format_json(_one_missing_items(), "TESTPROJ", EXIT_MISSING)
        parsed = json.loads(output)
        assert parsed["exit_code"] == 1
        assert parsed["summary"]["missing"] == 1
        missing_items = [i for i in parsed["items"] if i["result"] == "missing"]
        assert len(missing_items) == 1
        assert missing_items[0]["name"] == "Waiting"

    def test_format_json_item_shape(self) -> None:
        output = format_json(_all_ok_items(), "METH", EXIT_OK)
        parsed = json.loads(output)
        item = parsed["items"][0]
        assert "resource_type" in item
        assert "name" in item
        assert "result" in item
        assert "details" in item


class TestFormatMarkdown:
    """test_format_markdown — markdown table output."""

    def test_format_markdown_table(self) -> None:
        output = format_markdown(_all_ok_items())
        assert "| Resource | Name | Result |" in output
        assert "|----------|------|--------|" in output
        assert "✓ ok" in output

    def test_format_markdown_with_gaps(self) -> None:
        output = format_markdown(_one_missing_items())
        assert "✗ missing" in output


# ---------------------------------------------------------------------------
# Verify method tests (mocked client)
# ---------------------------------------------------------------------------


class _DefaultAutomationRules:
    pass


_DEFAULT_AUTOMATION_RULES = _DefaultAutomationRules()


def _build_mock_client(
    existing_statuses: list[dict[str, Any]] | None = None,
    fields: list[dict[str, Any]] | None = None,
    automation_rules: list[dict[str, Any]] | None | _DefaultAutomationRules = (
        _DEFAULT_AUTOMATION_RULES
    ),
) -> MagicMock:
    """Build a mock JiraClient with canned responses."""
    client = MagicMock(spec=JiraClient)
    client.check_connectivity.return_value = None
    client._resolve_project_id.return_value = "10000"
    client._project_id_cache = {}
    if existing_statuses is None:
        existing_statuses = [
            {"id": "10000", "name": "To Do", "statusCategory": {"key": "new"}},
            {"id": "10070", "name": "Ready for AI agent", "statusCategory": {"key": "new"}},
            {"id": "10001", "name": "In Progress", "statusCategory": {"key": "indeterminate"}},
            {"id": "10002", "name": "In Review", "statusCategory": {"key": "indeterminate"}},
            {"id": "10137", "name": "Waiting", "statusCategory": {"key": "indeterminate"}},
            {"id": "10103", "name": "Blocked", "statusCategory": {"key": "indeterminate"}},
            {"id": "10003", "name": "Done", "statusCategory": {"key": "done"}},
            {"id": "10104", "name": "Won't do", "statusCategory": {"key": "done"}},
        ]
    client.get_statuses.return_value = existing_statuses
    if fields is None:
        fields = [
            {"name": "Story File", "id": "customfield_10001", "custom": True},
            {"name": "Requirement IDs", "id": "customfield_10002", "custom": True},
            {"name": "Agent Estimate", "id": "customfield_10003", "custom": True},
        ]
    client.get_fields.return_value = fields
    if automation_rules is _DEFAULT_AUTOMATION_RULES:
        automation_rules_val: list[dict[str, Any]] | None = [
            {"name": "PR merged → transition to Done"},
            {"name": "Feature-branch PR merged → transition Epic to Done"},
            {"name": "Dependency resolution → Waiting to Ready for Agent"},
            {"name": "BLOCKED protection"},
        ]
    else:
        automation_rules_val = cast(list[dict[str, Any]] | None, automation_rules)
    client.get_automation_rules.return_value = automation_rules_val
    return client


class TestVerifyStatuses:
    """test_verify_statuses — status verification against spec."""

    def test_all_present(self) -> None:
        client = _build_mock_client()
        spec = load_all_shapes()["workflow"]
        items = verify_statuses(client, "TESTPROJ", spec)
        assert all(i["result"] == "ok" for i in items)
        assert len(items) == 8

    def test_missing_status(self) -> None:
        statuses = [
            {"id": "10000", "name": "To Do", "statusCategory": {"key": "new"}},
            {"id": "10001", "name": "In Progress", "statusCategory": {"key": "indeterminate"}},
        ]
        client = _build_mock_client(existing_statuses=statuses)
        spec = load_all_shapes()["workflow"]
        items = verify_statuses(client, "TESTPROJ", spec)
        missing = [i for i in items if i["result"] == "missing"]
        assert len(missing) > 0


class TestVerifyCustomFields:
    """test_verify_custom_fields — custom field verification against spec."""

    def test_all_present(self) -> None:
        client = _build_mock_client()
        spec = load_all_shapes()["custom_fields"]
        items = verify_custom_fields(client, "TESTPROJ", spec)
        assert all(i["result"] == "ok" for i in items)
        assert len(items) == 3

    def test_missing_field(self) -> None:
        fields = [{"name": "Story File", "id": "customfield_10001", "custom": True}]
        client = _build_mock_client(fields=fields)
        spec = load_all_shapes()["custom_fields"]
        items = verify_custom_fields(client, "TESTPROJ", spec)
        missing = [i for i in items if i["result"] == "missing"]
        assert len(missing) == 2


class TestVerifyAutomationRules:
    """test_verify_automation_rules — automation rule verification."""

    def test_all_present(self) -> None:
        client = _build_mock_client()
        spec = load_all_shapes()["automation_rules"]
        items = verify_automation_rules(client, "TESTPROJ", spec)
        assert all(i["result"] == "ok" for i in items)
        assert len(items) == 2
        assert "Feature-branch PR merged → transition Epic to Done" not in {
            i["name"] for i in items
        }

    def test_api_unavailable(self) -> None:
        client = _build_mock_client(automation_rules=None)
        spec = load_all_shapes()["automation_rules"]
        items = verify_automation_rules(client, "TESTPROJ", spec)
        assert all(i["result"] == "unverifiable" for i in items)
        assert len(items) == 2

    def test_api_unavailable_writes_spec_without_changed_files_condition(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The fallback spec file carries exactly the YAML's conditions for the story rule."""
        monkeypatch.chdir(tmp_path)
        client = _build_mock_client(automation_rules=None)
        spec = load_all_shapes()["automation_rules"]
        verify_automation_rules(client, "TESTPROJ", spec)
        spec_file = tmp_path / "jira-automation-rules-spec.json"
        text = spec_file.read_text(encoding="utf-8")
        assert "changed_files_outside_path" not in text
        written = {r["key"]: r for r in json.loads(text)}
        yaml_rules = {r["key"]: r for r in spec["automation_rules"]}
        assert written == yaml_rules
        assert "pr_merged_to_done" not in written

    def test_stale_changed_files_condition_reported_not_failed(self) -> None:
        """A live rule still carrying the retired condition gets one stale line, not a gap."""
        rules: list[dict[str, Any]] = [
            {
                "name": "Dependency resolution → Waiting to Ready for Agent",
                "conditions": [
                    {"type": "all_linked_blocking_issues_done"},
                    {"type": "changed_files_outside_path", "path_filter": "docs/stories/**"},
                ],
            },
            {"name": "BLOCKED protection"},
        ]
        client = _build_mock_client(automation_rules=rules)
        spec = load_all_shapes()["automation_rules"]
        items = verify_automation_rules(client, "TESTPROJ", spec)
        assert all(i["result"] == "ok" for i in items)
        assert compute_exit_code(items) == EXIT_OK
        stale = [i for i in items if i["details"] and "stale condition" in i["details"]]
        assert len(stale) == 1
        assert stale[0]["name"] == "Dependency resolution → Waiting to Ready for Agent"
        assert "changed_files_outside_path" in (stale[0]["details"] or "")
        assert "\n" not in (stale[0]["details"] or "")
        clean = [i for i in items if i["name"] != stale[0]["name"]]
        assert all(i["details"] is None for i in clean)

    def test_missing_rule(self) -> None:
        rules: list[dict[str, Any]] = [{"name": "BLOCKED protection"}]
        client = _build_mock_client(automation_rules=rules)
        spec = load_all_shapes()["automation_rules"]
        items = verify_automation_rules(client, "TESTPROJ", spec)
        missing = [i for i in items if i["result"] == "missing"]
        assert len(missing) == 1

    def test_retired_merge_rules_are_not_expected(self) -> None:
        """A project with only the two live rules has no gap; the retired ones are not named."""
        rules: list[dict[str, Any]] = [
            {"name": "Dependency resolution → Waiting to Ready for Agent"},
            {"name": "BLOCKED protection"},
        ]
        client = _build_mock_client(automation_rules=rules)
        spec = load_all_shapes()["automation_rules"]
        items = verify_automation_rules(client, "TESTPROJ", spec)
        assert [i["result"] for i in items] == ["ok", "ok"]
        names = {i["name"] for i in items}
        assert "PR merged → transition to Done" not in names
        assert "Feature-branch PR merged → transition Epic to Done" not in names


# ---------------------------------------------------------------------------
# Read-only enforcement test
# ---------------------------------------------------------------------------


class TestVerifyIsReadOnly:
    """test_verify_is_read_only — --verify only issues GET requests."""

    def test_verify_only_gets(self) -> None:
        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"displayName": "test"}
        mock_response.raise_for_status.return_value = None
        mock_session.get.return_value = mock_response

        # Project lookup returns valid data
        project_resp = MagicMock()
        project_resp.status_code = 200
        project_resp.json.return_value = {"id": "10000"}
        project_resp.raise_for_status.return_value = None

        # Statuses returns wrapped in issue types
        statuses_resp = MagicMock()
        statuses_resp.status_code = 200
        statuses_resp.json.return_value = [
            {
                "statuses": [
                    {"id": "10000", "name": "To Do", "statusCategory": {"key": "new"}},
                ]
            }
        ]
        statuses_resp.raise_for_status.return_value = None

        # Fields
        fields_resp = MagicMock()
        fields_resp.status_code = 200
        fields_resp.json.return_value = [{"name": "Story File", "id": "cf_1"}]
        fields_resp.raise_for_status.return_value = None

        # Automation rules — 404 (tier limitation)
        automation_resp = MagicMock()
        automation_resp.status_code = 404

        def side_effect(url: str, **kwargs: Any) -> MagicMock:
            if "/serverInfo" in url:
                return mock_response
            if "/project/TESTPROJ/statuses" in url:
                return statuses_resp
            if "/project/TESTPROJ/automation" in url:
                return automation_resp
            if "/project/TESTPROJ" in url:
                return project_resp
            if "/field" in url:
                return fields_resp
            return mock_response

        mock_session.get.side_effect = side_effect

        with (
            patch("methodology_framework.bootstrap_jira.requests.Session") as session_cls,
            patch.dict(os.environ, _OAUTH_ENV),
        ):
            session_cls.return_value = mock_session
            main(
                [
                    "--project-key=TESTPROJ",
                    "--jira-host=test.atlassian.net",
                    "--verify",
                ]
            )

        # Assert NO post/put/patch/delete calls were made
        mock_session.post.assert_not_called()
        mock_session.put.assert_not_called()
        mock_session.patch.assert_not_called()
        mock_session.delete.assert_not_called()

        # Only GET calls
        assert mock_session.get.call_count > 0


# ---------------------------------------------------------------------------
# End-to-end verify with mocked client
# ---------------------------------------------------------------------------


class TestVerifyEndToEnd:
    """test_verify_end_to_end — full --verify flow with mocked client."""

    def test_verify_all_green(self, capsys: pytest.CaptureFixture[str]) -> None:
        mock_client = _build_mock_client()
        with (
            patch(
                "methodology_framework.bootstrap_jira.JiraClient",
                return_value=mock_client,
            ),
            patch.dict(os.environ, _OAUTH_ENV),
        ):
            result = main(
                [
                    "--project-key=TESTPROJ",
                    "--jira-host=test.atlassian.net",
                    "--verify",
                ]
            )
        assert result == EXIT_OK
        captured = capsys.readouterr()
        assert "Verification complete" in captured.out

    def test_verify_json_output(self, capsys: pytest.CaptureFixture[str]) -> None:
        mock_client = _build_mock_client()
        with (
            patch(
                "methodology_framework.bootstrap_jira.JiraClient",
                return_value=mock_client,
            ),
            patch.dict(os.environ, _OAUTH_ENV),
        ):
            result = main(
                [
                    "--project-key=TESTPROJ",
                    "--jira-host=test.atlassian.net",
                    "--verify",
                    "--output=json",
                ]
            )
        assert result == EXIT_OK
        captured = capsys.readouterr()
        parsed = json.loads(captured.out)
        assert parsed["spec_version"] == "0.2.0"
        assert parsed["exit_code"] == 0

    def test_verify_markdown_output(self, capsys: pytest.CaptureFixture[str]) -> None:
        mock_client = _build_mock_client()
        with (
            patch(
                "methodology_framework.bootstrap_jira.JiraClient",
                return_value=mock_client,
            ),
            patch.dict(os.environ, _OAUTH_ENV),
        ):
            result = main(
                [
                    "--project-key=TESTPROJ",
                    "--jira-host=test.atlassian.net",
                    "--verify",
                    "--output=markdown",
                ]
            )
        assert result == EXIT_OK
        captured = capsys.readouterr()
        assert "| Resource | Name | Result |" in captured.out

    def test_verify_with_gaps(self) -> None:
        statuses = [
            {"id": "10000", "name": "To Do", "statusCategory": {"key": "new"}},
        ]
        mock_client = _build_mock_client(existing_statuses=statuses)
        with (
            patch(
                "methodology_framework.bootstrap_jira.JiraClient",
                return_value=mock_client,
            ),
            patch.dict(os.environ, _OAUTH_ENV),
        ):
            result = main(
                [
                    "--project-key=TESTPROJ",
                    "--jira-host=test.atlassian.net",
                    "--verify",
                ]
            )
        assert result == EXIT_MISSING


# ---------------------------------------------------------------------------
# Auth-mode resolution tests (METH-59)
# ---------------------------------------------------------------------------


class TestVerifyEnviron:
    """verify_environ — env mapping fed to jira_auth.resolve_jira_auth_config."""

    def test_jira_host_becomes_base_url(self) -> None:
        mapped = verify_environ({}, "test.atlassian.net")
        assert mapped["JIRA_BASE_URL"] == "https://test.atlassian.net"

    def test_explicit_base_url_is_preserved(self) -> None:
        mapped = verify_environ(
            {"JIRA_BASE_URL": "https://other.atlassian.net"}, "test.atlassian.net"
        )
        assert mapped["JIRA_BASE_URL"] == "https://other.atlassian.net"

    def test_retired_env_names_are_not_translated(self) -> None:
        """METH-61: the JIRA_ADMIN_TOKEN alias and auth-mode switch are gone."""
        mapped = verify_environ(
            {"JIRA_ADMIN_TOKEN": "legacy", "JIRA_AUTH_MODE": "basic"},
            "test.atlassian.net",
        )
        assert "JIRA_API_TOKEN" not in mapped


class TestClientConstruction:
    """JiraClient authenticates with an OAuth bearer token against the gateway."""

    def test_oauth_config_uses_bearer_against_gateway(self) -> None:
        config = JiraAuthConfig(
            base_url="https://api.atlassian.com/ex/jira/cloud-123",
            oauth_access_token="access-token",
        )
        client = JiraClient(config)
        assert client._base == "https://api.atlassian.com/ex/jira/cloud-123/rest/api/3"
        assert client._session.headers["Authorization"] == "Bearer access-token"
        assert client._session.auth is None

    def test_auth_config_is_required(self) -> None:
        with pytest.raises(TypeError):
            JiraClient()  # type: ignore[call-arg]

    def test_admin_client_alias_is_preserved(self) -> None:
        assert JiraAdminClient is JiraClient


def _client_with_status(status_code: int) -> JiraClient:
    config = JiraAuthConfig(
        base_url="https://api.atlassian.com/ex/jira/cloud-123",
        oauth_access_token="access-token",
    )
    client = JiraClient(config)
    resp = MagicMock()
    resp.status_code = status_code
    resp.reason = "Unauthorized"
    resp.url = f"{client._base}/serverInfo"
    client._session = MagicMock()
    client._session.get.return_value = resp
    return client


class TestConnectivityProbe:
    """The liveness probe uses /serverInfo: /myself has no meaning for client credentials."""

    def test_probes_server_info(self) -> None:
        client = _client_with_status(200)
        client._session.get.return_value.json.return_value = {
            "baseUrl": "https://test.atlassian.net",
        }
        client.check_connectivity()
        assert client._session.get.call_args.args[0].endswith("/serverInfo")


class TestConnectivityGuidance:
    """check_connectivity's 401/403 advice names the only supported credentials."""

    def test_guidance_names_oauth_client_credentials(self) -> None:
        client = _client_with_status(403)
        with pytest.raises(requests.HTTPError) as exc_info:
            client.check_connectivity()
        message = str(exc_info.value)
        assert "JIRA_OAUTH_CLIENT_ID" in message
        assert "JIRA_OAUTH_CLIENT_SECRET" in message
        assert "JIRA_ADMIN_TOKEN" not in message


class TestAutomationRulesDegradation:
    """get_automation_rules stays non-fatal when the API is unavailable."""

    @pytest.mark.parametrize("status_code", [401, 403, 404])
    def test_returns_none(self, status_code: int) -> None:
        client = _client_with_status(status_code)
        assert client.get_automation_rules("TESTPROJ") is None


class TestVerifyResolvesAuthThroughSharedResolver:
    """The --verify path delegates credential resolution to jira_auth."""

    def test_resolver_receives_mapped_environ_and_config_is_used(self) -> None:
        config = JiraAuthConfig(
            base_url="https://api.atlassian.com/ex/jira/cloud-123",
            oauth_access_token="access-token",
        )
        mock_client = _build_mock_client()
        with (
            patch(
                "methodology_framework.bootstrap_jira.resolve_jira_auth_config",
                return_value=config,
            ) as resolver,
            patch(
                "methodology_framework.bootstrap_jira.JiraClient",
                return_value=mock_client,
            ) as client_cls,
            patch.dict(os.environ, _OAUTH_ENV, clear=True),
        ):
            result = main(
                [
                    "--project-key=TESTPROJ",
                    "--jira-host=test.atlassian.net",
                    "--verify",
                ]
            )
        assert result == EXIT_OK
        environ_arg = resolver.call_args.args[0]
        assert environ_arg["JIRA_CLOUD_ID"] == "cloud-123"
        assert environ_arg["JIRA_OAUTH_CLIENT_ID"] == "client-id"
        assert resolver.call_args.kwargs == {"dry_run": False}
        assert client_cls.call_args.args == (config,)
