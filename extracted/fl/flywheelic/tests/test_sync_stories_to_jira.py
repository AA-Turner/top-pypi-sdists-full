"""Unit tests for sync_stories_to_jira.py.

Covers: frontmatter parsing, body rendering (frontmatter + <!-- ... -->
comments stripped, AC bullets converted to markdown checkboxes),
jira_key writeback, depends-on resolution, manual-gate label handling,
estimate parsing, canceled-story detection, field mapping.
"""

from __future__ import annotations

import dataclasses
import itertools
import json
import logging
import subprocess
import textwrap
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import frontmatter as fm
import pytest
import requests
import yaml

from methodology_framework.jira_discovery import (
    DiscoveryError,
    JiraShape,
    discover_custom_fields,
    discover_epic_issue_type,
    discover_project_lead_account_id,
    discover_project_style,
)
from methodology_framework.jira_fields import (
    JIRA_DESCRIPTION_LIMIT,
    adf_to_text,
    fit_description,
    project_description,
    projection_differs,
    text_to_adf,
)
from methodology_framework.jira_sync import (
    POLICY_NO_CHANGE,
    POLICY_NONE,
    POLICY_PROJECT_OWNER,
    POLICY_SERVICE_ACCOUNT,
    STALL_THRESHOLD_DAYS,
    STALLED_STORY_MARKER,
    TERMINAL_STATE_DIVERGENCE_MARKER,
    FeatureBranchProbe,
    StalledStory,
    _find_existing_epic,
    _transition_to_status_name,
    accounting_summary_line,
    build_story_accounting,
    classify_push_rejection,
    desired_dependency_links,
    ensure_feature_branch,
    fb_branch_create_failures,
    fb_default_merge_conflict_comment,
    fb_default_merge_failures,
    feature_branch_hold_reason,
    find_stalled_stories,
    log_closable_non_fb_epics,
    log_stalled_stories,
    merge_default_branch_into_feature_branch,
    projection_field_ids,
    reconcile_dependency_links_on_update,
    report_stalled_stories,
    sweep_epic_done_moves,
)
from methodology_framework.post_exec_gate import POST_EXEC_HEADING, TEMPLATE_DEFAULTS
from methodology_framework.story_model import DONE_TIER, RegressionTest
from methodology_framework.story_parser import human_sections
from methodology_framework.sync_stories_to_jira import (
    ALREADY_IN_TARGET,
    ASSIGNEE_POLICY,
    DEFAULT_PHASE_REGEX,
    IN_FLIGHT,
    EpicMeta,
    JiraClient,
    StatusIndex,
    StoryMeta,
    SyncAction,
    TerminalStateDivergence,
    apply_assignee_policy,
    apply_transition,
    build_jira_fields,
    build_story_file_url,
    derive_phase,
    detect_and_report_stalled_stories,
    determine_transition,
    discover_epics,
    ensure_routing_label,
    expand_story_files_with_downstream_dependents,
    find_terminal_state_divergences,
    load_all_stories,
    parse_epic_file,
    parse_estimate_hours,
    parse_story_file,
    print_actions,
    reconcile_waiting_set,
    render_body,
    report_terminal_state_divergences,
    resolve_jira_auth_config,
    resolve_routing_label,
    resolve_service_account_id,
    resolve_slug_to_key,
    run_sync_passes,
    select_open_epic_targets,
    sort_stories_for_processing,
    sync_epics,
    sync_story,
    validate_closing_invariants,
    write_jira_key_to_frontmatter,
)

_MOD = "methodology_framework.sync_stories_to_jira"
_SYNC_MOD = "methodology_framework.jira_sync"
_AUTH_MOD = "methodology_framework.jira_auth"

# Test-only JiraShape with fixed IDs matching the old hardcoded constants.
# Tests validate behavior, not the IDs themselves.
_TEST_SHAPE = JiraShape(
    project_key="SCRUM",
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

_TEST_REPO_URL = "https://github.com/whiteout59/centralized-pipeline-ui"

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _post_exec_section(**overrides: object) -> str:
    """Render a post-execution-notes section from the shipped template defaults.

    Built from ``TEMPLATE_DEFAULTS`` rather than a literal so a template edit
    moves the fixtures with it instead of leaving them silently stale.
    """
    fields = dict(TEMPLATE_DEFAULTS) | overrides
    body = yaml.safe_dump(fields, sort_keys=False, default_flow_style=False)
    return f"{POST_EXEC_HEADING}\n\n```yaml\n{body}```\n"


DEFAULT_POST_EXEC = _post_exec_section()
POPULATED_POST_EXEC = _post_exec_section(
    actual_hours=2.5,
    estimated_hours=2,
    estimate_delta_pct=25,
    surprises=["The guard read the retire window as a divergence."],
    agent_session_url="https://app.devin.ai/sessions/abc",
)
NOT_APPLICABLE_POST_EXEC = _post_exec_section(
    agent_session_url="not_applicable — manual gate, no agent session ran",
    agent_acus="not_applicable",
)

SAMPLE_STORY = textwrap.dedent("""\
    ---
    title: Test story title
    type: task
    labels: [phase2, api, foundation]
    requirements: [REQ-VIZ-1, REQ-PIPE-2]
    depends_on: [prior-story]
    parent: null
    tasks: []
    estimate: 8h
    jira_key: null
    ---

    # Test story title

    **Requirement(s):** REQ-VIZ-1, REQ-PIPE-2

    ## Context

    This is a test story for unit testing.

    ## Goal

    Validate the sync script.

    ## Acceptance criteria

    - First AC bullet with concrete detail
    - Second AC bullet with exact paths
    - Third AC bullet: `GET /api/v1/test` returns 200

    ## Files

    - `scripts/test.py` — (new) — test file

    ## Validation

    ```bash
    pytest scripts/test.py -v
    ```

    Expected: all tests pass.

    ## Out of scope

    - Nothing else.

    ## Dependencies

    - `prior-story` — foundational work.
""")

SAMPLE_STORY_WITH_COMMENTS = textwrap.dedent("""\
    ---
    title: Story with comments
    type: task
    labels: [phase2]
    requirements: [REQ-VIZ-1]
    depends_on: []
    parent: null
    tasks: []
    estimate: 4h
    jira_key: SCRUM-99
    ---

    # Story with comments

    <!-- This is an HTML comment that should be stripped -->

    **Requirement(s):** REQ-VIZ-1

    ## Context

    Some context here.
    <!-- Another comment
    spanning multiple lines
    that should be removed -->

    ## Acceptance criteria

    - AC bullet one
    - AC bullet two
    - [ ] Already a checkbox, should stay

    ## Files

    - `foo.py` — (new) — a file
""")

SAMPLE_CANCELED_STORY = textwrap.dedent("""\
    ---
    title: Canceled story
    type: task
    labels: [phase2]
    requirements: [REQ-VIZ-1]
    depends_on: []
    parent: null
    tasks: []
    estimate: 2h
    jira_key: SCRUM-50
    ---

    # Canceled story

    This story was canceled.
""")

SAMPLE_STORY_MANUAL_GATE = textwrap.dedent("""\
    ---
    title: Manual gate story
    type: task
    labels: [phase2, manual-gate]
    requirements: [REQ-VIZ-1]
    depends_on: []
    parent: null
    tasks: []
    estimate: 6h
    jira_key: null
    ---

    # Manual gate story

    ## Acceptance criteria

    - Some bullet
""")

SAMPLE_STORY_WITH_PARENT = textwrap.dedent("""\
    ---
    title: Child task
    type: task
    labels: [phase2, ui]
    requirements: [REQ-VIZ-10]
    depends_on: []
    parent: parent-story
    tasks: []
    estimate: 4h
    jira_key: null
    ---

    # Child task

    ## Acceptance criteria

    - Child AC bullet
""")


def _write_story(tmp_path: Path, filename: str, content: str) -> Path:
    """Helper to write a story file into the expected directory structure."""
    story_dir = tmp_path / "docs" / "stories" / "phase2"
    story_dir.mkdir(parents=True, exist_ok=True)
    path = story_dir / filename
    path.write_text(content, encoding="utf-8")
    return path


def _make_story_meta(
    slug: str,
    *,
    depends_on: list[str] | None = None,
    jira_key: str | None = None,
) -> StoryMeta:
    return StoryMeta(
        slug=slug,
        path=Path(f"/repo/docs/stories/phase2/{slug}.md"),
        title=slug.replace("-", " ").title(),
        story_type="task",
        labels=["phase2"],
        requirements=["REQ-VIZ-1"],
        depends_on=depends_on or [],
        parent=None,
        tasks=[],
        estimate="4h",
        jira_key=jira_key,
        body="Test body",
    )


def _slugs_for_paths(paths: list[Path], stories: dict[str, StoryMeta]) -> list[str]:
    path_to_slug = {story.path: slug for slug, story in stories.items()}
    return [path_to_slug[path] for path in paths]


# ---------------------------------------------------------------------------
# Tests: frontmatter parsing
# ---------------------------------------------------------------------------


class TestParseFrontmatter:
    def test_parse_basic_story(self, tmp_path: Path) -> None:
        path = _write_story(tmp_path, "test-story.md", SAMPLE_STORY)
        story = parse_story_file(path)

        assert story.slug == "test-story"
        assert story.title == "Test story title"
        assert story.story_type == "task"
        assert story.labels == ["phase2", "api", "foundation"]
        assert story.requirements == ["REQ-VIZ-1", "REQ-PIPE-2"]
        assert story.depends_on == ["prior-story"]
        assert story.parent is None
        assert story.tasks == []
        assert story.estimate == "8h"
        assert story.jira_key is None
        assert not story.is_canceled
        assert story.regression_test is None

    @pytest.mark.parametrize(
        ("kind", "test_path", "name"),
        [
            ("unit", "src/test_login.py", "test_locked_account"),
            ("scenario", "tests/login.feature", "Reject a locked account"),
        ],
    )
    def test_parse_regression_test(
        self, tmp_path: Path, kind: str, test_path: str, name: str
    ) -> None:
        frontmatter = f"regression_test:\n  kind: {kind}\n  path: {test_path}\n  name: {name}\n"
        path = _write_story(
            tmp_path, "regression.md", SAMPLE_STORY.replace("---\n", "---\n" + frontmatter, 1)
        )

        assert parse_story_file(path).regression_test == RegressionTest(kind, test_path, name)

    @pytest.mark.parametrize(
        ("declaration", "diagnostic"),
        [
            ("[unit, test.py, test_login]", "regression_test must be a mapping"),
            ("{kind: suite, path: test.py, name: test_login}", r"regression_test\.kind"),
            ("{kind: unit, path: ../test.py, name: test_login}", r"regression_test\.path"),
            ("{kind: unit, path: test.py}", r"regression_test\.name"),
        ],
    )
    def test_invalid_regression_test(
        self, tmp_path: Path, declaration: str, diagnostic: str
    ) -> None:
        content = SAMPLE_STORY.replace("---\n", f"---\nregression_test: {declaration}\n", 1)
        path = _write_story(tmp_path, "regression.md", content)

        with pytest.raises(ValueError, match=diagnostic):
            parse_story_file(path)

    def test_parse_story_with_jira_key(self, tmp_path: Path) -> None:
        path = _write_story(tmp_path, "story-with-key.md", SAMPLE_STORY_WITH_COMMENTS)
        story = parse_story_file(path)

        assert story.jira_key == "SCRUM-99"
        assert story.estimate == "4h"

    def test_parse_canceled_story(self, tmp_path: Path) -> None:
        path = _write_story(tmp_path, "_canceled-story.md", SAMPLE_CANCELED_STORY)
        story = parse_story_file(path)

        assert story.is_canceled
        assert story.slug == "canceled-story"
        assert story.jira_key == "SCRUM-50"

    def test_parse_story_with_parent(self, tmp_path: Path) -> None:
        path = _write_story(tmp_path, "child-task.md", SAMPLE_STORY_WITH_PARENT)
        story = parse_story_file(path)

        assert story.parent == "parent-story"

    def test_parse_missing_title_raises(self, tmp_path: Path) -> None:
        content = textwrap.dedent("""\
            ---
            type: task
            labels: [phase2]
            requirements: [REQ-VIZ-1]
            depends_on: []
            parent: null
            tasks: []
            estimate: 2h
            jira_key: null
            ---

            # No title in frontmatter
        """)
        path = _write_story(tmp_path, "no-title.md", content)
        with pytest.raises(ValueError, match="Missing required 'title'"):
            parse_story_file(path)

    def test_parse_null_parent_string(self, tmp_path: Path) -> None:
        content = textwrap.dedent("""\
            ---
            title: Test
            type: task
            labels: [phase2]
            requirements: [REQ-VIZ-1]
            depends_on: []
            parent: "null"
            tasks: []
            estimate: 2h
            jira_key: null
            ---

            # Test
        """)
        path = _write_story(tmp_path, "null-parent.md", content)
        story = parse_story_file(path)
        assert story.parent is None

    def test_parse_empty_depends_on(self, tmp_path: Path) -> None:
        content = textwrap.dedent("""\
            ---
            title: Independent story
            type: task
            labels: [phase2]
            requirements: [REQ-VIZ-1]
            depends_on: []
            parent: null
            tasks: []
            estimate: 2h
            jira_key: null
            ---

            # Independent story
        """)
        path = _write_story(tmp_path, "independent.md", content)
        story = parse_story_file(path)
        assert story.depends_on == []


# ---------------------------------------------------------------------------
# Tests: body rendering
# ---------------------------------------------------------------------------


class TestBodyRendering:
    def test_strip_html_comments(self) -> None:
        content = "Hello\n<!-- comment -->\nWorld"
        result = render_body(content)
        assert "<!-- comment -->" not in result
        assert "Hello" in result
        assert "World" in result

    def test_strip_multiline_html_comments(self) -> None:
        content = "Before\n<!-- multi\nline\ncomment -->\nAfter"
        result = render_body(content)
        assert "multi" not in result
        assert "Before" in result
        assert "After" in result

    def test_convert_ac_bullets_to_checkboxes(self) -> None:
        content = textwrap.dedent("""\
            ## Acceptance criteria

            - First bullet
            - Second bullet
            - Third bullet

            ## Files
        """)
        result = render_body(content)
        assert "- [ ] First bullet" in result
        assert "- [ ] Second bullet" in result
        assert "- [ ] Third bullet" in result

    def test_preserve_existing_checkboxes(self) -> None:
        content = textwrap.dedent("""\
            ## Acceptance criteria

            - [ ] Already checkbox
            - New bullet

            ## Files
        """)
        result = render_body(content)
        assert "- [ ] Already checkbox" in result
        assert "- [ ] New bullet" in result

    def test_no_checkbox_conversion_outside_ac(self) -> None:
        content = textwrap.dedent("""\
            ## Context

            - Regular bullet not in AC

            ## Acceptance criteria

            - AC bullet

            ## Files

            - `foo.py` — (new) — a file
        """)
        result = render_body(content)
        assert "- Regular bullet not in AC" in result
        assert "- [ ] AC bullet" in result
        assert "- `foo.py`" in result

    def test_full_story_rendering(self, tmp_path: Path) -> None:
        path = _write_story(tmp_path, "full-render.md", SAMPLE_STORY_WITH_COMMENTS)
        story = parse_story_file(path)

        assert "<!-- " not in story.body
        assert "- [ ] AC bullet one" in story.body
        assert "- [ ] AC bullet two" in story.body
        # Already a checkbox — should stay as-is
        assert "- [ ] Already a checkbox, should stay" in story.body


# ---------------------------------------------------------------------------
# Tests: estimate parsing
# ---------------------------------------------------------------------------


class TestEstimateParsing:
    def test_parse_hours(self) -> None:
        assert parse_estimate_hours("8h") == 8.0
        assert parse_estimate_hours("24h") == 24.0
        assert parse_estimate_hours("2h") == 2.0

    def test_parse_decimal_hours(self) -> None:
        assert parse_estimate_hours("1.5h") == 1.5

    def test_parse_invalid(self) -> None:
        assert parse_estimate_hours("abc") is None
        assert parse_estimate_hours("") is None
        assert parse_estimate_hours("2d") is None

    def test_parse_case_insensitive(self) -> None:
        assert parse_estimate_hours("8H") == 8.0


# ---------------------------------------------------------------------------
# Tests: jira_key writeback
# ---------------------------------------------------------------------------


class TestJiraKeyWriteback:
    def test_writeback_updates_frontmatter(self, tmp_path: Path) -> None:
        path = _write_story(tmp_path, "writeback-test.md", SAMPLE_STORY)
        write_jira_key_to_frontmatter(path, "SCRUM-42")

        post = fm.load(str(path))
        assert post.metadata["jira_key"] == "SCRUM-42"

    def test_writeback_preserves_other_fields(self, tmp_path: Path) -> None:
        path = _write_story(tmp_path, "writeback-preserve.md", SAMPLE_STORY)
        write_jira_key_to_frontmatter(path, "SCRUM-42")

        post = fm.load(str(path))
        assert post.metadata["title"] == "Test story title"
        assert post.metadata["type"] == "task"
        assert post.metadata["labels"] == ["phase2", "api", "foundation"]

    def test_writeback_body_preserved(self, tmp_path: Path) -> None:
        path = _write_story(tmp_path, "writeback-body.md", SAMPLE_STORY)
        write_jira_key_to_frontmatter(path, "SCRUM-42")

        post = fm.load(str(path))
        assert "# Test story title" in post.content
        assert "## Acceptance criteria" in post.content


# ---------------------------------------------------------------------------
# Tests: depends-on resolution
# ---------------------------------------------------------------------------


class TestDependsOnResolution:
    def test_resolve_known_slug(self) -> None:
        stories: dict[str, StoryMeta] = {
            "prior-story": StoryMeta(
                slug="prior-story",
                path=Path("/fake/prior-story.md"),
                title="Prior",
                story_type="task",
                labels=[],
                requirements=[],
                depends_on=[],
                parent=None,
                tasks=[],
                estimate="4h",
                jira_key="SCRUM-10",
                body="",
            ),
        }
        assert resolve_slug_to_key("prior-story", stories) == "SCRUM-10"

    def test_resolve_unknown_slug(self) -> None:
        stories: dict[str, StoryMeta] = {}
        assert resolve_slug_to_key("nonexistent", stories) is None

    def test_resolve_slug_without_key(self) -> None:
        stories: dict[str, StoryMeta] = {
            "no-key": StoryMeta(
                slug="no-key",
                path=Path("/fake/no-key.md"),
                title="No Key",
                story_type="task",
                labels=[],
                requirements=[],
                depends_on=[],
                parent=None,
                tasks=[],
                estimate="2h",
                jira_key=None,
                body="",
            ),
        }
        assert resolve_slug_to_key("no-key", stories) is None


# ---------------------------------------------------------------------------
# Tests: since-ref downstream dependency expansion
# ---------------------------------------------------------------------------


class TestSinceRefDownstreamDependencyExpansion:
    def test_changed_done_dependency_includes_waiting_dependent_and_transitions_ready(
        self,
    ) -> None:
        dependency = _make_story_meta("prior-story", jira_key="SCRUM-10")
        dependent = _make_story_meta(
            "waiting-story",
            depends_on=["prior-story"],
            jira_key="SCRUM-60",
        )
        all_stories = {
            "prior-story": dependency,
            "waiting-story": dependent,
        }

        expanded = expand_story_files_with_downstream_dependents(
            [dependency.path],
            all_stories,
        )

        assert _slugs_for_paths(expanded, all_stories) == ["prior-story", "waiting-story"]

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.side_effect = [
            _TEST_SHAPE.status_done,
            _TEST_SHAPE.status_waiting,
            _TEST_SHAPE.status_done,
        ]

        actions: list[SyncAction] = []
        run_sync_passes(
            [dependency, dependent],
            all_stories,
            mock_client,
            actions,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/repo"),
            Path("/repo/docs/stories"),
            DEFAULT_PHASE_REGEX,
        )

        mock_client.transition_issue.assert_called_once_with(
            "SCRUM-60",
            _TEST_SHAPE.transition_ready_for_agent,
        )

    def test_dependent_remains_waiting_when_dependency_is_not_done(self) -> None:
        dependency = _make_story_meta("prior-story", jira_key="SCRUM-10")
        dependent = _make_story_meta(
            "waiting-story",
            depends_on=["prior-story"],
            jira_key="SCRUM-60",
        )
        all_stories = {
            "prior-story": dependency,
            "waiting-story": dependent,
        }

        expanded = expand_story_files_with_downstream_dependents(
            [dependency.path],
            all_stories,
        )

        assert _slugs_for_paths(expanded, all_stories) == ["prior-story", "waiting-story"]

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.side_effect = [
            # dependent's current status: To Do (not yet the Waiting target), so
            # the demotion to Waiting is a real transition (not a no-op skip).
            _TEST_SHAPE.status_to_do,
            _TEST_SHAPE.status_in_progress,
        ]

        actions: list[SyncAction] = []
        run_sync_passes(
            [dependent],
            all_stories,
            mock_client,
            actions,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/repo"),
            Path("/repo/docs/stories"),
            DEFAULT_PHASE_REGEX,
        )

        mock_client.transition_issue.assert_called_once_with(
            "SCRUM-60",
            _TEST_SHAPE.transition_waiting,
        )

    def test_recursive_downstream_dependents_are_included(self) -> None:
        dependency = _make_story_meta("story-a", jira_key="SCRUM-10")
        child = _make_story_meta("story-b", depends_on=["story-a"], jira_key="SCRUM-20")
        grandchild = _make_story_meta("story-c", depends_on=["story-b"], jira_key="SCRUM-30")
        all_stories = {
            "story-a": dependency,
            "story-b": child,
            "story-c": grandchild,
        }

        expanded = expand_story_files_with_downstream_dependents(
            [dependency.path],
            all_stories,
        )

        assert _slugs_for_paths(expanded, all_stories) == ["story-a", "story-b", "story-c"]

    def test_unrelated_stories_are_not_included(self) -> None:
        dependency = _make_story_meta("story-a", jira_key="SCRUM-10")
        dependent = _make_story_meta("story-b", depends_on=["story-a"], jira_key="SCRUM-20")
        unrelated = _make_story_meta("story-d", jira_key="SCRUM-40")
        all_stories = {
            "story-a": dependency,
            "story-b": dependent,
            "story-d": unrelated,
        }

        expanded = expand_story_files_with_downstream_dependents(
            [dependency.path],
            all_stories,
        )

        assert _slugs_for_paths(expanded, all_stories) == ["story-a", "story-b"]


# ---------------------------------------------------------------------------
# Tests: transition determination
# ---------------------------------------------------------------------------


class TestDetermineTransition:
    def _make_story(
        self,
        labels: list[str] | None = None,
        depends_on: list[str] | None = None,
    ) -> StoryMeta:
        return StoryMeta(
            slug="test",
            path=Path("/fake/test.md"),
            title="Test",
            story_type="task",
            labels=labels or [],
            requirements=[],
            depends_on=depends_on or [],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="",
        )

    def test_manual_gate_goes_to_todo(self) -> None:
        story = self._make_story(labels=["phase2", "manual-gate"])
        result = determine_transition(story, {}, None, _TEST_SHAPE)
        assert result == _TEST_SHAPE.transition_to_do

    def test_no_deps_goes_to_ready(self) -> None:
        story = self._make_story(labels=["phase2"])
        result = determine_transition(story, {}, None, _TEST_SHAPE)
        assert result == _TEST_SHAPE.transition_ready_for_agent

    def test_unresolved_deps_goes_to_waiting(self) -> None:
        story = self._make_story(labels=["phase2"], depends_on=["missing-story"])
        result = determine_transition(story, {}, None, _TEST_SHAPE)
        assert result == _TEST_SHAPE.transition_waiting

    def test_resolved_deps_done_goes_to_ready(self) -> None:
        story = self._make_story(labels=["phase2"], depends_on=["prior-story"])
        all_stories: dict[str, StoryMeta] = {
            "prior-story": StoryMeta(
                slug="prior-story",
                path=Path("/fake/prior.md"),
                title="Prior",
                story_type="task",
                labels=[],
                requirements=[],
                depends_on=[],
                parent=None,
                tasks=[],
                estimate="4h",
                jira_key="SCRUM-10",
                body="",
            ),
        }
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_done

        result = determine_transition(story, all_stories, mock_client, _TEST_SHAPE)
        assert result == _TEST_SHAPE.transition_ready_for_agent

    def test_resolved_deps_not_done_goes_to_waiting(self) -> None:
        story = self._make_story(labels=["phase2"], depends_on=["prior-story"])
        all_stories: dict[str, StoryMeta] = {
            "prior-story": StoryMeta(
                slug="prior-story",
                path=Path("/fake/prior.md"),
                title="Prior",
                story_type="task",
                labels=[],
                requirements=[],
                depends_on=[],
                parent=None,
                tasks=[],
                estimate="4h",
                jira_key="SCRUM-10",
                body="",
            ),
        }
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_to_do

        result = determine_transition(story, all_stories, mock_client, _TEST_SHAPE)
        assert result == _TEST_SHAPE.transition_waiting

    def test_manual_gate_overrides_deps(self) -> None:
        story = self._make_story(labels=["phase2", "manual-gate"], depends_on=["prior-story"])
        result = determine_transition(story, {}, None, _TEST_SHAPE)
        assert result == _TEST_SHAPE.transition_to_do

    def test_determine_transition_returns_none_for_done_ticket(self) -> None:
        story = StoryMeta(
            slug="done-story",
            path=Path("/fake/done-story.md"),
            title="Done Story",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-99",
            body="",
        )
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_done

        result = determine_transition(story, {}, mock_client, _TEST_SHAPE)
        assert result is None
        mock_client.get_issue_status.assert_called_once_with("SCRUM-99")

    def test_determine_transition_returns_none_for_wont_do_ticket(
        self,
    ) -> None:
        story = StoryMeta(
            slug="wont-do-story",
            path=Path("/fake/wont-do-story.md"),
            title="Won't Do Story",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-82",
            body="",
        )
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_wont_do

        result = determine_transition(story, {}, mock_client, _TEST_SHAPE)
        assert result is None
        mock_client.get_issue_status.assert_called_once_with("SCRUM-82")

    def test_determine_transition_returns_none_for_blocked_ticket(
        self,
    ) -> None:
        """BLOCKED is protected — sync must not auto-transition out of it,
        even when the story has no unresolved deps. BLOCKED is the
        'human attention required' lane (ambiguity escalations, file-overlap
        halts) and the lifecycle-status-hygiene design requires manual
        action to leave it. Contrast with WAITING, which is a dep-block
        lane that auto-resolves."""
        story = StoryMeta(
            slug="blocked-by-human-story",
            path=Path("/fake/blocked-by-human-story.md"),
            title="Blocked by Human Story",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-103",
            body="",
        )
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_blocked

        result = determine_transition(story, {}, mock_client, _TEST_SHAPE)
        assert result is None
        mock_client.get_issue_status.assert_called_once_with("SCRUM-103")

    def test_determine_transition_skips_in_flight_in_review_story(
        self,
    ) -> None:
        """An In Review ticket is IN FLIGHT — the execution side owns it and
        the sync must not re-evaluate it, even when its dep moved to DONE.

        BEHAVIOR FLIP (sync-never-demotes-in-flight-tickets, 2026-07-21):
        this test previously asserted the opposite — In Review + dep Done
        re-evaluated to TRANSITION_READY_FOR_AGENT. The CTWR-36 incident
        proved that semantic wrong: the router playbook's scoping-notes
        commit fires a sync run whose UPDATE pass demoted the in-flight
        ticket back to Ready, re-firing the pickup automation (duplicate
        agent session on a story whose PR was already open).
        """
        story = StoryMeta(
            slug="blocked-story",
            path=Path("/fake/blocked-story.md"),
            title="Blocked Story",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=["prior-story"],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-50",
            body="",
        )
        dep_story = StoryMeta(
            slug="prior-story",
            path=Path("/fake/prior-story.md"),
            title="Prior Story",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-10",
            body="",
        )
        all_stories = {
            "blocked-story": story,
            "prior-story": dep_story,
        }
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        # Own-status check returns In Review: the in-flight guard fires
        # BEFORE dep resolution, so the dep's Done status is never read.
        mock_client.get_issue_status.side_effect = [
            _TEST_SHAPE.status_in_review,  # own status: in flight → hands off
            _TEST_SHAPE.status_done,  # would be the dep read — must not happen
        ]

        result = determine_transition(story, all_stories, mock_client, _TEST_SHAPE)
        assert result == IN_FLIGHT
        # Guard returns before dep resolution — only the own-status read runs.
        assert mock_client.get_issue_status.call_count == 1

    def test_determine_transition_skips_in_flight_in_progress_story(self) -> None:
        """An In Progress ticket (no deps) is IN FLIGHT — never demoted to
        Ready by the sync, even though the state machine would otherwise
        resolve a dep-free story to TRANSITION_READY_FOR_AGENT."""
        story = StoryMeta(
            slug="active-story",
            path=Path("/fake/active-story.md"),
            title="Active Story",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-51",
            body="",
        )
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_in_progress

        result = determine_transition(story, {}, mock_client, _TEST_SHAPE)
        assert result == IN_FLIGHT

    def test_shape_in_flight_statuses_property(self) -> None:
        """in_flight_statuses is exactly {In Progress, In Review} and is
        disjoint from protected_statuses (different semantics: execution-side
        vs human-only)."""
        assert _TEST_SHAPE.in_flight_statuses == frozenset(
            {_TEST_SHAPE.status_in_progress, _TEST_SHAPE.status_in_review}
        )
        assert _TEST_SHAPE.in_flight_statuses.isdisjoint(_TEST_SHAPE.protected_statuses)

    def test_unresolved_dep_transitions_to_waiting(self) -> None:
        """(a) A story with an unresolved dep transitions to Waiting."""
        story = StoryMeta(
            slug="waiting-story",
            path=Path("/fake/waiting-story.md"),
            title="Waiting Story",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=["prior-story"],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-60",
            body="",
        )
        dep_story = StoryMeta(
            slug="prior-story",
            path=Path("/fake/prior-story.md"),
            title="Prior Story",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-10",
            body="",
        )
        all_stories = {
            "waiting-story": story,
            "prior-story": dep_story,
        }
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        # First call: terminal check (non-terminal)
        # Second call: dep status check (not Done)
        mock_client.get_issue_status.side_effect = [
            _TEST_SHAPE.status_ready_for_agent,  # non-terminal
            _TEST_SHAPE.status_to_do,  # dep not resolved
        ]

        result = determine_transition(story, all_stories, mock_client, _TEST_SHAPE)
        assert result == _TEST_SHAPE.transition_waiting

    def test_dep_becomes_done_transitions_waiting_to_ready(self) -> None:
        """(b) A story whose dep just became Done transitions
        Waiting → Ready for AI agent on the next sync."""
        story = StoryMeta(
            slug="waiting-story",
            path=Path("/fake/waiting-story.md"),
            title="Waiting Story",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=["prior-story"],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-60",
            body="",
        )
        dep_story = StoryMeta(
            slug="prior-story",
            path=Path("/fake/prior-story.md"),
            title="Prior Story",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-10",
            body="",
        )
        all_stories = {
            "waiting-story": story,
            "prior-story": dep_story,
        }
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        # First call: terminal check (Waiting = non-terminal, so re-evaluated)
        # Second call: dep status check (Done = resolved)
        mock_client.get_issue_status.side_effect = [
            _TEST_SHAPE.status_waiting,  # Waiting (non-terminal)
            _TEST_SHAPE.status_done,  # dep is now Done
        ]

        result = determine_transition(story, all_stories, mock_client, _TEST_SHAPE)
        assert result == _TEST_SHAPE.transition_ready_for_agent

    def test_already_ready_skips_with_already_in_target(self) -> None:
        """No-op suppression: a dep-free story already sitting in Ready is not
        re-transitioned Ready→Ready (would re-fire pickup — RWY-11)."""
        story = _routing_story(slug="already-ready", jira_key="SCRUM-70")
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_ready_for_agent

        result = determine_transition(story, {story.slug: story}, mock_client, _TEST_SHAPE)
        assert result == ALREADY_IN_TARGET

    def test_already_waiting_skips_with_already_in_target(self) -> None:
        """No-op suppression: a story with an unresolved dep already in Waiting
        is not re-transitioned Waiting→Waiting."""
        story = _routing_story(
            slug="already-waiting", jira_key="SCRUM-71", depends_on=["prior-story"]
        )
        dep_story = _routing_story(slug="prior-story", jira_key="SCRUM-10")
        all_stories = {story.slug: story, dep_story.slug: dep_story}
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.side_effect = [
            _TEST_SHAPE.status_waiting,  # current status (already Waiting)
            _TEST_SHAPE.status_to_do,  # dep not resolved
        ]

        result = determine_transition(story, all_stories, mock_client, _TEST_SHAPE)
        assert result == ALREADY_IN_TARGET

    def test_waiting_is_not_terminal(self) -> None:
        """Waiting is NOT in protected_statuses — Waiting tickets
        can be re-transitioned by sync (dep-block, auto-resolves)."""
        assert _TEST_SHAPE.status_waiting not in _TEST_SHAPE.terminal_statuses

    def test_blocked_is_in_protected_statuses(self) -> None:
        """Blocked IS in protected_statuses — Blocked tickets
        require manual action to leave (human-attention lane)."""
        assert _TEST_SHAPE.status_blocked in _TEST_SHAPE.protected_statuses
        assert _TEST_SHAPE.status_blocked in _TEST_SHAPE.terminal_statuses


# ---------------------------------------------------------------------------
# Tests: sync_story — terminal-state skip
# ---------------------------------------------------------------------------


class TestSyncStoryTerminalSkip:
    def test_sync_story_skips_transition_when_terminal(self) -> None:
        """Integration-style: sync_story should not call transition_issue
        when the ticket is in a terminal state (DONE)."""
        story = StoryMeta(
            slug="done-existing",
            path=Path("/fake/docs/stories/phase2/done-existing.md"),
            title="Done Existing Story",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-88",
            body="Test body",
        )
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_done
        mock_client.shape = _TEST_SHAPE

        actions: list[SyncAction] = []
        run_sync_passes(
            [story],
            {},
            mock_client,
            actions,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
        )

        assert story.jira_key == "SCRUM-88"
        mock_client.update_issue.assert_called_once()
        mock_client.transition_issue.assert_not_called()

        action_types = [a.action for a in actions]
        assert "update" in action_types
        assert "transition_skipped" in action_types
        assert "transition" not in action_types


class TestTerminalStateDivergence:
    def _find(
        self,
        tmp_path: Path,
        relative_path: str,
        status: str,
        *,
        jira_key: str = "SCRUM-88",
        post_exec: str = DEFAULT_POST_EXEC,
    ) -> list[TerminalStateDivergence]:
        relative = Path(relative_path)
        stories_dir = tmp_path / "docs" / "stories"
        story_path = _write_reconcile_story(
            stories_dir,
            relative.stem,
            jira_key=jira_key,
            subdir=relative.parent.relative_to(Path("docs/stories")).as_posix(),
            post_exec=post_exec,
        )
        story = parse_story_file(story_path)
        return find_terminal_state_divergences(
            {story.slug: story},
            StatusIndex(statuses={jira_key: status}),
            _TEST_SHAPE,
            stories_dir,
            tmp_path,
        )

    def test_active_story_with_done_ticket_is_flagged(self, tmp_path: Path) -> None:
        divergences = self._find(
            tmp_path,
            "docs/stories/stories/active-story.md",
            _TEST_SHAPE.status_done,
        )

        assert [(d.jira_key, d.status, d.story_path) for d in divergences] == [
            ("SCRUM-88", "Done", "docs/stories/stories/active-story.md")
        ]

    def test_active_story_with_wont_do_ticket_is_flagged(self, tmp_path: Path) -> None:
        divergences = self._find(
            tmp_path,
            "docs/stories/stories/active-story.md",
            _TEST_SHAPE.status_wont_do,
        )

        assert len(divergences) == 1
        assert divergences[0].status == "Won't do"

    def test_done_tier_story_with_done_ticket_is_not_flagged(self, tmp_path: Path) -> None:
        assert (
            self._find(
                tmp_path,
                "docs/stories/done/stories/retired-story.md",
                _TEST_SHAPE.status_done,
            )
            == []
        )

    def test_underscore_story_with_wont_do_ticket_is_not_flagged(self, tmp_path: Path) -> None:
        assert (
            self._find(
                tmp_path,
                "docs/stories/stories/_canceled-story.md",
                _TEST_SHAPE.status_wont_do,
            )
            == []
        )

    def test_populated_story_with_done_ticket_is_not_flagged(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The METH-102 shape: an executed story in its retire window is normal."""
        with caplog.at_level(logging.INFO, logger=_SYNC_MOD):
            divergences = self._find(
                tmp_path,
                "docs/stories/stories/executed-story.md",
                _TEST_SHAPE.status_done,
                post_exec=POPULATED_POST_EXEC,
            )

        assert divergences == []
        assert "retire pending" in caplog.text

    def test_not_applicable_story_with_done_ticket_is_not_flagged(self, tmp_path: Path) -> None:
        """A manual-gate story filled with the not_applicable escape is executed too."""
        assert (
            self._find(
                tmp_path,
                "docs/stories/stories/manual-gate-story.md",
                _TEST_SHAPE.status_done,
                post_exec=NOT_APPLICABLE_POST_EXEC,
            )
            == []
        )

    def test_comment_is_deduplicated_across_runs(self) -> None:
        divergence = TerminalStateDivergence(
            jira_key="SCRUM-88",
            story_path="docs/stories/stories/active-story.md",
            status="Done",
        )
        client = MagicMock(spec=JiraClient)
        client._get.side_effect = [
            {"comments": [], "total": 0},
            {
                "comments": [
                    {
                        "body": {
                            "type": "doc",
                            "content": [
                                {
                                    "type": "paragraph",
                                    "content": [{"type": "text", "text": divergence.comment}],
                                }
                            ],
                        }
                    }
                ],
                "total": 1,
            },
        ]

        report_terminal_state_divergences([divergence], client)
        report_terminal_state_divergences([divergence], client)

        client.add_comment.assert_called_once_with("SCRUM-88", divergence.comment)
        client.transition_issue.assert_not_called()
        assert TERMINAL_STATE_DIVERGENCE_MARKER in divergence.comment

    def test_changed_terminal_status_gets_a_new_comment(self) -> None:
        done = TerminalStateDivergence(
            jira_key="SCRUM-88",
            story_path="docs/stories/stories/active-story.md",
            status="Done",
        )
        wont_do = dataclasses.replace(done, status="Won't do")
        client = MagicMock(spec=JiraClient)
        client._get.return_value = {
            "comments": [
                {
                    "body": {
                        "type": "doc",
                        "content": [
                            {
                                "type": "paragraph",
                                "content": [{"type": "text", "text": done.comment}],
                            }
                        ],
                    }
                }
            ],
            "total": 1,
        }

        report_terminal_state_divergences([wont_do], client)

        client.add_comment.assert_called_once_with("SCRUM-88", wont_do.comment)


# ---------------------------------------------------------------------------
# Tests: stalled-story detector (METH-115)
# ---------------------------------------------------------------------------


_STALL_NOW = datetime(2026, 9, 11, 12, 0, tzinfo=UTC)


def _jira_ts(now: datetime, *, days_ago: float) -> str:
    """Render a Jira-style ``updated`` timestamp ``days_ago`` before ``now``."""
    return (now - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%S.000+0000")


def _gh_pr_list(*prs: dict[str, str], returncode: int = 0) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(
        args=["gh", "pr", "list"],
        returncode=returncode,
        stdout=json.dumps(list(prs)),
        stderr="",
    )


def _adf_comment(body: str) -> dict[str, Any]:
    return {
        "body": {
            "type": "doc",
            "content": [{"type": "paragraph", "content": [{"type": "text", "text": body}]}],
        }
    }


class TestStalledStoryDetection:
    """The In Progress counterpart of the Waiting-set sweep: warn, never move."""

    def _find(
        self,
        tmp_path: Path,
        *,
        status: str = _TEST_SHAPE.status_in_progress,
        days_ago: float = 5,
        activity: list[tuple[str, str]] | None = None,
        pr_result: subprocess.CompletedProcess[str] | None = None,
        jira_key: str = "SCRUM-88",
        client: MagicMock | None = None,
    ) -> list[StalledStory]:
        stories_dir = tmp_path / "docs" / "stories"
        story_path = _write_reconcile_story(
            stories_dir,
            "stalled-story",
            jira_key=jira_key,
            subdir="stories",
        )
        story = parse_story_file(story_path)
        if client is None:
            client = MagicMock(spec=JiraClient)
            client.dry_run = False
        if activity is None:
            activity = [(jira_key, _jira_ts(_STALL_NOW, days_ago=days_ago))]
        client.search_issue_activity_in_status.return_value = activity
        with patch(
            f"{_SYNC_MOD}.subprocess.run",
            return_value=pr_result if pr_result is not None else _gh_pr_list(),
        ):
            return find_stalled_stories(
                {story.slug: story},
                StatusIndex(statuses={jira_key: status}),
                _TEST_SHAPE,
                stories_dir,
                tmp_path,
                client,
                now=_STALL_NOW,
            )

    def test_silent_in_progress_ticket_with_no_pr_is_flagged(self, tmp_path: Path) -> None:
        stalled = self._find(tmp_path, days_ago=5)

        assert [(s.jira_key, s.story_path, s.days_stalled) for s in stalled] == [
            ("SCRUM-88", "docs/stories/stories/stalled-story.md", 5)
        ]

    def test_recent_activity_under_the_threshold_is_not_flagged(self, tmp_path: Path) -> None:
        assert self._find(tmp_path, days_ago=STALL_THRESHOLD_DAYS - 0.5) == []

    def test_open_pr_matched_by_branch_name_is_not_flagged(self, tmp_path: Path) -> None:
        assert (
            self._find(
                tmp_path,
                pr_result=_gh_pr_list(
                    {"headRefName": "SCRUM-88/stalled-story", "title": "feat: something"}
                ),
            )
            == []
        )

    def test_open_pr_matched_by_title_is_not_flagged(self, tmp_path: Path) -> None:
        assert (
            self._find(
                tmp_path,
                pr_result=_gh_pr_list(
                    {"headRefName": "devin/1757000000-stall", "title": "feat(sync): x (SCRUM-88)"}
                ),
            )
            == []
        )

    def test_open_pr_for_another_ticket_does_not_suppress_the_flag(self, tmp_path: Path) -> None:
        stalled = self._find(
            tmp_path,
            pr_result=_gh_pr_list({"headRefName": "SCRUM-99/other", "title": "feat: other"}),
        )

        assert [s.jira_key for s in stalled] == ["SCRUM-88"]

    def test_inconclusive_pr_lookup_flags_rather_than_stays_silent(self, tmp_path: Path) -> None:
        """Failure direction is *flag*: a missed stall is the expensive outcome."""
        stalled = self._find(tmp_path, pr_result=_gh_pr_list(returncode=1))

        assert [s.jira_key for s in stalled] == ["SCRUM-88"]

    def test_unparseable_pr_lookup_output_flags(self, tmp_path: Path) -> None:
        garbage = subprocess.CompletedProcess(
            args=["gh", "pr", "list"], returncode=0, stdout="not json", stderr=""
        )

        assert [s.jira_key for s in self._find(tmp_path, pr_result=garbage)] == ["SCRUM-88"]

    def test_missing_gh_binary_flags(self, tmp_path: Path) -> None:
        stories_dir = tmp_path / "docs" / "stories"
        story_path = _write_reconcile_story(
            stories_dir, "stalled-story", jira_key="SCRUM-88", subdir="stories"
        )
        story = parse_story_file(story_path)
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.search_issue_activity_in_status.return_value = [
            ("SCRUM-88", _jira_ts(_STALL_NOW, days_ago=5))
        ]

        with patch(f"{_SYNC_MOD}.subprocess.run", side_effect=OSError("gh: not found")):
            stalled = find_stalled_stories(
                {story.slug: story},
                StatusIndex(statuses={"SCRUM-88": _TEST_SHAPE.status_in_progress}),
                _TEST_SHAPE,
                stories_dir,
                tmp_path,
                client,
                now=_STALL_NOW,
            )

        assert [s.jira_key for s in stalled] == ["SCRUM-88"]

    @pytest.mark.parametrize(
        "status",
        [
            _TEST_SHAPE.status_waiting,
            _TEST_SHAPE.status_blocked,
            _TEST_SHAPE.status_in_review,
            _TEST_SHAPE.status_ready_for_agent,
            _TEST_SHAPE.status_to_do,
            _TEST_SHAPE.status_done,
            _TEST_SHAPE.status_wont_do,
        ],
    )
    def test_only_in_progress_is_a_stall_candidate(self, tmp_path: Path, status: str) -> None:
        """Waiting/Blocked are legal, adjudicated end states — not stalls."""
        assert self._find(tmp_path, status=status) == []

    def test_ticket_absent_from_the_activity_read_is_not_flagged(self, tmp_path: Path) -> None:
        """It left In Progress between the two reads; this run cannot pin it down."""
        assert self._find(tmp_path, activity=[]) == []

    def test_dry_run_does_not_touch_jira(self, tmp_path: Path) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = True

        assert self._find(tmp_path, client=client) == []
        client.search_issue_activity_in_status.assert_not_called()


class TestStalledStoryReporting:
    def _stall(self, days_stalled: int = 5) -> StalledStory:
        return StalledStory(
            jira_key="SCRUM-88",
            story_path="docs/stories/stories/stalled-story.md",
            days_stalled=days_stalled,
        )

    def test_comment_names_story_days_and_the_legal_end_states(self) -> None:
        stall = self._stall()

        assert STALLED_STORY_MARKER in stall.comment
        assert stall.story_path in stall.comment
        assert "5 day(s)" in stall.comment
        assert "In Review" in stall.comment
        assert "Blocked" in stall.comment
        assert "Waiting" in stall.comment
        assert "No status was changed" in stall.comment

    def test_comment_is_deduplicated_across_runs(self) -> None:
        stall = self._stall()
        client = MagicMock(spec=JiraClient)
        client._get.side_effect = [
            {"comments": [], "total": 0},
            {"comments": [_adf_comment(stall.comment)], "total": 1},
        ]

        report_stalled_stories([stall], client)
        report_stalled_stories([stall], client)

        client.add_comment.assert_called_once_with("SCRUM-88", stall.comment)
        client.transition_issue.assert_not_called()

    def test_a_longer_stall_does_not_re_comment(self) -> None:
        """The marker omits the day count so the daily cron cannot spam the ticket."""
        first = self._stall(days_stalled=3)
        later = self._stall(days_stalled=9)
        client = MagicMock(spec=JiraClient)
        client._get.return_value = {"comments": [_adf_comment(first.comment)], "total": 1}

        report_stalled_stories([later], client)

        client.add_comment.assert_not_called()
        assert first.marker == later.marker

    def test_unreadable_comments_still_post_the_marker(self) -> None:
        stall = self._stall()
        client = MagicMock(spec=JiraClient)
        client._get.side_effect = RuntimeError("Jira 503")

        report_stalled_stories([stall], client)

        client.add_comment.assert_called_once_with("SCRUM-88", stall.comment)

    def test_a_failing_comment_post_does_not_raise(self) -> None:
        client = MagicMock(spec=JiraClient)
        client._get.return_value = {"comments": [], "total": 0}
        client.add_comment.side_effect = RuntimeError("Jira 500")

        report_stalled_stories([self._stall()], client)

    def test_log_emits_a_warning_annotation_per_stall(
        self, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
    ) -> None:
        with caplog.at_level(logging.WARNING, logger=_SYNC_MOD):
            log_stalled_stories([self._stall()])

        # Bare on stderr, line-start ``::`` intact — a logged annotation would
        # carry a ``WARNING: `` prefix and never reach the Checks UI.
        err = capsys.readouterr().err
        assert err.startswith("::warning::")
        assert "SCRUM-88" in err
        assert "docs/stories/stories/stalled-story.md" in err
        assert "warning only, status unchanged" in caplog.text

    def test_detection_failure_is_absorbed(self, caplog: pytest.LogCaptureFixture) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.search_issue_activity_in_status.side_effect = RuntimeError("Jira 500")

        with (
            caplog.at_level(logging.WARNING, logger=_SYNC_MOD),
            patch(f"{_SYNC_MOD}.find_stalled_stories", side_effect=RuntimeError("Jira 500")),
        ):
            assert (
                detect_and_report_stalled_stories(
                    {},
                    StatusIndex(statuses={}),
                    _TEST_SHAPE,
                    Path("docs/stories"),
                    Path("."),
                    client,
                )
                == []
            )

        assert "Stalled-story detection failed" in caplog.text
        client.add_comment.assert_not_called()
        client.transition_issue.assert_not_called()


# ---------------------------------------------------------------------------
# Tests: sync_story
# ---------------------------------------------------------------------------


class TestSyncStory:
    def test_create_new_story(self) -> None:
        story = StoryMeta(
            slug="new-story",
            path=Path("/fake/docs/stories/phase2/new-story.md"),
            title="New Story",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="Test body",
        )
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.create_issue.return_value = {"key": "SCRUM-100"}
        mock_client.search_by_story_file_url.return_value = None
        mock_client.shape = _TEST_SHAPE

        actions: list[SyncAction] = []
        all_stories: dict[str, StoryMeta] = {"new-story": story}

        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter") as mock_wb:
            key = sync_story(
                story,
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        assert key == "SCRUM-100"
        mock_client.search_by_story_file_url.assert_called_once()
        mock_client.create_issue.assert_called_once()
        mock_wb.assert_called_once_with(
            Path("/fake/docs/stories/phase2/new-story.md"), "SCRUM-100"
        )

        action_types = [a.action for a in actions]
        assert "create" in action_types

    def test_update_existing_story(self) -> None:
        story = StoryMeta(
            slug="existing",
            path=Path("/fake/docs/stories/phase2/existing.md"),
            title="Existing Story",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-50",
            body="Updated body",
        )
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False

        actions: list[SyncAction] = []
        run_sync_passes(
            [story],
            {},
            mock_client,
            actions,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
        )

        assert story.jira_key == "SCRUM-50"
        mock_client.update_issue.assert_called_once()
        mock_client.transition_issue.assert_called_once()

        action_types = [a.action for a in actions]
        assert "update" in action_types
        assert "transition" in action_types

    def test_dedupe_finds_existing_ticket(self) -> None:
        story = StoryMeta(
            slug="deduped",
            path=Path("/fake/docs/stories/phase2/deduped.md"),
            title="Deduped Story",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-PIPE-6.2"],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="Test body",
        )
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.search_by_story_file_url.return_value = "SCRUM-8"
        mock_client.shape = _TEST_SHAPE

        actions: list[SyncAction] = []
        all_stories: dict[str, StoryMeta] = {"deduped": story}

        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter") as mock_wb:
            key = sync_story(
                story,
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        assert key == "SCRUM-8"
        mock_client.create_issue.assert_not_called()
        mock_client.update_issue.assert_called_once()
        mock_wb.assert_called_once_with(Path("/fake/docs/stories/phase2/deduped.md"), "SCRUM-8")
        assert story.jira_key == "SCRUM-8"

        action_types = [a.action for a in actions]
        assert "update" in action_types
        assert any(a.details.get("dedupe") for a in actions)

    def test_cancel_story(self) -> None:
        story = StoryMeta(
            slug="canceled",
            path=Path("/fake/_canceled.md"),
            title="Canceled",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="2h",
            jira_key="SCRUM-60",
            body="",
            is_canceled=True,
        )
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False

        actions: list[SyncAction] = []
        key = sync_story(
            story,
            {},
            mock_client,
            actions,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
        )

        assert key == "SCRUM-60"
        mock_client.transition_issue.assert_called_once_with(
            "SCRUM-60", _TEST_SHAPE.transition_wont_do
        )
        mock_client.add_comment.assert_called_once()

        assert actions[0].action == "cancel"


# ---------------------------------------------------------------------------
# Tests: dedupe key propagation into all_stories for dependency resolution
# ---------------------------------------------------------------------------


class TestDedupeKeyPropagation:
    """Regression tests for METH-33 / CTWR adopter incident.

    The dedupe path in sync_story() must propagate all_stories[story.slug] = story
    after assigning story.jira_key so that later-processed dependent stories can
    resolve dependencies via resolve_slug_to_key(). Without this, target_stories
    and all_stories hold different StoryMeta instances (target_stories re-parsed
    from disk in main()), and the mutation on the target instance never reaches
    the dict dependency resolution consults.

    Critical test-setup requirement: all_stories contains DISTINCT StoryMeta
    instances from the ones passed to sync_story(), mirroring the production
    geometry where main() re-parses target_stories from disk.
    """

    def test_dedupe_dependent_transitions_to_ready_when_dep_is_done(self) -> None:
        """Two stories both take the dedupe path. A is B's dependency.
        A's dep (CTWR-20) resolves to Done. After A is processed, B should
        transition to Ready-for-agent (not Waiting)."""
        # --- Target instances (what sync_story receives) ---
        foundation_target = StoryMeta(
            slug="foundation-a",
            path=Path("/fake/docs/stories/phase2/foundation-a.md"),
            title="Foundation A",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,  # null at parse time — dedupe assigns mid-run
            body="Test body",
        )
        dependent_target = StoryMeta(
            slug="dependent-b",
            path=Path("/fake/docs/stories/phase2/dependent-b.md"),
            title="Dependent B",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=["foundation-a"],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,  # null at parse time — dedupe assigns mid-run
            body="Test body",
        )

        # --- all_stories dict: DISTINCT instances (mirroring load_all_stories()) ---
        all_stories: dict[str, StoryMeta] = {
            "foundation-a": StoryMeta(
                slug="foundation-a",
                path=Path("/fake/docs/stories/phase2/foundation-a.md"),
                title="Foundation A",
                story_type="task",
                labels=["phase2"],
                requirements=["REQ-VIZ-1"],
                depends_on=[],
                parent=None,
                tasks=[],
                estimate="4h",
                jira_key=None,  # disk still shows null
                body="Test body",
            ),
            "dependent-b": StoryMeta(
                slug="dependent-b",
                path=Path("/fake/docs/stories/phase2/dependent-b.md"),
                title="Dependent B",
                story_type="task",
                labels=["phase2"],
                requirements=["REQ-VIZ-1"],
                depends_on=["foundation-a"],
                parent=None,
                tasks=[],
                estimate="4h",
                jira_key=None,  # disk still shows null
                body="Test body",
            ),
        }

        # Verify distinct instances (the whole point of this test geometry)
        assert foundation_target is not all_stories["foundation-a"]
        assert dependent_target is not all_stories["dependent-b"]

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.search_by_story_file_url.side_effect = [
            "CTWR-20",  # foundation-a deduped to CTWR-20
            "CTWR-7",  # dependent-b deduped to CTWR-7
        ]

        # get_issue_status is called:
        # 1) foundation-a's determine_transition: terminal check for CTWR-20
        # 2) dependent-b's determine_transition: terminal check for CTWR-7
        # 3) dependent-b's determine_transition: dep check for CTWR-20
        def get_issue_status_side_effect(key: str) -> str:
            if key == "CTWR-20":
                return _TEST_SHAPE.status_done
            # CTWR-7 is non-protected and NOT already in the Ready target, so
            # the promotion to Ready is a real transition (not a no-op skip).
            return _TEST_SHAPE.status_to_do

        mock_client.get_issue_status.side_effect = get_issue_status_side_effect

        actions: list[SyncAction] = []

        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            # Production order: foundation-a first, dependent-b second.
            run_sync_passes(
                [foundation_target, dependent_target],
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        # B's transition should be Ready-for-agent because A (its dep) is Done
        b_transitions = [
            a for a in actions if a.slug == "dependent-b" and a.action == "transition"
        ]
        assert len(b_transitions) == 1
        assert b_transitions[0].details["transition_id"] == _TEST_SHAPE.transition_ready_for_agent

    def test_dedupe_dependent_transitions_to_waiting_when_dep_not_done(self) -> None:
        """Same geometry but foundation-a's status is NOT Done.
        B should transition to Waiting (existing behavior preserved)."""
        # --- Target instances ---
        foundation_target = StoryMeta(
            slug="foundation-a",
            path=Path("/fake/docs/stories/phase2/foundation-a.md"),
            title="Foundation A",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="Test body",
        )
        dependent_target = StoryMeta(
            slug="dependent-b",
            path=Path("/fake/docs/stories/phase2/dependent-b.md"),
            title="Dependent B",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=["foundation-a"],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="Test body",
        )

        # --- all_stories: DISTINCT instances ---
        all_stories: dict[str, StoryMeta] = {
            "foundation-a": StoryMeta(
                slug="foundation-a",
                path=Path("/fake/docs/stories/phase2/foundation-a.md"),
                title="Foundation A",
                story_type="task",
                labels=["phase2"],
                requirements=["REQ-VIZ-1"],
                depends_on=[],
                parent=None,
                tasks=[],
                estimate="4h",
                jira_key=None,
                body="Test body",
            ),
            "dependent-b": StoryMeta(
                slug="dependent-b",
                path=Path("/fake/docs/stories/phase2/dependent-b.md"),
                title="Dependent B",
                story_type="task",
                labels=["phase2"],
                requirements=["REQ-VIZ-1"],
                depends_on=["foundation-a"],
                parent=None,
                tasks=[],
                estimate="4h",
                jira_key=None,
                body="Test body",
            ),
        }

        assert foundation_target is not all_stories["foundation-a"]
        assert dependent_target is not all_stories["dependent-b"]

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.search_by_story_file_url.side_effect = [
            "CTWR-20",  # foundation-a deduped
            "CTWR-7",  # dependent-b deduped
        ]

        # foundation-a (CTWR-20) is NOT Done — it's in progress
        def get_issue_status_side_effect(key: str) -> str:
            if key == "CTWR-20":
                return _TEST_SHAPE.status_in_progress
            # CTWR-7 is in a non-protected status
            return _TEST_SHAPE.status_ready_for_agent

        mock_client.get_issue_status.side_effect = get_issue_status_side_effect

        actions: list[SyncAction] = []

        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            run_sync_passes(
                [foundation_target, dependent_target],
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        # B's transition should be Waiting because A (its dep) is NOT Done
        b_transitions = [
            a for a in actions if a.slug == "dependent-b" and a.action == "transition"
        ]
        assert len(b_transitions) == 1
        assert b_transitions[0].details["transition_id"] == _TEST_SHAPE.transition_waiting


# ---------------------------------------------------------------------------
# Tests: order-independent transition evaluation (two-pass) — METH-36
# ---------------------------------------------------------------------------


class TestOrderIndependentTransitions:
    """Regression + preservation tests for METH-36 / CTWR 0.5.3 batch incident.

    The pre-fix single loop applied transitions inline inside sync_story(), so
    a dependent processed BEFORE its blocker saw resolve_slug_to_key() -> None
    and landed in Waiting even when the blocker was already Done. The two-pass
    orchestration (run_sync_passes) defers transition evaluation until every
    target key is resolved, making the outcome independent of processing order.

    These tests drive the production orchestration entry point (run_sync_passes)
    rather than hand-reordered sync_story() calls, and use DISTINCT StoryMeta
    instances in all_stories vs. the target list (mirroring main() re-parsing
    target_stories from disk) with all jira_key values None at parse time — the
    keys are assigned mid-run by the production dedupe code.
    """

    @staticmethod
    def _story(
        slug: str, *, depends_on: list[str] | None = None, labels: list[str] | None = None
    ) -> StoryMeta:
        return StoryMeta(
            slug=slug,
            path=Path(f"/fake/docs/stories/phase2/{slug}.md"),
            title=slug.replace("-", " ").title(),
            story_type="task",
            labels=labels or ["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=depends_on or [],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,  # null at parse time — dedupe assigns mid-run
            body="Test body",
        )

    def test_dependent_before_blocker_still_resolves_to_ready(self) -> None:
        """CTWR geometry: the dependent's slug sorts BEFORE its blocker's and
        is processed first, all keys null at parse time, both take the dedupe
        path. With the blocker's deduped ticket Done, the dependent must
        transition to Ready-for-agent (NOT Waiting) in the same run.

        This test FAILS against the pre-fix inline-transition code (the
        dependent is evaluated before the blocker's key is resolved).
        """
        # Reverse-alphabetical dependency: aaa-dependent depends on zzz-foundation.
        dependent_target = self._story("aaa-dependent", depends_on=["zzz-foundation"])
        blocker_target = self._story("zzz-foundation")

        # DISTINCT instances in all_stories (mirrors load_all_stories()).
        all_stories: dict[str, StoryMeta] = {
            "aaa-dependent": self._story("aaa-dependent", depends_on=["zzz-foundation"]),
            "zzz-foundation": self._story("zzz-foundation"),
        }
        assert dependent_target is not all_stories["aaa-dependent"]
        assert blocker_target is not all_stories["zzz-foundation"]

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        # Processing order is [dependent, blocker] — dependent deduped first.
        mock_client.search_by_story_file_url.side_effect = ["CTWR-7", "CTWR-20"]

        def status(key: str) -> str:
            if key == "CTWR-20":  # blocker is Done
                return _TEST_SHAPE.status_done
            # dependent: non-protected and NOT already in the Ready target, so
            # the Waiting→Ready promotion is a real transition (not a no-op).
            return _TEST_SHAPE.status_to_do

        mock_client.get_issue_status.side_effect = status

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            run_sync_passes(
                [dependent_target, blocker_target],  # dependent FIRST
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        dep_transitions = [
            a for a in actions if a.slug == "aaa-dependent" and a.action == "transition"
        ]
        assert len(dep_transitions) == 1
        assert (
            dep_transitions[0].details["transition_id"] == _TEST_SHAPE.transition_ready_for_agent
        )
        assert dep_transitions[0].details["transition_id"] != _TEST_SHAPE.transition_waiting
        mock_client.transition_issue.assert_any_call(
            "CTWR-7", _TEST_SHAPE.transition_ready_for_agent
        )

    def test_protected_status_own_ticket_is_skipped(self) -> None:
        """A story whose OWN ticket is in a protected status records
        transition_skipped (terminal_state) and makes no transition call."""
        story = self._story("done-story")
        all_stories = {"done-story": self._story("done-story")}

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.search_by_story_file_url.return_value = "CTWR-99"
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_done

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            run_sync_passes(
                [story],
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        skipped = [a for a in actions if a.action == "transition_skipped"]
        assert len(skipped) == 1
        assert skipped[0].details["reason"] == "terminal_state"
        mock_client.transition_issue.assert_not_called()

    def test_in_flight_own_ticket_is_skipped_scoping_commit_sequence(self) -> None:
        """CTWR-36 regression (sync-never-demotes-in-flight-tickets): a story
        file changed on main (e.g. the router playbook's scoping-notes commit)
        while its ticket is In Review. The sync UPDATE pass must record
        transition_skipped (in_flight) and issue NO transition, no
        routing-label write, and no assignee write."""
        story = self._story("in-flight-story")
        all_stories = {"in-flight-story": self._story("in-flight-story")}

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.search_by_story_file_url.return_value = "CTWR-36"
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_in_review

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            run_sync_passes(
                [story],
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        skipped = [a for a in actions if a.action == "transition_skipped"]
        assert len(skipped) == 1
        assert skipped[0].details["reason"] == "in_flight"
        mock_client.transition_issue.assert_not_called()
        mock_client.add_label.assert_not_called()
        mock_client.assign_issue.assert_not_called()

    def test_already_in_target_ready_records_reason_and_no_transition(self) -> None:
        """No-op suppression (RWY-11): a dep-free story whose ticket already
        sits in Ready records transition_skipped(already_in_target) and issues
        NO transition — a Ready→Ready re-fire would spawn a duplicate session."""
        story = self._story("already-ready-story")
        all_stories = {"already-ready-story": self._story("already-ready-story")}

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.search_by_story_file_url.return_value = "CTWR-88"
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_ready_for_agent

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            run_sync_passes(
                [story],
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        skipped = [a for a in actions if a.action == "transition_skipped"]
        assert len(skipped) == 1
        assert skipped[0].details["reason"] == "already_in_target"
        mock_client.transition_issue.assert_not_called()

    def test_reconcile_sweep_jql_is_waiting_scoped(self) -> None:
        """Companion to the in-flight guard: the sweep's JQL selects only
        Waiting-status issues, so in-flight tickets can never enter its
        promotion set."""
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = True
        mock_client.project_key = "CTWR"

        actions: list[SyncAction] = []
        reconcile_waiting_set(
            {},
            mock_client,
            actions,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
        )

        skipped = [a for a in actions if a.action == "reconcile_skipped"]
        assert len(skipped) == 1
        jql = skipped[0].details["jql"]
        assert f'status = "{_TEST_SHAPE.status_waiting}"' in jql
        assert f'"{_TEST_SHAPE.status_in_progress}"' not in jql
        assert f'"{_TEST_SHAPE.status_in_review}"' not in jql

    def test_manual_gate_goes_to_to_do(self) -> None:
        """A manual-gate story transitions to To Do regardless of order."""
        story = self._story("gated-story", labels=["phase2", "manual-gate"])
        all_stories = {"gated-story": self._story("gated-story", labels=["phase2", "manual-gate"])}

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.search_by_story_file_url.return_value = "CTWR-50"
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_ready_for_agent

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            run_sync_passes(
                [story],
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        transitions = [a for a in actions if a.action == "transition"]
        assert len(transitions) == 1
        assert transitions[0].details["transition_id"] == _TEST_SHAPE.transition_to_do

    def test_waiting_preserved_when_dependency_unresolved(self) -> None:
        """A dependency slug that resolves to no key anywhere keeps the
        dependent in Waiting (genuine dep-block preserved)."""
        story = self._story("needs-missing", depends_on=["nonexistent-slug"])
        all_stories = {
            "needs-missing": self._story("needs-missing", depends_on=["nonexistent-slug"])
        }

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.search_by_story_file_url.return_value = "CTWR-60"
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_ready_for_agent

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            run_sync_passes(
                [story],
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        transitions = [a for a in actions if a.action == "transition"]
        assert len(transitions) == 1
        assert transitions[0].details["transition_id"] == _TEST_SHAPE.transition_waiting

    def test_dry_run_records_plan_but_makes_no_mutations(self) -> None:
        """Dry-run: transition actions are planned, but no Jira mutation
        calls (update/create/transition) are made."""
        story = self._story("dry-story")
        story.jira_key = "CTWR-70"  # existing ticket -> update path
        all_stories = {"dry-story": self._story("dry-story")}

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = True

        actions: list[SyncAction] = []
        run_sync_passes(
            [story],
            all_stories,
            mock_client,
            actions,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
        )

        # A transition was planned (recorded as an action)...
        assert any(a.action == "transition" for a in actions)
        # ...but no Jira mutation calls happened.
        mock_client.transition_issue.assert_not_called()
        mock_client.update_issue.assert_not_called()
        mock_client.create_issue.assert_not_called()

    def test_dependency_cycle_neither_hangs_nor_crashes(self) -> None:
        """A depends_on cycle (A->B->A) is handled naturally by two-pass:
        neither member's dep is Done, so both land in Waiting; no hang, no
        crash (two-pass performs no graph traversal, so a cycle cannot loop)."""
        a_target = self._story("cycle-a", depends_on=["cycle-b"])
        b_target = self._story("cycle-b", depends_on=["cycle-a"])
        all_stories = {
            "cycle-a": self._story("cycle-a", depends_on=["cycle-b"]),
            "cycle-b": self._story("cycle-b", depends_on=["cycle-a"]),
        }

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.search_by_story_file_url.side_effect = ["CTWR-1", "CTWR-2"]
        # Neither ticket is Done; both are in a sync-owned status (To Do).
        # (Was status_in_progress before the in-flight guard — In Progress is
        # now hands-off per sync-never-demotes-in-flight-tickets, so the
        # fixture uses To Do to keep this test about cycle handling.)
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_to_do

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            run_sync_passes(
                [a_target, b_target],
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        transitions = {a.slug: a for a in actions if a.action == "transition"}
        assert transitions["cycle-a"].details["transition_id"] == _TEST_SHAPE.transition_waiting
        assert transitions["cycle-b"].details["transition_id"] == _TEST_SHAPE.transition_waiting

    def test_parents_before_children_still_governs_create_order(self) -> None:
        """Pass 1 still creates parents before children (sort_stories_for_processing
        governs create order) so sub-task creation resolves the parent's key.

        The ordering itself is unit-tested in TestSortStoriesForProcessing;
        here we confirm run_sync_passes preserves that order in pass 1 and that
        the child subtask's create fields carry the parent's freshly-created key.
        """
        parent = self._story("aaa-parent")
        child = StoryMeta(
            slug="bbb-child",
            path=Path("/fake/docs/stories/phase2/bbb-child.md"),
            title="Bbb Child",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=[],
            parent="aaa-parent",
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="Test body",
        )
        all_stories: dict[str, StoryMeta] = {"aaa-parent": parent, "bbb-child": child}

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.search_by_story_file_url.return_value = None  # create path
        mock_client.create_issue.side_effect = [{"key": "CTWR-100"}, {"key": "CTWR-101"}]
        mock_client.get_existing_links.return_value = []
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_ready_for_agent

        actions: list[SyncAction] = []
        ordered = sort_stories_for_processing([child, parent])  # parent first
        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            run_sync_passes(
                ordered,
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        create_slugs = [a.slug for a in actions if a.action == "create"]
        assert create_slugs == ["aaa-parent", "bbb-child"]
        # The child's create fields carry the parent's freshly-created key.
        child_create = next(a for a in actions if a.action == "create" and a.slug == "bbb-child")
        assert child_create.details["fields"]["parent"] == {"key": "CTWR-100"}


# ---------------------------------------------------------------------------
# Tests: field mapping
# ---------------------------------------------------------------------------


class TestFieldMapping:
    def test_build_jira_fields_basic(self) -> None:
        story = StoryMeta(
            slug="test-fields",
            path=Path("/fake/docs/stories/phase2/test-fields.md"),
            title="Test Fields",
            story_type="task",
            labels=["phase2", "api"],
            requirements=["REQ-VIZ-1", "REQ-PIPE-2"],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="8h",
            jira_key=None,
            body="Test body",
        )
        fields = build_jira_fields(
            story,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
        )

        assert fields["summary"] == "Test Fields"
        assert fields["project"] == {"key": "SCRUM"}
        assert fields["issuetype"] == {"id": _TEST_SHAPE.issue_type_story}
        assert _TEST_SHAPE.cf_requirement_ids in fields
        assert fields[_TEST_SHAPE.cf_requirement_ids] == "REQ-VIZ-1, REQ-PIPE-2"
        assert _TEST_SHAPE.cf_agent_estimate in fields
        assert fields[_TEST_SHAPE.cf_agent_estimate] == 8.0

    def test_build_jira_fields_subtask(self) -> None:
        story = StoryMeta(
            slug="child-task",
            path=Path("/fake/docs/stories/phase2/child-task.md"),
            title="Child Task",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-10"],
            depends_on=[],
            parent="parent-story",
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="Test body",
        )
        fields = build_jira_fields(
            story,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
        )

        assert fields["issuetype"] == {"id": _TEST_SHAPE.issue_type_subtask}

    def test_labels_include_phase(self) -> None:
        story = StoryMeta(
            slug="label-test",
            path=Path("/fake/docs/stories/phase2/label-test.md"),
            title="Label Test",
            story_type="task",
            labels=["api", "foundation"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="2h",
            jira_key=None,
            body="Test",
        )
        fields = build_jira_fields(
            story,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
        )

        assert "phase2" in fields["labels"]
        assert "api" in fields["labels"]
        assert "foundation" in fields["labels"]


# ---------------------------------------------------------------------------
# Tests: derive_phase
# ---------------------------------------------------------------------------


class TestDerivePhase:
    def test_phase2(self) -> None:
        story = StoryMeta(
            slug="test",
            path=Path("/repo/docs/stories/phase2/test.md"),
            title="Test",
            story_type="task",
            labels=[],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="2h",
            jira_key=None,
            body="",
        )
        assert derive_phase(story, Path("/repo/docs/stories"), DEFAULT_PHASE_REGEX) == "phase2"

    def test_phase1(self) -> None:
        story = StoryMeta(
            slug="test",
            path=Path("/repo/docs/stories/phase1/test.md"),
            title="Test",
            story_type="task",
            labels=[],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="2h",
            jira_key=None,
            body="",
        )
        assert derive_phase(story, Path("/repo/docs/stories"), DEFAULT_PHASE_REGEX) == "phase1"

    def test_no_phase_regex_disables_phase(self) -> None:
        story = StoryMeta(
            slug="test",
            path=Path("/repo/docs/stories/phase2/test.md"),
            title="Test",
            story_type="task",
            labels=[],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="2h",
            jira_key=None,
            body="",
        )
        assert derive_phase(story, Path("/repo/docs/stories"), "") is None

    def test_non_matching_dir_returns_none(self) -> None:
        story = StoryMeta(
            slug="test",
            path=Path("/repo/docs/stories/backlog/test.md"),
            title="Test",
            story_type="task",
            labels=[],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="2h",
            jira_key=None,
            body="",
        )
        assert derive_phase(story, Path("/repo/docs/stories"), DEFAULT_PHASE_REGEX) is None


# ---------------------------------------------------------------------------
# Tests: story file URL
# ---------------------------------------------------------------------------


class TestBuildStoryFileUrl:
    def test_url_construction(self) -> None:
        story = StoryMeta(
            slug="test",
            path=Path("/repo/docs/stories/phase2/test.md"),
            title="Test",
            story_type="task",
            labels=[],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="2h",
            jira_key=None,
            body="",
        )
        url = build_story_file_url(story, _TEST_REPO_URL, Path("/repo"))
        expected = (
            "https://github.com/whiteout59/centralized-pipeline-ui"
            "/blob/main/docs/stories/phase2/test.md"
        )
        assert url == expected


# ---------------------------------------------------------------------------
# Tests: dry-run mode (JiraClient)
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Tests: sort_stories_for_processing (topological ordering)
# ---------------------------------------------------------------------------


class TestSortStoriesForProcessing:
    def _make_story(self, slug: str, parent: str | None = None) -> StoryMeta:
        return StoryMeta(
            slug=slug,
            path=Path(f"/fake/docs/stories/phase1/{slug}.md"),
            title=slug,
            story_type="task",
            labels=[],
            requirements=[],
            depends_on=[],
            parent=parent,
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="",
        )

    def test_parents_before_children(self) -> None:
        child = self._make_story("child", parent="parent-story")
        parent = self._make_story("parent-story")
        # Feed children first to prove re-ordering happens
        result = sort_stories_for_processing([child, parent])
        slugs = [s.slug for s in result]
        assert slugs.index("parent-story") < slugs.index("child")

    def test_all_parents_first(self) -> None:
        stories = [
            self._make_story("child-a", parent="parent-x"),
            self._make_story("parent-x"),
            self._make_story("child-b", parent="parent-y"),
            self._make_story("parent-y"),
            self._make_story("standalone"),
        ]
        result = sort_stories_for_processing(stories)
        slugs = [s.slug for s in result]
        # All parents (parent is None) come before any children
        parent_slugs = [s for s in slugs if s in {"parent-x", "parent-y", "standalone"}]
        child_slugs = [s for s in slugs if s in {"child-a", "child-b"}]
        assert slugs == parent_slugs + child_slugs

    def test_existing_24_story_library(self) -> None:
        """Verify ordering for a representative set matching the real repo."""
        stories = [
            self._make_story("data-model-walkthrough-doc", parent="system-of-record-foundation"),
            self._make_story("schema-ddl-and-migration", parent="system-of-record-foundation"),
            self._make_story("system-of-record-foundation"),
            self._make_story("sqlalchemy-orm-models", parent="system-of-record-foundation"),
            self._make_story("api-app-skeleton-and-cors"),
            self._make_story("board-read-endpoint"),
        ]
        result = sort_stories_for_processing(stories)
        slugs = [s.slug for s in result]
        parent_idx = slugs.index("system-of-record-foundation")
        for child in [
            "data-model-walkthrough-doc",
            "schema-ddl-and-migration",
            "sqlalchemy-orm-models",
        ]:
            assert slugs.index(child) > parent_idx


# ---------------------------------------------------------------------------
# Tests: build_jira_fields parent inclusion
# ---------------------------------------------------------------------------


class TestBuildJiraFieldsParent:
    def test_subtask_includes_parent_key(self) -> None:
        parent = StoryMeta(
            slug="parent-story",
            path=Path("/fake/docs/stories/phase2/parent-story.md"),
            title="Parent",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-10",
            body="",
        )
        child = StoryMeta(
            slug="child-task",
            path=Path("/fake/docs/stories/phase2/child-task.md"),
            title="Child Task",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=[],
            parent="parent-story",
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="",
        )
        all_stories = {"parent-story": parent, "child-task": child}
        fields = build_jira_fields(
            child,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
            all_stories,
        )
        assert fields["parent"] == {"key": "SCRUM-10"}
        assert fields["issuetype"] == {"id": _TEST_SHAPE.issue_type_subtask}

    def test_non_subtask_has_no_parent_field(self) -> None:
        story = StoryMeta(
            slug="standalone",
            path=Path("/fake/docs/stories/phase2/standalone.md"),
            title="Standalone",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="",
        )
        fields = build_jira_fields(
            story,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
            {},
        )
        assert "parent" not in fields


# ---------------------------------------------------------------------------
# Tests: URL field has no markdown wrapping
# ---------------------------------------------------------------------------


class TestUrlFieldNoWrapping:
    def test_story_file_url_no_underscores(self) -> None:
        story = StoryMeta(
            slug="test-url",
            path=Path("/fake/docs/stories/phase2/test-url.md"),
            title="Test URL",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="2h",
            jira_key=None,
            body="",
        )
        fields = build_jira_fields(
            story,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
            {},
        )
        url = fields[_TEST_SHAPE.cf_story_file]
        assert not url.startswith("__"), f"URL should not start with __: {url}"
        assert not url.endswith("__"), f"URL should not end with __: {url}"
        assert url.startswith("https://")


class TestJiraClientDryRun:
    def test_oauth_client_credentials_use_gateway_and_bearer_auth(
        self,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        token_response = MagicMock()
        token_response.status_code = 200
        token_response.json.return_value = {"access_token": " exchanged-token \n"}

        with patch(f"{_AUTH_MOD}.requests.post", return_value=token_response) as post:
            config = resolve_jira_auth_config(
                {
                    "JIRA_CLOUD_ID": "cloud-123",
                    "JIRA_OAUTH_CLIENT_ID": " client-id \n",
                    "JIRA_OAUTH_CLIENT_SECRET": " client-secret \n",
                },
                dry_run=False,
            )

        post.assert_called_once_with(
            "https://api.atlassian.com/oauth/token",
            json={
                "grant_type": "client_credentials",
                "client_id": "client-id",
                "client_secret": "client-secret",
            },
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            timeout=30,
        )

        with caplog.at_level(logging.INFO, logger="methodology_framework.jira_client"):
            client = JiraClient(
                base_url=config.base_url,
                project_key="METH",
                oauth_access_token=config.oauth_access_token,
            )

        assert client.base_url == "https://api.atlassian.com/ex/jira/cloud-123"
        assert client.session.auth is None
        assert client.session.headers["Authorization"] == "Bearer exchanged-token"
        assert "api.atlassian.com/ex/jira/cloud-123" in caplog.text
        assert "exchanged-token" not in caplog.text

    def test_client_rejects_missing_oauth_access_token(self) -> None:
        with pytest.raises(ValueError, match="JIRA_OAUTH_CLIENT_ID"):
            JiraClient(
                base_url="https://api.atlassian.com/ex/jira/cloud-123",
                project_key="METH",
                oauth_access_token="",
            )

    def test_oauth_token_exchange_non_2xx_fails_clearly(self) -> None:
        token_response = MagicMock()
        token_response.status_code = 401
        token_response.text = (
            "\u003chtml\u003e"
            '{"error":"invalid_client","client_secret":"client-secret"}'
            "\u003c/html\u003e"
        )

        with patch(f"{_AUTH_MOD}.requests.post", return_value=token_response):
            with pytest.raises(ValueError) as excinfo:
                resolve_jira_auth_config(
                    {
                        "JIRA_CLOUD_ID": "cloud-123",
                        "JIRA_OAUTH_CLIENT_ID": "client-id",
                        "JIRA_OAUTH_CLIENT_SECRET": "client-secret",
                    },
                    dry_run=False,
                )

        message = str(excinfo.value)
        assert "status 401" in message
        assert "invalid_client" in message
        assert "\u003chtml\u003e" not in message
        assert "\\u003chtml\\u003e" in message
        assert "client-secret" not in message

    def test_oauth_token_exchange_requires_access_token_in_response(self) -> None:
        token_response = MagicMock()
        token_response.status_code = 200
        token_response.json.return_value = {"token_type": "Bearer"}

        with patch(f"{_AUTH_MOD}.requests.post", return_value=token_response):
            with pytest.raises(ValueError, match="access_token"):
                resolve_jira_auth_config(
                    {
                        "JIRA_CLOUD_ID": "cloud-123",
                        "JIRA_OAUTH_CLIENT_ID": "client-id",
                        "JIRA_OAUTH_CLIENT_SECRET": "client-secret",
                    },
                    dry_run=False,
                )

    def test_requires_cloud_id(self) -> None:
        with pytest.raises(ValueError, match="JIRA_CLOUD_ID"):
            resolve_jira_auth_config(
                {
                    "JIRA_OAUTH_CLIENT_ID": "client-id",
                    "JIRA_OAUTH_CLIENT_SECRET": "client-secret",
                },
                dry_run=False,
            )

    @pytest.mark.parametrize(
        "env",
        [
            {"JIRA_CLOUD_ID": "cloud-123"},
            {"JIRA_CLOUD_ID": "cloud-123", "JIRA_OAUTH_CLIENT_ID": "client-id"},
            {"JIRA_CLOUD_ID": "cloud-123", "JIRA_OAUTH_CLIENT_SECRET": "client-secret"},
        ],
    )
    def test_requires_both_client_credentials(self, env: dict[str, str]) -> None:
        with pytest.raises(
            ValueError,
            match="JIRA_OAUTH_CLIENT_ID and JIRA_OAUTH_CLIENT_SECRET",
        ):
            resolve_jira_auth_config(env, dry_run=False)

    def test_retired_basic_auth_env_is_not_honored(self) -> None:
        """METH-61: basic-auth env vars no longer authenticate anything."""
        with pytest.raises(
            ValueError,
            match="JIRA_OAUTH_CLIENT_ID and JIRA_OAUTH_CLIENT_SECRET",
        ):
            resolve_jira_auth_config(
                {
                    "JIRA_CLOUD_ID": "cloud-123",
                    "JIRA_BASE_URL": "https://invoicecloud.atlassian.net",
                    "JIRA_API_TOKEN": "api-token",
                },
                dry_run=False,
            )

    def test_retired_pre_minted_access_token_is_not_honored(self) -> None:
        """METH-61: JIRA_OAUTH_ACCESS_TOKEN is no longer read."""
        with pytest.raises(
            ValueError,
            match="JIRA_OAUTH_CLIENT_ID and JIRA_OAUTH_CLIENT_SECRET",
        ):
            resolve_jira_auth_config(
                {
                    "JIRA_CLOUD_ID": "cloud-123",
                    "JIRA_OAUTH_ACCESS_TOKEN": "oauth-secret-token",
                },
                dry_run=False,
            )

    @pytest.mark.parametrize(
        ("env_name", "value"),
        [
            ("JIRA_OAUTH_CLIENT_ID", "client\nid"),
            ("JIRA_OAUTH_CLIENT_SECRET", "secret\rvalue"),
        ],
    )
    def test_rejects_client_credential_embedded_newline(
        self,
        env_name: str,
        value: str,
    ) -> None:
        env = {
            "JIRA_CLOUD_ID": "cloud-123",
            "JIRA_OAUTH_CLIENT_ID": "client-id",
            "JIRA_OAUTH_CLIENT_SECRET": "client-secret",
        }
        env[env_name] = value

        with pytest.raises(ValueError, match=env_name):
            resolve_jira_auth_config(env, dry_run=False)

    def test_dry_run_search_no_network(self) -> None:
        client = JiraClient(
            base_url="https://example.atlassian.net",
            project_key="TEST",
            oauth_access_token="fake-token",
            dry_run=True,
        )
        client.shape = _TEST_SHAPE
        result = client.search_by_story_file_url(
            "https://github.com/org/repo/blob/main/docs/stories/phase2/test.md"
        )
        assert result is None

    def test_dry_run_create_no_network(self) -> None:
        client = JiraClient(
            base_url="https://example.atlassian.net",
            project_key="TEST",
            oauth_access_token="fake-token",
            dry_run=True,
        )
        result = client.create_issue({"summary": "Test"})
        assert result == {}

    def test_dry_run_update_no_network(self) -> None:
        client = JiraClient(
            base_url="https://example.atlassian.net",
            project_key="TEST",
            oauth_access_token="fake-token",
            dry_run=True,
        )
        client.update_issue("SCRUM-1", {"summary": "Updated"})

    def test_dry_run_transition_no_network(self) -> None:
        client = JiraClient(
            base_url="https://example.atlassian.net",
            project_key="TEST",
            oauth_access_token="fake-token",
            dry_run=True,
        )
        client.transition_issue("SCRUM-1", "2")


# ---------------------------------------------------------------------------
# Tests: dependency link direction (regression for METH-15)
# ---------------------------------------------------------------------------


class TestDependencyLinkDirection:
    """Regression tests for METH-15: Jira dependency link direction.

    For story A with depends_on: [B], the Jira link must represent
    B as blocking A — i.e., B is the blocker and A is the blocked issue.
    """

    def test_link_direction_blocker_is_prerequisite(self) -> None:
        """create_issue_link must be called with prerequisite as first arg
        (blocker/inward) and dependent as second arg (blocked/outward)."""
        dep_story = StoryMeta(
            slug="prerequisite-story",
            path=Path("/fake/docs/stories/phase2/prerequisite-story.md"),
            title="Prerequisite Story",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-10",
            body="",
        )
        story = StoryMeta(
            slug="dependent-story",
            path=Path("/fake/docs/stories/phase2/dependent-story.md"),
            title="Dependent Story",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-2"],
            depends_on=["prerequisite-story"],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="Test body",
        )
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.create_issue.return_value = {"key": "SCRUM-20"}
        mock_client.search_by_story_file_url.return_value = None
        mock_client.get_existing_links.return_value = []
        mock_client.shape = _TEST_SHAPE

        all_stories: dict[str, StoryMeta] = {
            "prerequisite-story": dep_story,
            "dependent-story": story,
        }
        actions: list[SyncAction] = []

        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            sync_story(
                story,
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        # Verify create_issue_link called with correct direction:
        # blocker (prerequisite) first, blocked (dependent) second
        mock_client.create_issue_link.assert_called_once_with(
            "SCRUM-10",  # blocker_key (prerequisite B)
            "SCRUM-20",  # blocked_key (dependent A)
            _TEST_SHAPE.link_type_blocks,
        )

    def test_link_action_details_use_blocker_blocked_keys(self) -> None:
        """SyncAction details must use blocker_key and blocked_key naming."""
        dep_story = StoryMeta(
            slug="blocker",
            path=Path("/fake/docs/stories/phase2/blocker.md"),
            title="Blocker",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-5",
            body="",
        )
        story = StoryMeta(
            slug="blocked",
            path=Path("/fake/docs/stories/phase2/blocked.md"),
            title="Blocked",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-2"],
            depends_on=["blocker"],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="Test body",
        )
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.create_issue.return_value = {"key": "SCRUM-30"}
        mock_client.search_by_story_file_url.return_value = None
        mock_client.get_existing_links.return_value = []
        mock_client.shape = _TEST_SHAPE

        all_stories: dict[str, StoryMeta] = {
            "blocker": dep_story,
            "blocked": story,
        }
        actions: list[SyncAction] = []

        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            sync_story(
                story,
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        link_actions = [a for a in actions if a.action == "link"]
        assert len(link_actions) == 1
        details = link_actions[0].details
        assert details["blocker_key"] == "SCRUM-5"
        assert details["blocked_key"] == "SCRUM-30"

    def test_duplicate_link_not_created(self) -> None:
        """When an equivalent link already exists, no new link is created."""
        dep_story = StoryMeta(
            slug="prereq",
            path=Path("/fake/docs/stories/phase2/prereq.md"),
            title="Prereq",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-1",
            body="",
        )
        story = StoryMeta(
            slug="dep",
            path=Path("/fake/docs/stories/phase2/dep.md"),
            title="Dep",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-2"],
            depends_on=["prereq"],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="Test body",
        )
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.create_issue.return_value = {"key": "SCRUM-40"}
        mock_client.search_by_story_file_url.return_value = None
        # Simulate an existing link where SCRUM-1 already blocks SCRUM-40
        mock_client.get_existing_links.return_value = [
            {
                "type": {"id": _TEST_SHAPE.link_type_blocks},
                "inwardIssue": {"key": "SCRUM-1"},
            }
        ]
        mock_client.shape = _TEST_SHAPE

        all_stories: dict[str, StoryMeta] = {
            "prereq": dep_story,
            "dep": story,
        }
        actions: list[SyncAction] = []

        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            sync_story(
                story,
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        # create_issue_link should NOT be called — link already exists
        mock_client.create_issue_link.assert_not_called()
        # No "link" action should be recorded
        link_actions = [a for a in actions if a.action == "link"]
        assert len(link_actions) == 0

    def test_unresolved_dependency_skips_link_and_logs(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A dependency slug absent from the corpus logs a warning and skips its
        link without failing the sync; one created earlier in the same run is
        resolved in pass 2 and linked."""
        made_this_run = _make_story_meta("made-this-run")
        story = StoryMeta(
            slug="has-missing-dep",
            path=Path("/repo/docs/stories/phase2/has-missing-dep.md"),
            title="Has Missing Dep",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=["nonexistent-story", "made-this-run"],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="Test body",
        )
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.create_issue.side_effect = [{"key": "SCRUM-49"}, {"key": "SCRUM-50"}]
        mock_client.search_by_story_file_url.return_value = None
        mock_client.get_existing_links.return_value = []
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_to_do
        mock_client.shape = _TEST_SHAPE

        all_stories: dict[str, StoryMeta] = {
            "made-this-run": made_this_run,
            "has-missing-dep": story,
        }
        actions: list[SyncAction] = []

        with (
            patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"),
            caplog.at_level(logging.WARNING),
        ):
            run_sync_passes(
                [made_this_run, story],
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/repo"),
                Path("/repo/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        # Sync should succeed — not fail entirely
        assert story.jira_key == "SCRUM-50"
        # Only the resolvable dependency is linked
        link_actions = [a for a in actions if a.action == "link"]
        assert [a.details for a in link_actions] == [
            {"blocker_key": "SCRUM-49", "blocked_key": "SCRUM-50"}
        ]
        mock_client.create_issue_link.assert_called_once_with(
            "SCRUM-49", "SCRUM-50", _TEST_SHAPE.link_type_blocks
        )
        # A clear warning should be logged for the absent one only
        assert any("nonexistent-story" in r.message for r in caplog.records)
        assert any("cannot be resolved" in r.message for r in caplog.records)
        assert not any("'made-this-run'" in r.message for r in caplog.records)

    def test_multiple_deps_creates_correct_links(self) -> None:
        """Multiple depends_on entries each create a correctly-directed link."""
        dep_a = StoryMeta(
            slug="dep-a",
            path=Path("/fake/docs/stories/phase2/dep-a.md"),
            title="Dep A",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-A",
            body="",
        )
        dep_b = StoryMeta(
            slug="dep-b",
            path=Path("/fake/docs/stories/phase2/dep-b.md"),
            title="Dep B",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-B",
            body="",
        )
        story = StoryMeta(
            slug="multi-dep",
            path=Path("/fake/docs/stories/phase2/multi-dep.md"),
            title="Multi Dep",
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-2"],
            depends_on=["dep-a", "dep-b"],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="Test body",
        )
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.create_issue.return_value = {"key": "SCRUM-60"}
        mock_client.search_by_story_file_url.return_value = None
        mock_client.get_existing_links.return_value = []
        mock_client.shape = _TEST_SHAPE

        all_stories: dict[str, StoryMeta] = {
            "dep-a": dep_a,
            "dep-b": dep_b,
            "multi-dep": story,
        }
        actions: list[SyncAction] = []

        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            sync_story(
                story,
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        # Both links should be created with correct direction
        assert mock_client.create_issue_link.call_count == 2
        calls = mock_client.create_issue_link.call_args_list
        # First dep: dep-a (SCRUM-A) blocks multi-dep (SCRUM-60)
        assert calls[0].args == ("SCRUM-A", "SCRUM-60", _TEST_SHAPE.link_type_blocks)
        # Second dep: dep-b (SCRUM-B) blocks multi-dep (SCRUM-60)
        assert calls[1].args == ("SCRUM-B", "SCRUM-60", _TEST_SHAPE.link_type_blocks)


# ---------------------------------------------------------------------------
# Tests: UPDATE-path dependency-link reconciliation (METH-43)
# ---------------------------------------------------------------------------


class TestUpdatePathLinkReconciliation:
    """METH-43: on UPDATE, converge managed dependency links to depends_on.

    Adds missing managed ("is blocked by") links with the same direction the
    CREATE path uses, removes stale links the sync owns, and never touches
    links of other types or cross-project links.
    """

    @staticmethod
    def _story(slug: str, *, jira_key: str, depends_on: list[str] | None = None) -> StoryMeta:
        return StoryMeta(
            slug=slug,
            path=Path(f"/fake/docs/stories/phase2/{slug}.md"),
            title=slug.replace("-", " ").title(),
            story_type="task",
            labels=["phase2"],
            requirements=["REQ-VIZ-1"],
            depends_on=depends_on or [],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=jira_key,
            body="Test body",
        )

    def _run_update(
        self,
        story: StoryMeta,
        all_stories: dict[str, StoryMeta],
        current_links: list[tuple[str, str, str, str]],
    ) -> tuple[MagicMock, list[SyncAction]]:
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.project_key = "SCRUM"
        mock_client.get_issue_links.return_value = current_links
        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            sync_story(
                story,
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )
        return mock_client, actions

    def test_desired_dependency_links_resolves_and_drops_unresolved(self) -> None:
        """The shared helper resolves depends_on to keys and drops unresolved."""
        dep_a = self._story("dep-a", jira_key="SCRUM-A")
        dep_b = self._story("dep-b", jira_key="SCRUM-B")
        story = self._story("story", jira_key="SCRUM-1", depends_on=["dep-a", "dep-b", "ghost"])
        all_stories = {"dep-a": dep_a, "dep-b": dep_b, "story": story}
        assert desired_dependency_links(story, all_stories) == {"SCRUM-A", "SCRUM-B"}

    def test_update_adds_missing_link_with_create_direction(self) -> None:
        """Missing managed link is created blocker-first/blocked-second, matching
        the CREATE-path direction (regression for METH-15, extended to UPDATE)."""
        blocker = self._story("prerequisite-story", jira_key="SCRUM-10")
        story = self._story(
            "dependent-story", jira_key="SCRUM-20", depends_on=["prerequisite-story"]
        )
        all_stories = {"prerequisite-story": blocker, "dependent-story": story}

        client, actions = self._run_update(story, all_stories, current_links=[])

        client.create_issue_link.assert_called_once_with(
            "SCRUM-10", "SCRUM-20", _TEST_SHAPE.link_type_blocks
        )
        client.delete_issue_link.assert_not_called()
        added = [a for a in actions if a.action == "link_added"]
        assert len(added) == 1
        assert added[0].details == {"blocker_key": "SCRUM-10", "blocked_key": "SCRUM-20"}

    def test_update_removes_stale_managed_link(self) -> None:
        """A managed inward link whose blocker is no longer in depends_on and
        resolves to a synced same-project story is removed."""
        old_blocker = self._story("old-blocker", jira_key="SCRUM-OLD")
        story = self._story("dependent-story", jira_key="SCRUM-20", depends_on=[])
        all_stories = {"old-blocker": old_blocker, "dependent-story": story}
        current = [("500", _TEST_SHAPE.link_type_blocks, "inward", "SCRUM-OLD")]

        client, actions = self._run_update(story, all_stories, current)

        client.delete_issue_link.assert_called_once_with("500")
        client.create_issue_link.assert_not_called()
        removed = [a for a in actions if a.action == "link_removed"]
        assert len(removed) == 1
        assert removed[0].details["blocker_key"] == "SCRUM-OLD"
        assert removed[0].details["link_id"] == "500"

    def test_update_never_touches_foreign_or_cross_project_links(self) -> None:
        """Only the owned stale managed same-project inward link is removed;
        foreign-type, cross-project, unknown-counterpart, and outward links all
        survive an UPDATE."""
        old_blocker = self._story("old-blocker", jira_key="SCRUM-OLD")
        story = self._story("dependent-story", jira_key="SCRUM-20", depends_on=[])
        all_stories = {"old-blocker": old_blocker, "dependent-story": story}
        current = [
            ("100", _TEST_SHAPE.link_type_blocks, "inward", "SCRUM-OLD"),  # owned -> remove
            ("101", "99999", "inward", "SCRUM-FOREIGN"),  # foreign type -> keep
            ("102", _TEST_SHAPE.link_type_blocks, "inward", "OTHER-1"),  # cross-project -> keep
            ("103", _TEST_SHAPE.link_type_blocks, "inward", "SCRUM-GHOST"),  # not in checkout
            ("104", _TEST_SHAPE.link_type_blocks, "outward", "SCRUM-CHILD"),  # story blocks other
        ]

        client, actions = self._run_update(story, all_stories, current)

        client.delete_issue_link.assert_called_once_with("100")
        removed_ids = {a.details["link_id"] for a in actions if a.action == "link_removed"}
        assert removed_ids == {"100"}

    def test_update_unresolved_slug_suppresses_removal_add_only(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """An unresolved depends_on slug suppresses ALL removals for the story
        (add-only degradation) and logs a warning; resolvable adds still run."""
        good = self._story("good-dep", jira_key="SCRUM-GOOD")
        old_blocker = self._story("old-blocker", jira_key="SCRUM-OLD")
        story = self._story(
            "dependent-story",
            jira_key="SCRUM-20",
            depends_on=["good-dep", "missing-slug"],
        )
        all_stories = {
            "good-dep": good,
            "old-blocker": old_blocker,
            "dependent-story": story,
        }
        current = [("200", _TEST_SHAPE.link_type_blocks, "inward", "SCRUM-OLD")]

        with caplog.at_level(logging.WARNING):
            client, actions = self._run_update(story, all_stories, current)

        client.create_issue_link.assert_called_once_with(
            "SCRUM-GOOD", "SCRUM-20", _TEST_SHAPE.link_type_blocks
        )
        client.delete_issue_link.assert_not_called()
        assert not [a for a in actions if a.action == "link_removed"]
        assert any("missing-slug" in r.getMessage() for r in caplog.records)

    def test_update_idempotent_when_links_already_match(self) -> None:
        """Re-running UPDATE with unchanged depends_on performs zero mutations."""
        blocker = self._story("prereq", jira_key="SCRUM-10")
        story = self._story("dependent-story", jira_key="SCRUM-20", depends_on=["prereq"])
        all_stories = {"prereq": blocker, "dependent-story": story}
        current = [("300", _TEST_SHAPE.link_type_blocks, "inward", "SCRUM-10")]

        client, actions = self._run_update(story, all_stories, current)

        client.create_issue_link.assert_not_called()
        client.delete_issue_link.assert_not_called()
        assert not [
            a
            for a in actions
            if a.action
            in {"link_added", "link_removed", "link_add_planned", "link_remove_planned"}
        ]

    def test_dry_run_plans_add_and_remove_without_mutating(self) -> None:
        """--dry-run records link_add_planned / link_remove_planned and makes no
        create/delete calls (plan-only)."""
        new_dep = self._story("new-dep", jira_key="SCRUM-NEW")
        old_blocker = self._story("old-blocker", jira_key="SCRUM-OLD")
        story = self._story("dependent-story", jira_key="SCRUM-20", depends_on=["new-dep"])
        all_stories = {
            "new-dep": new_dep,
            "old-blocker": old_blocker,
            "dependent-story": story,
        }
        current = [("400", _TEST_SHAPE.link_type_blocks, "inward", "SCRUM-OLD")]

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = True
        mock_client.project_key = "SCRUM"
        actions: list[SyncAction] = []

        reconcile_dependency_links_on_update(
            story, all_stories, mock_client, actions, _TEST_SHAPE, current
        )

        planned_add = [a for a in actions if a.action == "link_add_planned"]
        planned_remove = [a for a in actions if a.action == "link_remove_planned"]
        assert len(planned_add) == 1
        assert planned_add[0].details == {
            "blocker_key": "SCRUM-NEW",
            "blocked_key": "SCRUM-20",
        }
        assert len(planned_remove) == 1
        assert planned_remove[0].details["blocker_key"] == "SCRUM-OLD"
        assert planned_remove[0].details["link_id"] == "400"
        mock_client.create_issue_link.assert_not_called()
        mock_client.delete_issue_link.assert_not_called()

    def test_prefetch_reads_once_per_key_before_loop(self) -> None:
        """run_sync_passes bulk-reads links once per already-keyed story, never
        a GET per story-pair."""
        blocker = self._story("prereq", jira_key="SCRUM-10")
        dependent = self._story("dependent", jira_key="SCRUM-20", depends_on=["prereq"])
        all_stories = {"prereq": blocker, "dependent": dependent}

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.project_key = "SCRUM"
        mock_client.get_issue_links.return_value = []
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_ready_for_agent

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            run_sync_passes(
                [blocker, dependent],
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        read_keys = [c.args[0] for c in mock_client.get_issue_links.call_args_list]
        assert sorted(read_keys) == ["SCRUM-10", "SCRUM-20"]
        assert len(read_keys) == len(set(read_keys))


# ---------------------------------------------------------------------------
# Tests: Waiting-set reconcile sweep (METH-38)
# ---------------------------------------------------------------------------

_RECONCILE_REPO_URL = "https://github.com/invoice-cloud/control-tower"


def _write_reconcile_story(
    stories_root: Path,
    slug: str,
    *,
    jira_key: str | None,
    depends_on: list[str] | None = None,
    labels: list[str] | None = None,
    subdir: str = "phase1",
    post_exec: str = DEFAULT_POST_EXEC,
) -> Path:
    """Write a minimal-but-valid story file for the reconcile-sweep tests."""
    labels = labels if labels is not None else ["phase1"]
    depends_on = depends_on or []
    fm_labels = "[" + ", ".join(labels) + "]"
    fm_deps = "[" + ", ".join(depends_on) + "]"
    jira_key_line = "null" if jira_key is None else jira_key
    text = (
        "---\n"
        f"title: {slug.replace('-', ' ').title()}\n"
        "type: task\n"
        f"labels: {fm_labels}\n"
        "requirements: [REQ-1]\n"
        f"depends_on: {fm_deps}\n"
        "parent: null\n"
        "tasks: []\n"
        "estimate: 4h\n"
        f"jira_key: {jira_key_line}\n"
        "---\n\n"
        f"# {slug}\n\n"
        f"{post_exec}"
    )
    d = stories_root / subdir
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{slug}.md"
    p.write_text(text, encoding="utf-8")
    return p


def _reconcile_story_url(repo_root: Path, story_path: Path) -> str:
    rel = story_path.relative_to(repo_root).as_posix()
    return f"{_RECONCILE_REPO_URL}/blob/main/{rel}"


def _make_reconcile_client(
    status_map: dict[str, str],
    waiting_return: list[tuple[str, str | None]],
    *,
    dry_run: bool = False,
) -> MagicMock:
    mc = MagicMock(spec=JiraClient)
    mc.dry_run = dry_run
    mc.project_key = "CTWR"
    # Instance attributes set in JiraClient.__init__ are not part of the class
    # spec; main() reads client.session / client.base_url before calling the
    # (patched) discover_jira_shape.
    mc.session = MagicMock()
    mc.base_url = "https://example.atlassian.net"
    mc.search_by_story_file_url.return_value = None
    mc.get_existing_links.return_value = []
    mc.create_issue.return_value = {"key": "CTWR-NEW"}
    mc.search_waiting_issues_with_story_file.return_value = waiting_return
    # Keys outside the map read as non-terminal: the epic sweep now asks Jira for
    # every non-retired epic's status (closure is Jira-declared, METH-71), which
    # includes epics a test did not stage a status for.
    mc.get_issue_status.side_effect = lambda key: status_map.get(key, _TEST_SHAPE.status_to_do)
    return mc


def _run_reconcile_main(
    argv: list[str],
    tmp_path: Path,
    mock_client: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
    *,
    changed_files: list[Path] | None = None,
    renames: dict[str, str] | None = None,
    terminal_divergences: bool = False,
) -> tuple[int, list[SyncAction]]:
    """Drive the real ``main()`` orchestration path with a mocked Jira client.

    Returns ``(exit_code, actions)`` where ``actions`` is the list passed to
    ``print_actions`` — i.e. the fully-populated list including the reconcile
    sweep's trailer, captured after ``main()`` wired the sweep in.
    """
    from methodology_framework.sync_stories_to_jira import main

    monkeypatch.setenv("JIRA_CLOUD_ID", "cloud-123")
    monkeypatch.setenv("JIRA_OAUTH_CLIENT_ID", "client-id")
    monkeypatch.setenv("JIRA_OAUTH_CLIENT_SECRET", "client-secret")
    monkeypatch.chdir(tmp_path)

    captured: dict[str, list[SyncAction]] = {}

    def _capture(actions: list[SyncAction]) -> None:
        captured["actions"] = list(actions)

    divergence_patch = (
        patch(f"{_MOD}.find_terminal_state_divergences", return_value=[])
        if not terminal_divergences
        else patch(
            f"{_MOD}.find_terminal_state_divergences",
            wraps=find_terminal_state_divergences,
        )
    )
    with (
        patch(
            f"{_AUTH_MOD}._exchange_jira_oauth_client_credentials",
            return_value="fake-token",
        ),
        patch(f"{_MOD}.JiraClient", return_value=mock_client),
        patch(f"{_MOD}.discover_jira_shape", return_value=_TEST_SHAPE),
        patch(f"{_MOD}.execute_writeback"),
        patch(f"{_MOD}._resolve_repo_url", return_value=_RECONCILE_REPO_URL),
        patch(f"{_MOD}.print_actions", side_effect=_capture),
        patch(f"{_MOD}.get_renamed_files", return_value=renames or {}),
        divergence_patch,
        patch(
            f"{_MOD}.get_changed_story_files",
            return_value=changed_files if changed_files is not None else [],
        ),
    ):
        result = main(argv)

    return result, captured.get("actions", [])


def _find_actions(actions: list[SyncAction], name: str) -> list[SyncAction]:
    return [a for a in actions if a.action == name]


def test_main_skips_outline_added_only_by_rename(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    stories_root = tmp_path / "docs" / "stories"
    finished = _write_reconcile_story(stories_root, "finished", jira_key=None)
    outline = _write_reconcile_story(stories_root, "_draft", jira_key="CTWR-42")
    original = outline.read_text(encoding="utf-8")
    outline.write_text(
        original.replace("---\n", "---\nauthoring_stage: outline\n", 1), encoding="utf-8"
    )
    destination = outline.relative_to(tmp_path).as_posix()
    client = _make_reconcile_client({"CTWR-42": _TEST_SHAPE.status_to_do}, [])

    result, actions = _run_reconcile_main(
        ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
        tmp_path,
        client,
        monkeypatch,
        changed_files=[finished],
        renames={destination.replace("_draft.md", "draft.md"): destination},
    )

    assert result == 1
    assert destination in caplog.text
    client.create_issue.assert_called_once()
    client.update_issue.assert_not_called()
    assert all(action.jira_key != "CTWR-42" for action in actions)


def test_main_reports_outline_even_when_since_ref_target_set_is_empty(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    outline = _write_reconcile_story(tmp_path / "docs" / "stories", "draft", jira_key=None)
    outline.write_text(
        outline.read_text(encoding="utf-8").replace("---\n", "---\nauthoring_stage: outline\n", 1),
        encoding="utf-8",
    )
    client = _make_reconcile_client({}, [])

    result, _ = _run_reconcile_main(
        ["--project-key", "CTWR", "--since-ref", "HEAD~1"], tmp_path, client, monkeypatch
    )

    assert result == 1
    assert outline.relative_to(tmp_path).as_posix() in caplog.text
    client.create_issue.assert_not_called()


def test_main_reports_all_divergences_after_normal_work(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    stories_root = tmp_path / "docs" / "stories"
    first = _write_reconcile_story(
        stories_root,
        "first-active",
        jira_key="CTWR-10",
        subdir="stories",
    )
    second = _write_reconcile_story(
        stories_root,
        "second-active",
        jira_key="CTWR-20",
        subdir="stories",
    )
    client = _make_reconcile_client(
        {
            "CTWR-10": _TEST_SHAPE.status_done,
            "CTWR-20": _TEST_SHAPE.status_wont_do,
        },
        [],
    )
    client._get.return_value = {"comments": [], "total": 0}

    with caplog.at_level(logging.ERROR):
        result, _ = _run_reconcile_main(
            ["--project-key", "CTWR", "--all"],
            tmp_path,
            client,
            monkeypatch,
            changed_files=[first, second],
            terminal_divergences=True,
        )

    assert result == 1
    assert client.update_issue.call_count == 2
    assert client.add_comment.call_count == 2
    client.transition_issue.assert_not_called()
    assert "CTWR-10: Done" in caplog.text
    assert "docs/stories/stories/first-active.md" in caplog.text
    assert "CTWR-20: Won't do" in caplog.text
    assert "docs/stories/stories/second-active.md" in caplog.text


class TestMainRunsTheStallSweep:
    """METH-115: both orchestration paths must reach the sweep, warn-grade only."""

    def _seed(self, tmp_path: Path) -> tuple[Path, MagicMock]:
        stories_root = tmp_path / "docs" / "stories"
        story = _write_reconcile_story(
            stories_root, "stalled-story", jira_key="CTWR-10", subdir="stories"
        )
        client = _make_reconcile_client({"CTWR-10": _TEST_SHAPE.status_in_progress}, [])
        client._get.return_value = {"comments": [], "total": 0}
        client.search_issue_activity_in_status.return_value = [
            ("CTWR-10", _jira_ts(datetime.now(UTC), days_ago=12))
        ]
        return story, client

    def _assert_warned_without_moving(self, client: MagicMock, exit_code: int) -> None:
        assert exit_code == 0, "a stall is warn-grade: it must not fail the run"
        client.transition_issue.assert_not_called()
        assert client.add_comment.call_count == 1
        posted = client.add_comment.call_args.args
        assert posted[0] == "CTWR-10"
        assert STALLED_STORY_MARKER in posted[1]

    def test_sweep_runs_when_no_story_file_changed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The path that matters: a stalled repo's only pass is the empty one."""
        _, client = self._seed(tmp_path)

        with patch(f"{_SYNC_MOD}.subprocess.run", return_value=_gh_pr_list()):
            result, _ = _run_reconcile_main(
                ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
                tmp_path,
                client,
                monkeypatch,
                changed_files=[],
            )

        self._assert_warned_without_moving(client, result)

    def test_sweep_runs_after_normal_sync_work(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        story, client = self._seed(tmp_path)

        with patch(f"{_SYNC_MOD}.subprocess.run", return_value=_gh_pr_list()):
            result, _ = _run_reconcile_main(
                ["--project-key", "CTWR", "--all"],
                tmp_path,
                client,
                monkeypatch,
                changed_files=[story],
            )

        self._assert_warned_without_moving(client, result)


class TestReconcileWaitingSet:
    """METH-38 — cross-run Waiting-set reconcile sweep."""

    def _seed_strand(self, tmp_path: Path) -> tuple[Path, str]:
        """W (CTWR-28) depends on two Done blockers; X (CTWR-30) is unrelated.

        Returns ``(x_path, w_url)``.
        """
        stories_root = tmp_path / "docs" / "stories"
        _write_reconcile_story(stories_root, "production-grade-images", jira_key="CTWR-24")
        _write_reconcile_story(stories_root, "db-package-and-migration-runner", jira_key="CTWR-25")
        w_path = _write_reconcile_story(
            stories_root,
            "helm-chart",
            jira_key="CTWR-28",
            depends_on=[
                "production-grade-images",
                "db-package-and-migration-runner",
            ],
        )
        x_path = _write_reconcile_story(stories_root, "unrelated-story", jira_key="CTWR-30")
        return x_path, _reconcile_story_url(tmp_path, w_path)

    def test_strand_regression_promotes_out_of_target_set(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The CTWR-30/31/32 geometry: W is stranded in Waiting, not in the
        target set, both blockers Done — the sweep promotes it."""
        x_path, w_url = self._seed_strand(tmp_path)
        status_map = {
            "CTWR-30": _TEST_SHAPE.status_to_do,  # unrelated target, non-protected
            "CTWR-24": _TEST_SHAPE.status_done,
            "CTWR-25": _TEST_SHAPE.status_done,
        }
        mc = _make_reconcile_client(status_map, [("CTWR-28", w_url)])

        result, actions = _run_reconcile_main(
            ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
            tmp_path,
            mc,
            monkeypatch,
            changed_files=[x_path],
        )

        assert result == 0
        promoted = _find_actions(actions, "reconcile_promoted")
        assert len(promoted) == 1
        assert promoted[0].jira_key == "CTWR-28"
        assert promoted[0].details["transition_id"] == _TEST_SHAPE.transition_ready_for_agent
        mc.transition_issue.assert_any_call("CTWR-28", _TEST_SHAPE.transition_ready_for_agent)

    def test_race_simulation_second_run_promotes(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Run 1 transitions W to Waiting (blocker read not-Done); the automation
        then flips the blocker to Done; run 2's sweep promotes W."""
        stories_root = tmp_path / "docs" / "stories"
        _write_reconcile_story(stories_root, "blocker-story", jira_key="CTWR-25")
        w_path = _write_reconcile_story(
            stories_root,
            "helm-chart",
            jira_key="CTWR-28",
            depends_on=["blocker-story"],
        )
        x_path = _write_reconcile_story(stories_root, "unrelated-story", jira_key="CTWR-30")
        w_url = _reconcile_story_url(tmp_path, w_path)

        # Shared mutable state across the two runs (same mock).
        status_map = {
            "CTWR-28": _TEST_SHAPE.status_to_do,  # non-protected so it can transition
            "CTWR-30": _TEST_SHAPE.status_to_do,
            "CTWR-25": _TEST_SHAPE.status_in_progress,  # blocker NOT done at run 1
        }
        mc = _make_reconcile_client(status_map, [])

        # Run 1: W is in the target set; blocker not Done -> transition to Waiting.
        mc.search_waiting_issues_with_story_file.return_value = []
        result1, _ = _run_reconcile_main(
            ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
            tmp_path,
            mc,
            monkeypatch,
            changed_files=[w_path],
        )
        assert result1 == 0
        mc.transition_issue.assert_any_call("CTWR-28", _TEST_SHAPE.transition_waiting)

        # Between runs: pr_merged_to_done automation lands -> blocker now Done.
        status_map["CTWR-25"] = _TEST_SHAPE.status_done
        mc.transition_issue.reset_mock()
        # Run 2: target set is the unrelated X; sweep returns W in Waiting.
        mc.search_waiting_issues_with_story_file.return_value = [("CTWR-28", w_url)]
        result2, actions2 = _run_reconcile_main(
            ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
            tmp_path,
            mc,
            monkeypatch,
            changed_files=[x_path],
        )
        assert result2 == 0
        promoted = _find_actions(actions2, "reconcile_promoted")
        assert [a.jira_key for a in promoted] == ["CTWR-28"]
        mc.transition_issue.assert_any_call("CTWR-28", _TEST_SHAPE.transition_ready_for_agent)

    def test_hold_dep_unresolved(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """A Waiting issue whose dep slug resolves to no key is held."""
        stories_root = tmp_path / "docs" / "stories"
        w_path = _write_reconcile_story(
            stories_root,
            "helm-chart",
            jira_key="CTWR-28",
            depends_on=["ghost-blocker"],  # no story with this slug
        )
        x_path = _write_reconcile_story(stories_root, "unrelated-story", jira_key="CTWR-30")
        w_url = _reconcile_story_url(tmp_path, w_path)
        status_map = {"CTWR-30": _TEST_SHAPE.status_to_do}
        mc = _make_reconcile_client(status_map, [("CTWR-28", w_url)])

        result, actions = _run_reconcile_main(
            ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
            tmp_path,
            mc,
            monkeypatch,
            changed_files=[x_path],
        )

        assert result == 0
        held = _find_actions(actions, "reconcile_held")
        assert len(held) == 1
        assert held[0].jira_key == "CTWR-28"
        assert held[0].details["reason"] == "dep_unresolved:ghost-blocker"
        assert not _find_actions(actions, "reconcile_promoted")
        # No transition issued for W by the sweep.
        for call in mc.transition_issue.call_args_list:
            assert call.args[0] != "CTWR-28"

    def test_hold_dep_not_done(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """A Waiting issue with a resolved-but-not-Done dep is held."""
        stories_root = tmp_path / "docs" / "stories"
        _write_reconcile_story(stories_root, "blocker-story", jira_key="CTWR-25")
        w_path = _write_reconcile_story(
            stories_root,
            "helm-chart",
            jira_key="CTWR-28",
            depends_on=["blocker-story"],
        )
        x_path = _write_reconcile_story(stories_root, "unrelated-story", jira_key="CTWR-30")
        w_url = _reconcile_story_url(tmp_path, w_path)
        status_map = {
            "CTWR-30": _TEST_SHAPE.status_to_do,
            "CTWR-25": _TEST_SHAPE.status_in_progress,  # not Done
        }
        mc = _make_reconcile_client(status_map, [("CTWR-28", w_url)])

        result, actions = _run_reconcile_main(
            ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
            tmp_path,
            mc,
            monkeypatch,
            changed_files=[x_path],
        )

        assert result == 0
        held = _find_actions(actions, "reconcile_held")
        assert len(held) == 1
        assert held[0].details["reason"] == "dep_not_done:blocker-story"
        assert not _find_actions(actions, "reconcile_promoted")
        for call in mc.transition_issue.call_args_list:
            assert call.args[0] != "CTWR-28"

    def test_sweep_touches_only_returned_waiting_keys(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Done/Blocked keys present in the mock (but not returned by the search)
        are never transitioned by the sweep."""
        x_path, w_url = self._seed_strand(tmp_path)
        status_map = {
            "CTWR-30": _TEST_SHAPE.status_to_do,
            "CTWR-24": _TEST_SHAPE.status_done,
            "CTWR-25": _TEST_SHAPE.status_done,
            # Present elsewhere in the mock, but NOT returned by the search:
            "CTWR-99": _TEST_SHAPE.status_done,
            "CTWR-88": _TEST_SHAPE.status_blocked,
        }
        mc = _make_reconcile_client(status_map, [("CTWR-28", w_url)])

        result, actions = _run_reconcile_main(
            ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
            tmp_path,
            mc,
            monkeypatch,
            changed_files=[x_path],
        )

        assert result == 0
        transitioned_keys = {c.args[0] for c in mc.transition_issue.call_args_list}
        assert "CTWR-99" not in transitioned_keys
        assert "CTWR-88" not in transitioned_keys
        # Only the returned Waiting key (plus the normal target X) may transition.
        assert transitioned_keys <= {"CTWR-28", "CTWR-30"}

    def test_manual_gate_held_not_promoted(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A manual-gate story in Waiting is held (reason manual_gate) even when
        all its blockers are Done."""
        stories_root = tmp_path / "docs" / "stories"
        _write_reconcile_story(stories_root, "blocker-story", jira_key="CTWR-25")
        w_path = _write_reconcile_story(
            stories_root,
            "helm-chart",
            jira_key="CTWR-28",
            depends_on=["blocker-story"],
            labels=["phase1", "manual-gate"],
        )
        x_path = _write_reconcile_story(stories_root, "unrelated-story", jira_key="CTWR-30")
        w_url = _reconcile_story_url(tmp_path, w_path)
        status_map = {
            "CTWR-30": _TEST_SHAPE.status_to_do,
            "CTWR-25": _TEST_SHAPE.status_done,
        }
        mc = _make_reconcile_client(status_map, [("CTWR-28", w_url)])

        result, actions = _run_reconcile_main(
            ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
            tmp_path,
            mc,
            monkeypatch,
            changed_files=[x_path],
        )

        assert result == 0
        held = _find_actions(actions, "reconcile_held")
        assert len(held) == 1
        assert held[0].details["reason"] == "manual_gate"
        assert not _find_actions(actions, "reconcile_promoted")
        for call in mc.transition_issue.call_args_list:
            assert call.args[0] != "CTWR-28"

    def test_unresolvable_story_file_url_warns_and_holds(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """A Waiting issue whose Story File URL matches no story warns, holds,
        and does not fail the run (exit 0)."""
        stories_root = tmp_path / "docs" / "stories"
        x_path = _write_reconcile_story(stories_root, "unrelated-story", jira_key="CTWR-30")
        bogus_url = f"{_RECONCILE_REPO_URL}/blob/main/docs/stories/phase1/ghost.md"
        status_map = {"CTWR-30": _TEST_SHAPE.status_to_do}
        mc = _make_reconcile_client(status_map, [("CTWR-77", bogus_url)])

        with caplog.at_level(logging.WARNING, logger=_SYNC_MOD):
            result, actions = _run_reconcile_main(
                ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
                tmp_path,
                mc,
                monkeypatch,
                changed_files=[x_path],
            )

        assert result == 0
        held = _find_actions(actions, "reconcile_held")
        assert len(held) == 1
        assert held[0].jira_key == "CTWR-77"
        assert held[0].details["reason"] == "story_file_not_found"
        assert "CTWR-77" in caplog.text
        for call in mc.transition_issue.call_args_list:
            assert call.args[0] != "CTWR-77"

    def test_key_mismatch_held(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """A Waiting issue whose frontmatter jira_key disagrees with the search
        result is held (reason key_mismatch), never transitioned."""
        stories_root = tmp_path / "docs" / "stories"
        w_path = _write_reconcile_story(stories_root, "helm-chart", jira_key="CTWR-28")
        x_path = _write_reconcile_story(stories_root, "unrelated-story", jira_key="CTWR-30")
        w_url = _reconcile_story_url(tmp_path, w_path)
        status_map = {"CTWR-30": _TEST_SHAPE.status_to_do}
        # Search returns a different key for W's URL than W's frontmatter.
        mc = _make_reconcile_client(status_map, [("CTWR-999", w_url)])

        with caplog.at_level(logging.WARNING, logger=_SYNC_MOD):
            result, actions = _run_reconcile_main(
                ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
                tmp_path,
                mc,
                monkeypatch,
                changed_files=[x_path],
            )

        assert result == 0
        held = _find_actions(actions, "reconcile_held")
        assert len(held) == 1
        assert held[0].details["reason"] == "key_mismatch"
        assert not _find_actions(actions, "reconcile_promoted")
        for call in mc.transition_issue.call_args_list:
            assert call.args[0] != "CTWR-999"

    def test_foreign_url_skipped_silently(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """METH-44 — a Waiting issue whose Story File URL belongs to another repo
        (shared Jira project) is skipped silently: no SyncAction, no WARNING,
        only a debug log; no transition is issued."""
        stories_root = tmp_path / "docs" / "stories"
        x_path = _write_reconcile_story(stories_root, "unrelated-story", jira_key="CTWR-30")
        foreign_url = (
            "https://github.com/invoice-cloud/other-repo/blob/main/docs/stories/phase1/other.md"
        )
        status_map = {"CTWR-30": _TEST_SHAPE.status_to_do}
        mc = _make_reconcile_client(status_map, [("CTWR-77", foreign_url)])

        with caplog.at_level(logging.DEBUG, logger=_SYNC_MOD):
            result, actions = _run_reconcile_main(
                ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
                tmp_path,
                mc,
                monkeypatch,
                changed_files=[x_path],
            )

        assert result == 0
        # No hold and no promotion for the foreign issue.
        assert not _find_actions(actions, "reconcile_held")
        assert not any(a.jira_key == "CTWR-77" for a in actions)
        assert not _find_actions(actions, "reconcile_promoted")
        # No WARNING records reference the foreign issue.
        assert not any(
            r.levelno >= logging.WARNING and "CTWR-77" in r.getMessage() for r in caplog.records
        )
        # A single debug log names the foreign skip.
        assert any(
            r.levelno == logging.DEBUG
            and "foreign" in r.getMessage()
            and "CTWR-77" in r.getMessage()
            for r in caplog.records
        )
        # No transition issued for the foreign key.
        for call in mc.transition_issue.call_args_list:
            assert call.args[0] != "CTWR-77"

    def test_prefix_boundary_collision_is_foreign(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """METH-44 — a URL under a repo whose name is a string-prefix of this
        repo (``control-tower-db`` vs ``control-tower``) is foreign, not owned;
        the trailing-separator guard prevents the prefix collision."""
        stories_root = tmp_path / "docs" / "stories"
        x_path = _write_reconcile_story(stories_root, "unrelated-story", jira_key="CTWR-30")
        # _RECONCILE_REPO_URL is .../control-tower; this sibling shares that prefix.
        collision_url = f"{_RECONCILE_REPO_URL}-db/blob/main/docs/stories/phase1/sibling.md"
        status_map = {"CTWR-30": _TEST_SHAPE.status_to_do}
        mc = _make_reconcile_client(status_map, [("CTWR-78", collision_url)])

        with caplog.at_level(logging.WARNING, logger=_SYNC_MOD):
            result, actions = _run_reconcile_main(
                ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
                tmp_path,
                mc,
                monkeypatch,
                changed_files=[x_path],
            )

        assert result == 0
        # Treated as foreign: no hold, no promotion, no warning, no transition.
        assert not _find_actions(actions, "reconcile_held")
        assert not any(a.jira_key == "CTWR-78" for a in actions)
        assert "CTWR-78" not in caplog.text
        for call in mc.transition_issue.call_args_list:
            assert call.args[0] != "CTWR-78"

    def test_absent_story_file_url_still_held_not_foreign(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """METH-44 defensive — a Waiting issue whose search result carries an
        empty/absent Story File URL is held (story_file_not_found), not treated
        as foreign."""
        stories_root = tmp_path / "docs" / "stories"
        x_path = _write_reconcile_story(stories_root, "unrelated-story", jira_key="CTWR-30")
        status_map = {"CTWR-30": _TEST_SHAPE.status_to_do}
        mc = _make_reconcile_client(status_map, [("CTWR-79", None)])

        with caplog.at_level(logging.WARNING, logger=_SYNC_MOD):
            result, actions = _run_reconcile_main(
                ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
                tmp_path,
                mc,
                monkeypatch,
                changed_files=[x_path],
            )

        assert result == 0
        held = _find_actions(actions, "reconcile_held")
        assert len(held) == 1
        assert held[0].jira_key == "CTWR-79"
        assert held[0].details["reason"] == "story_file_not_found"
        assert "CTWR-79" in caplog.text
        for call in mc.transition_issue.call_args_list:
            assert call.args[0] != "CTWR-79"

    def test_summary_line_reports_foreign_count(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """METH-44 — the sweep summary line extends to include the foreign count,
        emitted once per run at INFO with no per-issue WARNING for the foreign
        issue."""
        stories_root = tmp_path / "docs" / "stories"
        x_path = _write_reconcile_story(stories_root, "unrelated-story", jira_key="CTWR-30")
        foreign_url = (
            "https://github.com/invoice-cloud/other-repo/blob/main/docs/stories/phase1/other.md"
        )
        status_map = {"CTWR-30": _TEST_SHAPE.status_to_do}
        mc = _make_reconcile_client(status_map, [("CTWR-77", foreign_url)])

        with caplog.at_level(logging.INFO, logger=_SYNC_MOD):
            result, actions = _run_reconcile_main(
                ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
                tmp_path,
                mc,
                monkeypatch,
                changed_files=[x_path],
            )

        assert result == 0
        summary = [r.getMessage() for r in caplog.records if "Reconcile sweep:" in r.getMessage()]
        assert len(summary) == 1
        assert "0 promoted, 0 held, 1 foreign skipped" in summary[0]
        assert not any(
            r.levelno >= logging.WARNING and "CTWR-77" in r.getMessage() for r in caplog.records
        )

    def test_sweep_runs_in_all_mode(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """The sweep also runs in --all mode and promotes the same outcome."""
        self._seed_strand(tmp_path)
        w_path = tmp_path / "docs" / "stories" / "phase1" / "helm-chart.md"
        w_url = _reconcile_story_url(tmp_path, w_path)
        status_map = {
            "CTWR-30": _TEST_SHAPE.status_to_do,
            "CTWR-24": _TEST_SHAPE.status_done,
            "CTWR-25": _TEST_SHAPE.status_done,
            "CTWR-28": _TEST_SHAPE.status_waiting,  # non-protected
        }
        mc = _make_reconcile_client(status_map, [("CTWR-28", w_url)])

        result, actions = _run_reconcile_main(
            ["--project-key", "CTWR", "--all"],
            tmp_path,
            mc,
            monkeypatch,
        )

        assert result == 0
        promoted = _find_actions(actions, "reconcile_promoted")
        assert [a.jira_key for a in promoted] == ["CTWR-28"]
        mc.transition_issue.assert_any_call("CTWR-28", _TEST_SHAPE.transition_ready_for_agent)

    def test_sweep_runs_even_with_empty_target_set(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """ "Every sync run" — a since-ref run whose diff touched no story files
        still runs the sweep and promotes a stranded Waiting dependent."""
        self._seed_strand(tmp_path)
        w_path = tmp_path / "docs" / "stories" / "phase1" / "helm-chart.md"
        w_url = _reconcile_story_url(tmp_path, w_path)
        status_map = {
            "CTWR-24": _TEST_SHAPE.status_done,
            "CTWR-25": _TEST_SHAPE.status_done,
        }
        mc = _make_reconcile_client(status_map, [("CTWR-28", w_url)])

        # Empty changed-files list -> empty target set -> early-return path.
        result, actions = _run_reconcile_main(
            ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
            tmp_path,
            mc,
            monkeypatch,
            changed_files=[],
        )

        assert result == 0
        promoted = _find_actions(actions, "reconcile_promoted")
        assert [a.jira_key for a in promoted] == ["CTWR-28"]
        mc.transition_issue.assert_any_call("CTWR-28", _TEST_SHAPE.transition_ready_for_agent)

    def test_dry_run_records_skipped_and_no_mutation(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """In dry-run the sweep logs the JQL and records reconcile_skipped;
        no live search or transition is issued. Drives main() with a real
        dry-run client (no network — _post is dry-run-gated)."""
        from methodology_framework.sync_stories_to_jira import main

        stories_root = tmp_path / "docs" / "stories"
        _write_reconcile_story(stories_root, "blocker-story", jira_key="CTWR-25")
        _write_reconcile_story(
            stories_root,
            "helm-chart",
            jira_key="CTWR-28",
            depends_on=["blocker-story"],
        )

        monkeypatch.setenv("JIRA_CLOUD_ID", "cloud-123")
        monkeypatch.setenv("JIRA_OAUTH_CLIENT_ID", "client-id")
        monkeypatch.setenv("JIRA_OAUTH_CLIENT_SECRET", "client-secret")
        monkeypatch.chdir(tmp_path)

        captured: dict[str, list[SyncAction]] = {}

        def _capture(actions: list[SyncAction]) -> None:
            captured["actions"] = list(actions)

        with (
            patch(
                f"{_AUTH_MOD}._exchange_jira_oauth_client_credentials",
                return_value="fake-token",
            ),
            patch(f"{_MOD}.execute_writeback"),
            patch(f"{_MOD}._resolve_repo_url", return_value=_RECONCILE_REPO_URL),
            patch(f"{_MOD}.print_actions", side_effect=_capture),
            caplog.at_level(logging.INFO, logger=_SYNC_MOD),
        ):
            result = main(["--project-key", "CTWR", "--all", "--dry-run"])

        assert result == 0
        actions = captured.get("actions", [])
        skipped = _find_actions(actions, "reconcile_skipped")
        assert len(skipped) == 1
        assert skipped[0].details["reason"] == "dry_run"
        assert "status = " in skipped[0].details["jql"]
        assert not _find_actions(actions, "reconcile_promoted")
        assert "Reconcile sweep would query" in caplog.text


class TestSearchWaitingIssuesWithStoryFile:
    """Direct unit tests for the JiraClient Waiting-set search method."""

    def _client(self) -> JiraClient:
        client = JiraClient(
            base_url="https://example.atlassian.net",
            project_key="CTWR",
            oauth_access_token="fake-token",
            dry_run=False,
        )
        client.shape = _TEST_SHAPE
        return client

    def test_jql_pins_status_to_waiting_and_story_file_not_empty(self) -> None:
        client = self._client()
        with patch.object(client, "_post", return_value={"issues": []}) as mock_post:
            result = client.search_waiting_issues_with_story_file()

        assert result == []
        mock_post.assert_called_once()
        path, body = mock_post.call_args.args
        assert path == "/search/jql"
        jql = body["jql"]
        assert f'status = "{_TEST_SHAPE.status_waiting}"' in jql
        assert f"project = {client.project_key}" in jql
        assert f"{_TEST_SHAPE.cf_story_file} IS NOT EMPTY" in jql
        assert body["fields"] == [_TEST_SHAPE.cf_story_file]

    def test_returns_key_and_story_file_url_pairs(self) -> None:
        client = self._client()
        cf = _TEST_SHAPE.cf_story_file
        page = {
            "issues": [
                {"key": "CTWR-28", "fields": {cf: "https://x/helm-chart.md"}},
                {"key": "CTWR-40", "fields": {cf: "https://x/other.md"}},
            ],
            "isLast": True,
        }
        with patch.object(client, "_post", return_value=page):
            result = client.search_waiting_issues_with_story_file()

        assert result == [
            ("CTWR-28", "https://x/helm-chart.md"),
            ("CTWR-40", "https://x/other.md"),
        ]

    def test_paginates_via_next_page_token(self) -> None:
        client = self._client()
        cf = _TEST_SHAPE.cf_story_file
        page1 = {
            "issues": [{"key": "CTWR-1", "fields": {cf: "u1"}}],
            "nextPageToken": "tok",
            "isLast": False,
        }
        page2 = {
            "issues": [{"key": "CTWR-2", "fields": {cf: "u2"}}],
            "isLast": True,
        }
        with patch.object(client, "_post", side_effect=[page1, page2]) as mock_post:
            result = client.search_waiting_issues_with_story_file()

        assert [k for k, _ in result] == ["CTWR-1", "CTWR-2"]
        assert mock_post.call_count == 2
        # Second call carries the page token.
        assert mock_post.call_args_list[1].args[1]["nextPageToken"] == "tok"

    def test_hard_bound_truncates_and_warns(self, caplog: pytest.LogCaptureFixture) -> None:
        client = self._client()
        cf = _TEST_SHAPE.cf_story_file
        page = {
            "issues": [{"key": f"CTWR-{i}", "fields": {cf: f"u{i}"}} for i in range(5)],
            "nextPageToken": "tok",
            "isLast": False,
        }
        with patch.object(client, "_post", return_value=page):
            with caplog.at_level(logging.WARNING):
                result = client.search_waiting_issues_with_story_file(max_results=3)

        assert len(result) == 3
        assert "hard bound" in caplog.text

    def test_dry_run_returns_empty_without_network(self) -> None:
        client = JiraClient(
            base_url="https://example.atlassian.net",
            project_key="CTWR",
            oauth_access_token="fake-token",
            dry_run=True,
        )
        client.shape = _TEST_SHAPE
        assert client.search_waiting_issues_with_story_file() == []


class TestPrintActionsReconcileTrailer:
    """print_actions renders reconcile actions as a distinct trailer."""

    def test_reconcile_actions_render_as_trailer_with_summary(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        actions = [
            SyncAction(action="update", slug="x", jira_key="CTWR-30"),
            SyncAction(
                action="reconcile_promoted",
                slug="helm-chart",
                jira_key="CTWR-28",
                details={"transition_id": _TEST_SHAPE.transition_ready_for_agent},
            ),
            SyncAction(
                action="reconcile_held",
                slug="other",
                jira_key="CTWR-40",
                details={"reason": "dep_not_done:blocker"},
            ),
        ]
        print_actions(actions)
        out = capsys.readouterr().out
        assert "RECONCILE_PROMOTED: helm-chart" in out
        assert "RECONCILE_HELD: other" in out
        assert "Reconcile sweep: 1 promoted, 1 held" in out
        # Target-set count excludes reconcile actions.
        assert "Sync plan: 1 action(s)" in out


# ---------------------------------------------------------------------------
# Tests: status-driven assignee lifecycle policy (METH-41)
# ---------------------------------------------------------------------------

_LEAD_ID = "lead-account-id-123"
_SA_ID = "service-account-id-999"
# A shape whose project has a discoverable, active lead.
_LEAD_SHAPE = dataclasses.replace(_TEST_SHAPE, project_lead_account_id=_LEAD_ID)


def _policy_action() -> SyncAction:
    return SyncAction(action="transition", slug="s", jira_key="SCRUM-1", details={})


class TestAssigneePolicyMap:
    """AC: a single module-level status->assignee policy with the spec defaults."""

    def test_policy_map_matches_spec_defaults(self) -> None:
        assert ASSIGNEE_POLICY == {
            "To Do": POLICY_NONE,
            "Waiting": POLICY_NONE,
            "Ready for AI agent": POLICY_SERVICE_ACCOUNT,
            "In Progress": POLICY_NO_CHANGE,
            "In Review": POLICY_PROJECT_OWNER,
            "Blocked": POLICY_PROJECT_OWNER,
            "Done": POLICY_NO_CHANGE,
            "Won't do": POLICY_NO_CHANGE,
        }

    def test_transition_id_maps_back_to_status_name(self) -> None:
        assert (
            _transition_to_status_name(_TEST_SHAPE, _TEST_SHAPE.transition_ready_for_agent)
            == "Ready for AI agent"
        )
        assert (
            _transition_to_status_name(_TEST_SHAPE, _TEST_SHAPE.transition_in_review)
            == "In Review"
        )
        assert _transition_to_status_name(_TEST_SHAPE, "nonexistent") is None


class TestApplyAssigneePolicy:
    """AC: every sync-issued transition applies the policy; failures never fatal."""

    def test_ready_assigns_service_account_and_posts_mention(self) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        action = _policy_action()

        apply_assignee_policy(client, "SCRUM-1", "Ready for AI agent", _LEAD_SHAPE, _SA_ID, action)

        client.assign_issue.assert_called_once_with("SCRUM-1", _SA_ID)
        client.add_mention_comment.assert_called_once()
        mention_args = client.add_mention_comment.call_args.args
        assert mention_args[0] == "SCRUM-1"
        assert mention_args[1] == _SA_ID
        assert action.details["assignee"]["policy"] == POLICY_SERVICE_ACCOUNT
        assert action.details["assignee"]["account_id"] == _SA_ID
        assert action.details["assignee"]["applied"] is True
        assert action.details["assignee"]["mention_comment"] is True

    def test_in_review_assigns_project_owner_no_mention(self) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        action = _policy_action()

        apply_assignee_policy(client, "SCRUM-1", "In Review", _LEAD_SHAPE, _SA_ID, action)

        client.assign_issue.assert_called_once_with("SCRUM-1", _LEAD_ID)
        client.add_mention_comment.assert_not_called()
        assert action.details["assignee"]["account_id"] == _LEAD_ID

    def test_blocked_assigns_project_owner(self) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        action = _policy_action()

        apply_assignee_policy(client, "SCRUM-1", "Blocked", _LEAD_SHAPE, _SA_ID, action)

        client.assign_issue.assert_called_once_with("SCRUM-1", _LEAD_ID)

    @pytest.mark.parametrize("status", ["To Do", "Waiting"])
    def test_none_policy_clears_assignee(self, status: str) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        action = _policy_action()

        apply_assignee_policy(client, "SCRUM-1", status, _LEAD_SHAPE, _SA_ID, action)

        client.assign_issue.assert_called_once_with("SCRUM-1", None)
        client.add_mention_comment.assert_not_called()
        assert action.details["assignee"]["account_id"] is None

    @pytest.mark.parametrize("status", ["In Progress", "Done", "Won't do"])
    def test_no_change_policy_makes_no_call(self, status: str) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        action = _policy_action()

        apply_assignee_policy(client, "SCRUM-1", status, _LEAD_SHAPE, _SA_ID, action)

        client.assign_issue.assert_not_called()
        client.add_mention_comment.assert_not_called()
        assert "assignee" not in action.details

    def test_unknown_status_makes_no_call(self) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        action = _policy_action()

        apply_assignee_policy(client, "SCRUM-1", None, _LEAD_SHAPE, _SA_ID, action)

        client.assign_issue.assert_not_called()

    def test_service_account_absent_degrades_to_no_change(self) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        action = _policy_action()

        apply_assignee_policy(client, "SCRUM-1", "Ready for AI agent", _LEAD_SHAPE, None, action)

        client.assign_issue.assert_not_called()
        client.add_mention_comment.assert_not_called()
        assert action.details["assignee"]["applied"] is False
        assert action.details["assignee"]["degraded_to"] == POLICY_NO_CHANGE
        assert action.details["assignee"]["reason"] == "no_service_account"

    def test_project_owner_absent_degrades_to_no_change(self) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        action = _policy_action()

        # _TEST_SHAPE has project_lead_account_id=None.
        apply_assignee_policy(client, "SCRUM-1", "In Review", _TEST_SHAPE, _SA_ID, action)

        client.assign_issue.assert_not_called()
        assert action.details["assignee"]["degraded_to"] == POLICY_NO_CHANGE
        assert action.details["assignee"]["reason"] == "no_project_lead"

    def test_assignment_failure_does_not_raise_and_is_recorded(self) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.assign_issue.side_effect = RuntimeError("403 Forbidden")
        action = _policy_action()

        # Must not raise.
        apply_assignee_policy(client, "SCRUM-1", "Ready for AI agent", _LEAD_SHAPE, _SA_ID, action)

        assert action.details["assignee"]["applied"] is False
        assert "403" in action.details["assignee"]["error"]
        # No mention attempted after a failed assignment.
        client.add_mention_comment.assert_not_called()

    def test_mention_failure_does_not_raise_and_is_recorded(self) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.add_mention_comment.side_effect = RuntimeError("comment boom")
        action = _policy_action()

        apply_assignee_policy(client, "SCRUM-1", "Ready for AI agent", _LEAD_SHAPE, _SA_ID, action)

        # Assignment still happened and is recorded as applied.
        client.assign_issue.assert_called_once_with("SCRUM-1", _SA_ID)
        assert action.details["assignee"]["applied"] is True
        assert action.details["assignee"]["mention_comment"] is False
        assert "boom" in action.details["assignee"]["mention_error"]

    def test_dry_run_records_intended_assignment(self) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = True
        action = _policy_action()

        apply_assignee_policy(client, "SCRUM-1", "Ready for AI agent", _LEAD_SHAPE, _SA_ID, action)

        # The dry-run gate lives inside the client; the policy still records intent.
        assert action.details["assignee"]["account_id"] == _SA_ID
        assert action.details["assignee"]["applied"] == "dry_run"
        assert action.details["assignee"]["mention_comment"] == "dry_run"


class TestAssignPolicyThroughTransitionPaths:
    """AC: policy applies on both the target-set and Waiting-set promote paths."""

    def _story(self, slug: str = "policy-story") -> StoryMeta:
        return StoryMeta(
            slug=slug,
            path=Path(f"/fake/docs/stories/phase2/{slug}.md"),
            title=slug,
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-70",
            body="",
        )

    def test_target_set_transition_applies_policy(self) -> None:
        story = self._story()
        all_stories = {story.slug: self._story()}
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        # determine_transition -> ready-for-agent for a non-protected, dep-free story.
        mock_client.get_issue_status.return_value = _LEAD_SHAPE.status_to_do

        actions: list[SyncAction] = []
        apply_transition(story, all_stories, mock_client, actions, _LEAD_SHAPE, _SA_ID)

        transition = next(a for a in actions if a.action == "transition")
        mock_client.transition_issue.assert_called_once_with(
            "SCRUM-70", _LEAD_SHAPE.transition_ready_for_agent
        )
        mock_client.assign_issue.assert_called_once_with("SCRUM-70", _SA_ID)
        assert transition.details["assignee"]["account_id"] == _SA_ID

    def test_target_set_assignment_failure_does_not_fail_transition(self) -> None:
        story = self._story()
        all_stories = {story.slug: self._story()}
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.return_value = _LEAD_SHAPE.status_to_do
        mock_client.assign_issue.side_effect = RuntimeError("403")

        actions: list[SyncAction] = []
        apply_transition(story, all_stories, mock_client, actions, _LEAD_SHAPE, _SA_ID)

        # Transition recorded and issued despite the assignment error.
        transition = next(a for a in actions if a.action == "transition")
        mock_client.transition_issue.assert_called_once_with(
            "SCRUM-70", _LEAD_SHAPE.transition_ready_for_agent
        )
        assert transition.details["assignee"]["applied"] is False

    def test_reconcile_promote_applies_policy_and_records_result(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_reconcile_story(stories_root, "blocker", jira_key="CTWR-24")
        w_path = _write_reconcile_story(
            stories_root, "helm-chart", jira_key="CTWR-28", depends_on=["blocker"]
        )
        from methodology_framework.story_discovery import get_all_story_files  # noqa: F401

        all_stories = load_all_stories(stories_root)
        w_url = _reconcile_story_url(tmp_path, w_path)

        mc = MagicMock(spec=JiraClient)
        mc.dry_run = False
        mc.search_waiting_issues_with_story_file.return_value = [("CTWR-28", w_url)]
        mc.get_issue_status.side_effect = lambda key: (
            _LEAD_SHAPE.status_done if key == "CTWR-24" else _LEAD_SHAPE.status_waiting
        )

        actions: list[SyncAction] = []
        reconcile_waiting_set(
            all_stories, mc, actions, _LEAD_SHAPE, _RECONCILE_REPO_URL, tmp_path, _SA_ID
        )

        promoted = next(a for a in actions if a.action == "reconcile_promoted")
        mc.transition_issue.assert_any_call("CTWR-28", _LEAD_SHAPE.transition_ready_for_agent)
        mc.assign_issue.assert_called_once_with("CTWR-28", _SA_ID)
        assert promoted.details["assignee"]["account_id"] == _SA_ID


class TestCreateDoesNotSetAssignee:
    """AC: new-issue creation must not set an assignee."""

    def test_create_fields_have_no_assignee(self) -> None:
        story = StoryMeta(
            slug="new-story",
            path=Path("/fake/docs/stories/phase2/new-story.md"),
            title="New Story",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="body",
        )
        fields = build_jira_fields(
            story,
            _LEAD_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
        )
        assert "assignee" not in fields

    def test_create_path_makes_no_assign_call(self) -> None:
        story = StoryMeta(
            slug="new-story",
            path=Path("/fake/docs/stories/phase2/new-story.md"),
            title="New Story",
            story_type="task",
            labels=["phase2"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key=None,
            body="body",
        )
        all_stories = {story.slug: story}
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.search_by_story_file_url.return_value = None
        mock_client.create_issue.return_value = {"key": "SCRUM-200"}
        mock_client.get_existing_links.return_value = []

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            sync_story(
                story,
                all_stories,
                mock_client,
                actions,
                _LEAD_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        mock_client.assign_issue.assert_not_called()


class TestServiceAccountResolution:
    """AC: DEVIN_SERVICE_ACCOUNT_ID read from env; warn once + degrade when absent."""

    def test_resolves_from_env(self) -> None:
        assert resolve_service_account_id({"DEVIN_SERVICE_ACCOUNT_ID": _SA_ID}) == _SA_ID

    def test_absent_returns_none_with_warning(self, caplog: pytest.LogCaptureFixture) -> None:
        with caplog.at_level(logging.WARNING):
            assert resolve_service_account_id({}) is None
        assert "DEVIN_SERVICE_ACCOUNT_ID" in caplog.text

    def test_blank_returns_none(self) -> None:
        assert resolve_service_account_id({"DEVIN_SERVICE_ACCOUNT_ID": "   "}) is None


# ---------------------------------------------------------------------------
# Tests: playbook-label routing (METH-46)
# ---------------------------------------------------------------------------

_LABEL = "runway"


def _routing_story(
    slug: str = "routing-story",
    *,
    jira_key: str | None = None,
    labels: list[str] | None = None,
    depends_on: list[str] | None = None,
) -> StoryMeta:
    return StoryMeta(
        slug=slug,
        path=Path(f"/fake/docs/stories/phase2/{slug}.md"),
        title=slug.replace("-", " ").title(),
        story_type="task",
        labels=labels if labels is not None else ["phase2"],
        requirements=[],
        depends_on=depends_on or [],
        parent=None,
        tasks=[],
        estimate="4h",
        jira_key=jira_key,
        body="body",
    )


class TestResolveRoutingLabel:
    """AC: routing label = basename of GITHUB_REPOSITORY; absent -> one warning,
    no stamping; legacy DEVIN_PLAYBOOK_MACRO ignored with a deprecation warning."""

    def test_derives_basename_from_env(self) -> None:
        assert resolve_routing_label({"GITHUB_REPOSITORY": "invoice-cloud/runway"}) == "runway"

    def test_derives_basename_no_case_fold_or_sanitize(self) -> None:
        assert resolve_routing_label({"GITHUB_REPOSITORY": "invoice-cloud/Runway-App"}) == (
            "Runway-App"
        )

    def test_bare_repo_without_owner(self) -> None:
        assert resolve_routing_label({"GITHUB_REPOSITORY": "runway"}) == "runway"

    def test_absent_returns_none_with_single_warning(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        with caplog.at_level(logging.WARNING):
            assert resolve_routing_label({}) is None
        assert caplog.text.count("GITHUB_REPOSITORY is not set") == 1

    def test_blank_returns_none(self) -> None:
        assert resolve_routing_label({"GITHUB_REPOSITORY": "   "}) is None

    def test_strips_surrounding_whitespace(self) -> None:
        assert resolve_routing_label({"GITHUB_REPOSITORY": "  invoice-cloud/runway\n"}) == "runway"

    def test_legacy_macro_var_ignored_with_deprecation_warning(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        with caplog.at_level(logging.WARNING):
            label = resolve_routing_label(
                {"GITHUB_REPOSITORY": "invoice-cloud/runway", "DEVIN_PLAYBOOK_MACRO": "!rwy-app"}
            )
        # The legacy value is NOT reinterpreted as a label; derivation wins.
        assert label == "runway"
        deprecation_lines = [
            r.message for r in caplog.records if "DEVIN_PLAYBOOK_MACRO" in r.getMessage()
        ]
        assert len(deprecation_lines) == 1
        assert "delete" in caplog.text.lower()

    def test_legacy_macro_var_alone_still_yields_none(self) -> None:
        assert resolve_routing_label({"DEVIN_PLAYBOOK_MACRO": "!rwy-app"}) is None


class TestBuildJiraFieldsRoutingLabel:
    """AC: CREATE payload carries the routing label add-only when the macro is set."""

    def _fields(self, story: StoryMeta, macro: str | None) -> dict[str, Any]:
        return build_jira_fields(
            story,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
            playbook_macro=macro,
        )

    def test_macro_appended_to_labels(self) -> None:
        fields = self._fields(_routing_story(), _LABEL)
        assert _LABEL in fields["labels"]

    def test_no_macro_leaves_labels_unchanged(self) -> None:
        fields = self._fields(_routing_story(), None)
        assert _LABEL not in fields["labels"]

    def test_macro_not_duplicated_when_already_present(self) -> None:
        fields = self._fields(_routing_story(labels=["phase2", _LABEL]), _LABEL)
        assert fields["labels"].count(_LABEL) == 1

    def test_add_only_preserves_existing_labels(self) -> None:
        fields = self._fields(_routing_story(labels=["phase2", "framework"]), _LABEL)
        assert {"phase2", "framework", _LABEL} <= set(fields["labels"])


class TestReservedTriggerLabelStrip:
    """AC (METH-52): the sync strips reserved Devin trigger labels (`devin`
    case-insensitive, any `!`-prefixed) from the story-derived label set before
    every CREATE and UPDATE payload, with a per-label warning, while leaving the
    deliberately-stamped repo-name routing label untouched."""

    def _fields(self, story: StoryMeta, macro: str | None = None) -> dict[str, Any]:
        return build_jira_fields(
            story,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
            playbook_macro=macro,
        )

    def _update_labels(self, labels: list[str]) -> list[str]:
        story = StoryMeta(
            slug="reserved-update",
            path=Path("/fake/docs/stories/phase2/reserved-update.md"),
            title="Reserved Update",
            story_type="task",
            labels=labels,
            requirements=["REQ-VIZ-1"],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-50",
            body="body",
        )
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        actions: list[SyncAction] = []
        run_sync_passes(
            [story],
            {},
            mock_client,
            actions,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
        )
        mock_client.update_issue.assert_called_once()
        update_fields = mock_client.update_issue.call_args.args[1]
        return update_fields["labels"]

    def test_create_payload_excludes_devin(self) -> None:
        fields = self._fields(_routing_story(labels=["phase2", "devin"]))
        assert "devin" not in fields["labels"]
        assert "phase2" in fields["labels"]

    def test_create_payload_excludes_bang_prefixed(self) -> None:
        fields = self._fields(_routing_story(labels=["phase2", "!router", "!rwy-app"]))
        assert not any(label.startswith("!") for label in fields["labels"])
        assert "phase2" in fields["labels"]

    def test_update_payload_excludes_reserved(self) -> None:
        labels = self._update_labels(["phase2", "devin", "!router"])
        assert "devin" not in labels
        assert not any(label.startswith("!") for label in labels)
        assert "phase2" in labels

    def test_case_insensitive_devin_stripped(self) -> None:
        for variant in ("DEVIN", "Devin", "dEvIn"):
            fields = self._fields(_routing_story(labels=["phase2", variant]))
            assert variant not in fields["labels"], variant
            assert not any(label.lower() == "devin" for label in fields["labels"])

    def test_non_reserved_label_containing_devin_kept(self) -> None:
        # Only the exact string `devin` is reserved, not substrings.
        fields = self._fields(_routing_story(labels=["devin-tools", "predevin"]))
        assert {"devin-tools", "predevin"} <= set(fields["labels"])

    def test_warning_emitted_per_stripped_label(self, caplog: pytest.LogCaptureFixture) -> None:
        with caplog.at_level(logging.WARNING, logger="methodology_framework.jira_fields"):
            self._fields(_routing_story(slug="warn-story", labels=["phase2", "devin", "!router"]))
        warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
        assert any("devin" in m and "warn-story" in m for m in warnings)
        assert any("!router" in m and "warn-story" in m for m in warnings)

    def test_routing_label_present_while_devin_stripped(self) -> None:
        fields = self._fields(_routing_story(labels=["phase2", "devin"]), _LABEL)
        assert _LABEL in fields["labels"]
        assert "devin" not in fields["labels"]


class TestCreateStampsRoutingLabel:
    """AC: new issues are created with the routing label in the create payload."""

    def test_create_payload_includes_label(self) -> None:
        story = _routing_story(slug="born-routed")
        all_stories = {story.slug: story}
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.search_by_story_file_url.return_value = None
        mock_client.create_issue.return_value = {"key": "SCRUM-300"}
        mock_client.shape = _TEST_SHAPE

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            sync_story(
                story,
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
                playbook_macro=_LABEL,
            )

        created_fields = mock_client.create_issue.call_args.args[0]
        assert _LABEL in created_fields["labels"]


class TestEnsureRoutingLabel:
    """AC: pre-transition backstop is add-only, born-routed-skipping, non-fatal."""

    def test_adds_label_and_records_result(self) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        action = _policy_action()

        ensure_routing_label(client, "SCRUM-1", _LABEL, action)

        client.add_label.assert_called_once_with("SCRUM-1", _LABEL)
        assert action.details["routing_label"]["label"] == _LABEL
        assert action.details["routing_label"]["applied"] is True

    def test_born_routed_skips_api_write(self) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        action = _policy_action()

        ensure_routing_label(client, "SCRUM-1", _LABEL, action, born_routed=True)

        client.add_label.assert_not_called()
        assert action.details["routing_label"]["applied"] == "skipped_born_routed"

    def test_absent_macro_makes_no_call_and_no_record(self) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        action = _policy_action()

        ensure_routing_label(client, "SCRUM-1", None, action)

        client.add_label.assert_not_called()
        assert "routing_label" not in action.details

    def test_dry_run_records_intent(self) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = True
        action = _policy_action()

        ensure_routing_label(client, "SCRUM-1", _LABEL, action)

        # The dry-run gate lives inside the client; the backstop still records intent.
        assert action.details["routing_label"]["applied"] == "dry_run"

    def test_label_failure_does_not_raise_and_is_recorded(self) -> None:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.add_label.side_effect = RuntimeError("403 Forbidden")
        action = _policy_action()

        # Must not raise.
        ensure_routing_label(client, "SCRUM-1", _LABEL, action)

        assert action.details["routing_label"]["applied"] is False
        assert "403" in action.details["routing_label"]["error"]


class TestRoutingLabelThroughTransitionPaths:
    """AC: label ensured before transition on both target-set and reconcile paths."""

    def _story(self, slug: str = "routing-story") -> StoryMeta:
        return _routing_story(slug, jira_key="SCRUM-70")

    def test_target_set_stamps_label_before_transition(self) -> None:
        story = self._story()
        all_stories = {story.slug: self._story()}
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.return_value = _LEAD_SHAPE.status_to_do

        actions: list[SyncAction] = []
        apply_transition(story, all_stories, mock_client, actions, _LEAD_SHAPE, _SA_ID, _LABEL)

        mock_client.add_label.assert_called_once_with("SCRUM-70", _LABEL)
        method_order = [c[0] for c in mock_client.method_calls]
        assert method_order.index("add_label") < method_order.index("transition_issue")
        # Ordering: label -> transition -> assignee.
        assert method_order.index("transition_issue") < method_order.index("assign_issue")
        transition = next(a for a in actions if a.action == "transition")
        assert transition.details["routing_label"]["label"] == _LABEL

    def test_target_set_born_routed_skips_label_write(self) -> None:
        story = self._story()
        all_stories = {story.slug: self._story()}
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.return_value = _LEAD_SHAPE.status_to_do

        actions: list[SyncAction] = []
        apply_transition(
            story,
            all_stories,
            mock_client,
            actions,
            _LEAD_SHAPE,
            _SA_ID,
            _LABEL,
            born_routed=True,
        )

        mock_client.add_label.assert_not_called()
        mock_client.transition_issue.assert_called_once_with(
            "SCRUM-70", _LEAD_SHAPE.transition_ready_for_agent
        )

    def test_target_set_label_failure_does_not_fail_transition(self) -> None:
        story = self._story()
        all_stories = {story.slug: self._story()}
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.return_value = _LEAD_SHAPE.status_to_do
        mock_client.add_label.side_effect = RuntimeError("label boom")

        actions: list[SyncAction] = []
        apply_transition(story, all_stories, mock_client, actions, _LEAD_SHAPE, _SA_ID, _LABEL)

        mock_client.transition_issue.assert_called_once_with(
            "SCRUM-70", _LEAD_SHAPE.transition_ready_for_agent
        )
        transition = next(a for a in actions if a.action == "transition")
        assert transition.details["routing_label"]["applied"] is False

    def test_no_macro_stamps_nothing_on_transition(self) -> None:
        story = self._story()
        all_stories = {story.slug: self._story()}
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.get_issue_status.return_value = _LEAD_SHAPE.status_to_do

        actions: list[SyncAction] = []
        apply_transition(story, all_stories, mock_client, actions, _LEAD_SHAPE, _SA_ID, None)

        mock_client.add_label.assert_not_called()
        mock_client.transition_issue.assert_called_once()

    def test_reconcile_promote_stamps_label_before_transition(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_reconcile_story(stories_root, "blocker", jira_key="CTWR-24")
        w_path = _write_reconcile_story(
            stories_root, "helm-chart", jira_key="CTWR-28", depends_on=["blocker"]
        )
        all_stories = load_all_stories(stories_root)
        w_url = _reconcile_story_url(tmp_path, w_path)

        mc = MagicMock(spec=JiraClient)
        mc.dry_run = False
        mc.search_waiting_issues_with_story_file.return_value = [("CTWR-28", w_url)]
        mc.get_issue_status.side_effect = lambda key: (
            _LEAD_SHAPE.status_done if key == "CTWR-24" else _LEAD_SHAPE.status_waiting
        )

        actions: list[SyncAction] = []
        reconcile_waiting_set(
            all_stories,
            mc,
            actions,
            _LEAD_SHAPE,
            _RECONCILE_REPO_URL,
            tmp_path,
            _SA_ID,
            _LABEL,
        )

        mc.add_label.assert_called_once_with("CTWR-28", _LABEL)
        method_order = [c[0] for c in mc.method_calls]
        assert method_order.index("add_label") < method_order.index("transition_issue")
        promoted = next(a for a in actions if a.action == "reconcile_promoted")
        assert promoted.details["routing_label"]["label"] == _LABEL


class TestClientAddLabel:
    """AC: add_label uses the add-only update verb; dry-run makes no network call."""

    def _client(self, *, dry_run: bool) -> JiraClient:
        client = JiraClient(
            base_url="https://example.atlassian.net",
            project_key="TEST",
            oauth_access_token="fake-token",
            dry_run=dry_run,
        )
        client.session = MagicMock()
        client.session.put.return_value = MagicMock(content=b"", ok=True)
        return client

    def test_add_label_uses_add_verb(self) -> None:
        client = self._client(dry_run=False)
        client.add_label("SCRUM-1", _LABEL)
        args, kwargs = client.session.put.call_args
        assert args[0].endswith("/issue/SCRUM-1")
        assert kwargs["json"] == {"update": {"labels": [{"add": _LABEL}]}}

    def test_add_label_dry_run_makes_no_network_call(self) -> None:
        client = self._client(dry_run=True)
        client.add_label("SCRUM-1", _LABEL)
        client.session.put.assert_not_called()


class TestMacroThroughRunSyncPasses:
    """AC: run_sync_passes stamps CREATE and skips the backstop for born-routed keys."""

    def test_create_born_routed_then_transition_skips_label_write(self) -> None:
        story = _routing_story(slug="fresh")
        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.search_by_story_file_url.return_value = None
        mock_client.create_issue.return_value = {"key": "SCRUM-400"}
        mock_client.get_existing_links.return_value = []
        mock_client.get_issue_status.return_value = _LEAD_SHAPE.status_to_do
        mock_client.shape = _LEAD_SHAPE

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            run_sync_passes(
                [story],
                {story.slug: story},
                mock_client,
                actions,
                _LEAD_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
                _SA_ID,
                playbook_macro=_LABEL,
            )

        # Born routed via the CREATE payload; the pre-transition backstop must
        # not issue a redundant label PUT for it.
        created_fields = mock_client.create_issue.call_args.args[0]
        assert _LABEL in created_fields["labels"]
        mock_client.add_label.assert_not_called()
        mock_client.transition_issue.assert_called_once_with(
            "SCRUM-400", _LEAD_SHAPE.transition_ready_for_agent
        )


class TestProjectLeadDiscovery:
    """AC: JiraShape.project_lead_account_id discovered from /project/{key}."""

    def _session(self, payload: object, *, ok: bool = True) -> MagicMock:
        session = MagicMock()
        resp = MagicMock()
        resp.json.return_value = payload
        if not ok:
            resp.raise_for_status.side_effect = RuntimeError("404")
        session.get.return_value = resp
        return session

    def test_discovers_active_lead(self) -> None:
        session = self._session({"lead": {"accountId": _LEAD_ID, "active": True}})
        assert discover_project_lead_account_id(session, "https://x", "METH") == _LEAD_ID

    def test_lead_without_active_flag_is_accepted(self) -> None:
        session = self._session({"lead": {"accountId": _LEAD_ID}})
        assert discover_project_lead_account_id(session, "https://x", "METH") == _LEAD_ID

    def test_inactive_lead_degrades_to_none(self, caplog: pytest.LogCaptureFixture) -> None:
        session = self._session({"lead": {"accountId": _LEAD_ID, "active": False}})
        with caplog.at_level(logging.WARNING):
            assert discover_project_lead_account_id(session, "https://x", "METH") is None
        assert "inactive" in caplog.text

    def test_missing_lead_degrades_to_none(self) -> None:
        session = self._session({"key": "METH"})
        assert discover_project_lead_account_id(session, "https://x", "METH") is None

    def test_request_failure_degrades_to_none(self) -> None:
        session = self._session({}, ok=False)
        assert discover_project_lead_account_id(session, "https://x", "METH") is None


class TestAssignAndMentionClientHelpers:
    """AC: assign_issue hits the assignee endpoint; mention uses a real ADF node."""

    def _client(self, *, dry_run: bool) -> JiraClient:
        client = JiraClient(
            base_url="https://example.atlassian.net",
            project_key="TEST",
            oauth_access_token="fake-token",
            dry_run=dry_run,
        )
        client.session = MagicMock()
        client.session.put.return_value = MagicMock(content=b"", ok=True)
        client.session.post.return_value = MagicMock(content=b"", ok=True)
        return client

    def test_assign_issue_puts_account_id(self) -> None:
        client = self._client(dry_run=False)
        client.assign_issue("SCRUM-1", _SA_ID)
        args, kwargs = client.session.put.call_args
        assert args[0].endswith("/issue/SCRUM-1/assignee")
        assert kwargs["json"] == {"accountId": _SA_ID}

    def test_assign_issue_clears_with_null(self) -> None:
        client = self._client(dry_run=False)
        client.assign_issue("SCRUM-1", None)
        _, kwargs = client.session.put.call_args
        assert kwargs["json"] == {"accountId": None}

    def test_assign_issue_dry_run_makes_no_network_call(self) -> None:
        client = self._client(dry_run=True)
        client.assign_issue("SCRUM-1", _SA_ID)
        client.session.put.assert_not_called()

    def test_mention_comment_builds_adf_mention_node(self) -> None:
        client = self._client(dry_run=False)
        client.add_mention_comment("SCRUM-1", _SA_ID, "ready for pickup.")
        args, kwargs = client.session.post.call_args
        assert args[0].endswith("/issue/SCRUM-1/comment")
        content = kwargs["json"]["body"]["content"][0]["content"]
        mention = content[0]
        assert mention["type"] == "mention"
        assert mention["attrs"]["id"] == _SA_ID

    def test_mention_comment_dry_run_makes_no_network_call(self) -> None:
        client = self._client(dry_run=True)
        client.add_mention_comment("SCRUM-1", _SA_ID, "x")
        client.session.post.assert_not_called()


# Tests: Epic-scoped story scanning — skip closed epics (METH-39)
# ---------------------------------------------------------------------------


def _write_epic_marker(
    stories_root: Path,
    epic_slug: str,
    *,
    closed: bool = False,
    deprecated_status: str | None = None,
    title: str | None = None,
    jira_key: str | None = None,
    feature_branch: str | None = None,
) -> Path:
    """Write an epic.md marker for *epic_slug*.

    Epic state is position-derived (METH-71), so a *closed* epic's marker is
    written under the ``done/`` tier rather than carrying a frontmatter field.
    *deprecated_status* injects a leftover ``status:`` key to exercise the
    deprecation path.
    """
    title = title or epic_slug.replace("-", " ").title()
    jira_key_line = "null" if jira_key is None else jira_key
    lines = ["---", f"title: {title}"]
    if deprecated_status is not None:
        lines.append(f"status: {deprecated_status}")
    lines.append(f"jira_key: {jira_key_line}")
    if feature_branch is not None:
        lines.append(f"feature_branch: {feature_branch}")
    lines += ["---", "", f"# {title}", ""]
    text = "\n".join(lines)
    d = stories_root / DONE_TIER / epic_slug if closed else stories_root / epic_slug
    d.mkdir(parents=True, exist_ok=True)
    p = d / "epic.md"
    p.write_text(text, encoding="utf-8")
    return p


def _write_epic_story(
    stories_root: Path,
    epic_slug: str,
    slug: str,
    *,
    jira_key: str | None,
    depends_on: list[str] | None = None,
    waived: bool = False,
    closed_epic: bool = False,
) -> Path:
    """Write a story file under an epic directory (``stories_root/<epic>/``).

    *closed_epic* places it under the retired epic's ``done/<epic>/`` directory.
    """
    depends_on = depends_on or []
    fm_deps = "[" + ", ".join(depends_on) + "]"
    jira_key_line = "null" if jira_key is None else jira_key
    lines = [
        "---",
        f"title: {slug.replace('-', ' ').title()}",
        "type: task",
        "labels: [framework]",
        "requirements: [REQ-1]",
        f"depends_on: {fm_deps}",
        "parent: null",
        "tasks: []",
        "estimate: 4h",
        f"jira_key: {jira_key_line}",
    ]
    if waived:
        lines.append("waived: true")
    lines += ["---", "", f"# {slug}", ""]
    d = stories_root / DONE_TIER / epic_slug if closed_epic else stories_root / epic_slug
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{slug}.md"
    p.write_text("\n".join(lines), encoding="utf-8")
    return p


def _actions_for_slug(actions: list[SyncAction], slug: str) -> list[SyncAction]:
    return [a for a in actions if a.slug == slug]


class TestParseEpicFile:
    """METH-71 AC1/AC2 — epic state derives from position; ``status:`` is deprecated."""

    def test_parse_open_epic(self, tmp_path: Path) -> None:
        p = _write_epic_marker(tmp_path, "active-epic", jira_key="METH-100")
        epic = parse_epic_file(p, tmp_path)
        assert isinstance(epic, EpicMeta)
        assert epic.slug == "active-epic"
        assert epic.status == "open"
        assert epic.is_closed is False
        assert epic.jira_key == "METH-100"

    def test_parse_closed_epic(self, tmp_path: Path) -> None:
        p = _write_epic_marker(tmp_path, "shipped-epic", closed=True)
        epic = parse_epic_file(p, tmp_path)
        assert epic.status == "closed"
        assert epic.is_closed is True
        assert epic.jira_key is None

    def test_no_status_field_parses(self, tmp_path: Path) -> None:
        """The field is gone from the schema — its absence is the normal case."""
        d = tmp_path / "no-status"
        d.mkdir(parents=True)
        p = d / "epic.md"
        p.write_text("---\ntitle: No Status\njira_key: null\n---\n", encoding="utf-8")
        assert parse_epic_file(p, tmp_path).status == "open"

    def test_position_beats_a_leftover_status_field(self, tmp_path: Path) -> None:
        """A stale ``status:`` never controls state — position does, both ways."""
        active = _write_epic_marker(tmp_path, "still-active", deprecated_status="closed")
        retired = _write_epic_marker(tmp_path, "retired", closed=True, deprecated_status="open")

        assert parse_epic_file(active, tmp_path).is_closed is False
        assert parse_epic_file(retired, tmp_path).is_closed is True

    def test_agreeing_status_field_warns_once_naming_the_file(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        p = _write_epic_marker(tmp_path, "agreeing", deprecated_status="open")

        with caplog.at_level(logging.WARNING, logger="methodology_framework.story_parser"):
            parse_epic_file(p, tmp_path)

        records = [r for r in caplog.records if "status" in r.getMessage()]
        assert [r.levelno for r in records] == [logging.WARNING]
        assert str(p) in records[0].getMessage()
        assert "Deprecated" in records[0].getMessage()

    def test_contradicting_status_field_is_louder_but_non_fatal(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        p = _write_epic_marker(tmp_path, "retired", closed=True, deprecated_status="open")

        with caplog.at_level(logging.WARNING, logger="methodology_framework.story_parser"):
            epic = parse_epic_file(p, tmp_path)

        assert epic.is_closed is True  # parsing succeeded — the field is ignored
        records = [r for r in caplog.records if "status" in r.getMessage()]
        assert [r.levelno for r in records] == [logging.ERROR]
        assert str(p) in records[0].getMessage()

    def test_unrecognized_status_value_is_ignored_loudly(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A typo used to be a hard parse error; now it is ignored and logged loud."""
        p = _write_epic_marker(tmp_path, "typo", deprecated_status="archived")

        with caplog.at_level(logging.WARNING, logger="methodology_framework.story_parser"):
            epic = parse_epic_file(p, tmp_path)

        assert epic.status == "open"
        assert [r.levelno for r in caplog.records] == [logging.ERROR]

    def test_position_derivation_without_a_stories_root(self, tmp_path: Path) -> None:
        """Callers that cannot supply the root fall back to a ``done`` path segment."""
        p = _write_epic_marker(tmp_path, "shipped-epic", closed=True)
        assert parse_epic_file(p).is_closed is True

    def test_absent_feature_branch_key_is_default_branch_shaped(self, tmp_path: Path) -> None:
        """METH-118 — every pre-flag marker keeps its default-branch shape."""
        p = _write_epic_marker(tmp_path, "ordinary")
        epic = parse_epic_file(p, tmp_path)
        assert epic.feature_branch is False
        assert epic.target_branch is None

    def test_explicit_false_feature_branch(self, tmp_path: Path) -> None:
        p = _write_epic_marker(tmp_path, "ordinary", feature_branch="false")
        epic = parse_epic_file(p, tmp_path)
        assert epic.feature_branch is False
        assert epic.target_branch is None

    def test_true_feature_branch_derives_the_branch_from_the_slug(self, tmp_path: Path) -> None:
        p = _write_epic_marker(tmp_path, "payments-rewrite", feature_branch="true")
        epic = parse_epic_file(p, tmp_path)
        assert epic.feature_branch is True
        assert epic.target_branch == "fb/payments-rewrite"

    @pytest.mark.parametrize("value", ['"true"', "yes-please", "1", "[]"])
    def test_non_boolean_feature_branch_raises_naming_the_file(
        self, tmp_path: Path, value: str
    ) -> None:
        """Truthiness would opt a whole epic's stories onto an undeclared branch."""
        p = _write_epic_marker(tmp_path, "ambiguous", feature_branch=value)
        with pytest.raises(ValueError) as exc:
            parse_epic_file(p, tmp_path)
        assert "feature_branch" in str(exc.value)
        assert str(p) in str(exc.value)

    def test_missing_title_raises(self, tmp_path: Path) -> None:
        d = tmp_path / "no-title"
        d.mkdir(parents=True)
        p = d / "epic.md"
        p.write_text("---\nstatus: open\n---\n", encoding="utf-8")
        with pytest.raises(ValueError, match="Missing required 'title'"):
            parse_epic_file(p)


class TestLoadAllStoriesEpicTagging:
    """AC2 / AC5 — load_all_stories tags every story; epic.md is never a story."""

    def _seed(self, tmp_path: Path) -> Path:
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "active")
        _write_epic_story(stories_root, "active", "open-feature", jira_key="METH-40")
        _write_epic_marker(stories_root, "shipped", closed=True)
        _write_epic_story(
            stories_root, "shipped", "closed-feature", jira_key="METH-50", closed_epic=True
        )
        # Flat story (no epic.md on its path).
        flat_dir = stories_root / "phase1"
        flat_dir.mkdir(parents=True, exist_ok=True)
        (flat_dir / "flat-story.md").write_text(
            "---\ntitle: Flat Story\ntype: task\nlabels: [phase1]\n"
            "requirements: [REQ-1]\ndepends_on: []\nparent: null\ntasks: []\n"
            "estimate: 4h\njira_key: METH-60\n---\n\n# flat-story\n",
            encoding="utf-8",
        )
        return stories_root

    def test_all_stories_tagged_and_epic_md_excluded(self, tmp_path: Path) -> None:
        stories_root = self._seed(tmp_path)
        stories = load_all_stories(stories_root)

        # epic.md markers are never returned as stories.
        assert "epic" not in stories
        assert set(stories) == {"open-feature", "closed-feature", "flat-story"}

        assert stories["open-feature"].epic_slug == "active"
        assert stories["open-feature"].epic_closed is False

        assert stories["closed-feature"].epic_slug == "shipped"
        assert stories["closed-feature"].epic_closed is True

        # Flat layout stays inert.
        assert stories["flat-story"].epic_slug is None
        assert stories["flat-story"].epic_closed is False

    def test_discover_epics_indexes_both_epics(self, tmp_path: Path) -> None:
        stories_root = self._seed(tmp_path)
        index = discover_epics(stories_root)
        by_slug = {meta.slug: meta for meta in index.values()}
        assert by_slug["active"].status == "open"
        assert by_slug["shipped"].status == "closed"

    def test_keyed_outline_is_not_available_to_dependency_lookup(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        outline = _write_reconcile_story(stories_root, "draft", jira_key="CTWR-42")
        outline.write_text(
            outline.read_text(encoding="utf-8").replace(
                "---\n", "---\nauthoring_stage: null\n", 1
            ),
            encoding="utf-8",
        )
        _write_reconcile_story(stories_root, "finished", jira_key="CTWR-43")

        stories = load_all_stories(stories_root)

        assert "draft" not in stories
        assert resolve_slug_to_key("draft", stories) is None
        assert resolve_slug_to_key("finished", stories) == "CTWR-43"


class TestSelectOpenEpicTargets:
    """AC3 / AC5 — closed-epic stories excluded from the target set."""

    def test_closed_epic_stories_dropped_flat_and_open_kept(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "active")
        open_p = _write_epic_story(stories_root, "active", "open-feature", jira_key="METH-40")
        _write_epic_marker(stories_root, "shipped", closed=True)
        closed_p = _write_epic_story(
            stories_root, "shipped", "closed-feature", jira_key="METH-50", closed_epic=True
        )
        flat_dir = stories_root / "phase1"
        flat_dir.mkdir(parents=True, exist_ok=True)
        flat_p = flat_dir / "flat-story.md"
        flat_p.write_text(
            "---\ntitle: Flat Story\ntype: task\nlabels: [phase1]\n"
            "requirements: [REQ-1]\ndepends_on: []\nparent: null\ntasks: []\n"
            "estimate: 4h\njira_key: METH-60\n---\n\n# flat-story\n",
            encoding="utf-8",
        )

        epic_index = discover_epics(stories_root)
        targets = [parse_story_file(p) for p in (open_p, closed_p, flat_p)]
        selected = select_open_epic_targets(targets, epic_index)

        slugs = {s.slug for s in selected}
        assert slugs == {"open-feature", "flat-story"}
        assert "closed-feature" not in slugs


class TestClosingInvariantValidation:
    """AC6 — closing-invariant validation: failure listing + warning."""

    def _story(
        self,
        slug: str,
        *,
        jira_key: str | None,
        epic_slug: str | None,
        epic_closed: bool,
        waived: bool = False,
        depends_on: list[str] | None = None,
    ) -> StoryMeta:
        s = _make_story_meta(slug, jira_key=jira_key, depends_on=depends_on)
        s.epic_slug = epic_slug
        s.epic_closed = epic_closed
        s.waived = waived
        return s

    def _client(self, status_map: dict[str, str]) -> MagicMock:
        mc = MagicMock(spec=JiraClient)
        mc.get_issue_status.side_effect = lambda key: status_map[key]
        return mc

    def test_closed_epic_with_non_done_story_fails(self) -> None:
        all_stories = {
            "shipped-a": self._story(
                "shipped-a", jira_key="METH-50", epic_slug="shipped", epic_closed=True
            ),
        }
        client = self._client({"METH-50": _TEST_SHAPE.status_in_progress})
        errors, warnings = validate_closing_invariants(all_stories, client, _TEST_SHAPE)
        assert len(errors) == 1
        assert "shipped-a" in errors[0]
        assert warnings == []

    def test_closed_epic_all_done_or_waived_passes(self) -> None:
        all_stories = {
            "done-story": self._story(
                "done-story", jira_key="METH-50", epic_slug="shipped", epic_closed=True
            ),
            "waived-story": self._story(
                "waived-story",
                jira_key="METH-51",
                epic_slug="shipped",
                epic_closed=True,
                waived=True,
            ),
        }
        # waived-story's status is never read (waived short-circuits).
        client = self._client({"METH-50": _TEST_SHAPE.status_done})
        errors, warnings = validate_closing_invariants(all_stories, client, _TEST_SHAPE)
        assert errors == []
        assert warnings == []

    def test_open_epic_dep_on_non_done_closed_epic_story_warns(self) -> None:
        all_stories = {
            "closed-dep": self._story(
                "closed-dep",
                jira_key="METH-50",
                epic_slug="shipped",
                epic_closed=True,
                waived=True,
            ),
            "open-consumer": self._story(
                "open-consumer",
                jira_key="METH-40",
                epic_slug="active",
                epic_closed=False,
                depends_on=["closed-dep"],
            ),
        }
        client = self._client(
            {"METH-50": _TEST_SHAPE.status_in_progress, "METH-40": _TEST_SHAPE.status_to_do}
        )
        errors, warnings = validate_closing_invariants(all_stories, client, _TEST_SHAPE)
        # closed-dep is waived -> no error; but the open consumer depends on it
        # while it is not Done -> warning.
        assert errors == []
        assert len(warnings) == 1
        assert "open-consumer" in warnings[0]
        assert "closed-dep" in warnings[0]


class TestEpicScopedSyncIntegration:
    """AC3 / AC4 — end-to-end via main(): target exclusion + read-only reads."""

    def test_closed_epic_story_generates_zero_actions(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "active")
        open_p = _write_epic_story(stories_root, "active", "open-feature", jira_key="CTWR-40")
        _write_epic_marker(stories_root, "shipped", closed=True)
        closed_p = _write_epic_story(
            stories_root, "shipped", "closed-feature", jira_key="CTWR-50", closed_epic=True
        )

        status_map = {
            "CTWR-40": _TEST_SHAPE.status_to_do,
            "CTWR-50": _TEST_SHAPE.status_done,  # satisfies the closing invariant
        }
        mc = _make_reconcile_client(status_map, [])

        result, actions = _run_reconcile_main(
            ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
            tmp_path,
            mc,
            monkeypatch,
            changed_files=[open_p, closed_p],
        )

        assert result == 0
        # The closed-epic story never appears in any planned action.
        assert _actions_for_slug(actions, "closed-feature") == []
        # The open-epic story is still processed.
        assert _actions_for_slug(actions, "open-feature")

    def test_closing_invariant_violation_fails_run(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "shipped", closed=True)
        _write_epic_story(
            stories_root, "shipped", "not-done-yet", jira_key="CTWR-50", closed_epic=True
        )

        mc = _make_reconcile_client({"CTWR-50": _TEST_SHAPE.status_in_progress}, [])

        result, _ = _run_reconcile_main(
            ["--project-key", "CTWR", "--all"],
            tmp_path,
            mc,
            monkeypatch,
        )
        assert result == 1

    def test_reconcile_reverse_map_includes_closed_epic_story(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A Waiting issue pointing at a closed-epic story is classified (held),
        not reported as story_file_not_found — proving url_to_story includes it."""
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "shipped", closed=True)
        # waived so the closing invariant passes even though it is not Done.
        closed_p = _write_epic_story(
            stories_root,
            "shipped",
            "shipped-feature",
            jira_key="CTWR-50",
            depends_on=["wip-blocker"],
            waived=True,
            closed_epic=True,
        )
        _write_epic_marker(stories_root, "active")
        _write_epic_story(stories_root, "active", "wip-blocker", jira_key="CTWR-70")
        closed_url = _reconcile_story_url(tmp_path, closed_p)

        status_map = {
            "CTWR-70": _TEST_SHAPE.status_in_progress,  # blocker not Done
        }
        mc = _make_reconcile_client(status_map, [("CTWR-50", closed_url)])

        result, actions = _run_reconcile_main(
            ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
            tmp_path,
            mc,
            monkeypatch,
            changed_files=[],
        )

        assert result == 0
        held = _find_actions(actions, "reconcile_held")
        assert [a.jira_key for a in held] == ["CTWR-50"]
        assert held[0].details["reason"].startswith("dep_not_done")
        assert held[0].details["reason"] != "story_file_not_found"

    def test_resolve_slug_to_key_resolves_closed_epic_dep_and_promotes(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An open-epic story depending on a Done closed-epic story promotes —
        the closed-epic slug must resolve through resolve_slug_to_key."""
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "shipped", closed=True)
        _write_epic_story(
            stories_root, "shipped", "done-dep", jira_key="CTWR-50", closed_epic=True
        )
        _write_epic_marker(stories_root, "active")
        consumer_p = _write_epic_story(
            stories_root, "active", "needs-dep", jira_key="CTWR-40", depends_on=["done-dep"]
        )
        consumer_url = _reconcile_story_url(tmp_path, consumer_p)

        status_map = {
            "CTWR-50": _TEST_SHAPE.status_done,  # closed-epic dep is Done
        }
        mc = _make_reconcile_client(status_map, [("CTWR-40", consumer_url)])

        result, actions = _run_reconcile_main(
            ["--project-key", "CTWR", "--since-ref", "HEAD~1"],
            tmp_path,
            mc,
            monkeypatch,
            changed_files=[],
        )

        assert result == 0
        promoted = _find_actions(actions, "reconcile_promoted")
        assert [a.jira_key for a in promoted] == ["CTWR-40"]


class TestReconcileJqlHasNoEpicClause:
    """AC7 — the reconcile JQL stays project-wide (no epic clause)."""

    def test_no_epic_clause_in_reconcile_jql(self) -> None:
        client = JiraClient(
            base_url="https://example.atlassian.net",
            project_key="METH",
            oauth_access_token="fake-token",
            dry_run=False,
        )
        client.shape = _TEST_SHAPE
        with patch.object(client, "_post", return_value={"issues": []}) as mock_post:
            client.search_waiting_issues_with_story_file()
        _, body = mock_post.call_args.args
        assert "epic" not in body["jql"].lower()


# ---------------------------------------------------------------------------
# METH-42 — Sync epic directories to Jira Epics with story parent links
# ---------------------------------------------------------------------------

_DISC_BASE = "https://example.atlassian.net"


def _disc_session(
    *,
    createmeta: Any = "raise",
    project: Any = "raise",
    fields: list[dict[str, Any]] | None = None,
) -> MagicMock:
    """Mock requests.Session for Epic/style/field discovery.

    ``createmeta`` / ``project`` accept a dict (returned as JSON), the sentinel
    ``"raise"`` (the endpoint errors — exercising the fallback paths), or
    ``None`` (returns ``None`` JSON).
    """
    session = MagicMock()

    def _get(url: str) -> MagicMock:
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        if "/issue/createmeta/" in url:
            if createmeta == "raise":
                raise RuntimeError("createmeta unavailable")
            resp.json.return_value = createmeta
        elif url.endswith("/field"):
            resp.json.return_value = fields or []
        elif "/project/" in url:
            if project == "raise":
                raise RuntimeError("project unavailable")
            resp.json.return_value = project
        return resp

    session.get = _get
    return session


class TestDiscoverEpicIssueType:
    """AC1 — Epic issue type resolves by hierarchy level 1, name as fallback."""

    def test_resolves_by_hierarchy_level_over_name(self) -> None:
        # The level-1 type is named 'Feature', not 'Epic' — hierarchy wins.
        session = _disc_session(
            createmeta={
                "issueTypes": [
                    {"id": "10004", "name": "Story", "hierarchyLevel": 0},
                    {"id": "10010", "name": "Feature", "hierarchyLevel": 1},
                    {"id": "10099", "name": "Epic", "hierarchyLevel": 2},
                ]
            }
        )
        assert discover_epic_issue_type(session, _DISC_BASE, "METH") == "10010"

    def test_falls_back_to_name_epic(self) -> None:
        session = _disc_session(
            createmeta={
                "issueTypes": [
                    {"id": "10004", "name": "Story"},
                    {"id": "10000", "name": "Epic"},
                ]
            }
        )
        assert discover_epic_issue_type(session, _DISC_BASE, "METH") == "10000"

    def test_falls_back_to_project_endpoint(self) -> None:
        # create metadata errors; the /project/{key} object exposes the Epic.
        session = _disc_session(
            createmeta="raise",
            project={"id": "1", "issueTypes": [{"id": "10000", "hierarchyLevel": 1}]},
        )
        assert discover_epic_issue_type(session, _DISC_BASE, "METH") == "10000"

    def test_missing_epic_raises_loudly(self) -> None:
        session = _disc_session(
            createmeta={"issueTypes": [{"id": "10004", "name": "Story", "hierarchyLevel": 0}]},
            project={"id": "1", "issueTypes": [{"id": "10004", "name": "Story"}]},
        )
        with pytest.raises(DiscoveryError, match="Epic issue type"):
            discover_epic_issue_type(session, _DISC_BASE, "METH")


class TestDiscoverProjectStyle:
    """AC2/AC3 — project style is recorded and both styles are recognized."""

    def test_team_managed_from_style(self) -> None:
        session = _disc_session(project={"style": "next-gen"})
        assert discover_project_style(session, _DISC_BASE, "METH") == "team-managed"

    def test_team_managed_from_simplified(self) -> None:
        session = _disc_session(project={"simplified": True})
        assert discover_project_style(session, _DISC_BASE, "METH") == "team-managed"

    def test_company_managed_from_style(self) -> None:
        session = _disc_session(project={"style": "classic"})
        assert discover_project_style(session, _DISC_BASE, "METH") == "company-managed"

    def test_company_managed_from_simplified(self) -> None:
        session = _disc_session(project={"simplified": False})
        assert discover_project_style(session, _DISC_BASE, "METH") == "company-managed"

    def test_unknown_when_project_unavailable(self) -> None:
        session = _disc_session(project="raise")
        assert discover_project_style(session, _DISC_BASE, "METH") == "unknown"


class TestFieldDiscoveryPrefersProjectScoped:
    """AC5 — project-scoped fields win over same-named globals, with a warning."""

    def test_prefers_scoped_and_warns_on_ambiguity(self, caplog: pytest.LogCaptureFixture) -> None:
        fields = [
            {
                "id": "customfield_scoped",
                "name": "Story File",
                "scope": {"type": "PROJECT", "project": {"key": "METH", "id": "1"}},
            },
            {"id": "customfield_global", "name": "Story File"},
            {"id": "customfield_req", "name": "Requirement IDs"},
            {"id": "customfield_est", "name": "Agent Estimate"},
        ]
        # createmeta empty -> resolution falls through to the /field endpoint.
        session = _disc_session(
            createmeta={"fields": {}},
            project={"id": "1"},
            fields=fields,
        )
        with caplog.at_level(logging.WARNING, logger="methodology_framework.jira_discovery"):
            result = discover_custom_fields(session, _DISC_BASE, "METH", None)
        assert result["Story File"] == "customfield_scoped"
        assert "Ambiguous custom field 'Story File'" in caplog.text


def _epic_story(
    slug: str,
    *,
    jira_key: str | None,
    epic_slug: str | None,
    parent: str | None = None,
) -> StoryMeta:
    return StoryMeta(
        slug=slug,
        path=Path(f"/fake/docs/stories/{epic_slug or 'flat'}/{slug}.md"),
        title=slug.replace("-", " ").title(),
        story_type="task",
        labels=["framework"],
        requirements=["REQ-1"],
        depends_on=[],
        parent=parent,
        tasks=[],
        estimate="4h",
        jira_key=jira_key,
        body="body",
        epic_slug=epic_slug,
    )


class TestFeatureBranchEpicLabeling:
    """METH-118 — an FB-shaped epic and its member stories carry ``feature-branch``."""

    def test_create_leg_labels_the_epic(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key=None, feature_branch="true")
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.create_epic.return_value = {"key": "METH-200"}

        actions: list[SyncAction] = []
        sync_epics(epic_index, client, actions, _TEST_SHAPE)

        client.add_label.assert_called_once_with("METH-200", "feature-branch")
        labeled = next(a for a in actions if a.action == "epic_labeled")
        assert labeled.jira_key == "METH-200"
        assert labeled.details["target_branch"] == "fb/billing"

    def test_update_leg_labels_an_already_created_epic(self, tmp_path: Path) -> None:
        """An epic that gains the flag later picks the label up on the next sync."""
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key="METH-200", feature_branch="true")
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.get_issue.return_value = {"fields": {"summary": "Billing"}}

        actions: list[SyncAction] = []
        sync_epics(epic_index, client, actions, _TEST_SHAPE)

        client.add_label.assert_called_once_with("METH-200", "feature-branch")

    def test_dedupe_adopt_leg_labels_the_epic(self, tmp_path: Path) -> None:
        """An epic adopted by JQL lookup is a creation for labeling too — no one-run lag."""
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key=None, feature_branch="true")
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.search_by_story_file_url.return_value = "METH-93"

        actions: list[SyncAction] = []
        sync_epics(
            epic_index,
            client,
            actions,
            _TEST_SHAPE,
            "https://github.com/org/repo",
            tmp_path,
        )

        client.create_epic.assert_not_called()
        client.add_label.assert_called_once_with("METH-93", "feature-branch")
        labeled = next(a for a in actions if a.action == "epic_labeled")
        assert labeled.details["target_branch"] == "fb/billing"

    @pytest.mark.parametrize("flag", [None, "false"])
    def test_default_branch_shaped_epic_is_not_labeled(
        self, tmp_path: Path, flag: str | None
    ) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key="METH-200", feature_branch=flag)
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.get_issue.return_value = {"fields": {"summary": "Billing"}}

        actions: list[SyncAction] = []
        sync_epics(epic_index, client, actions, _TEST_SHAPE)

        client.add_label.assert_not_called()
        assert [a.action for a in actions if a.action == "epic_labeled"] == []

    def test_closed_feature_branch_epic_is_not_labeled(self, tmp_path: Path) -> None:
        """A retired epic gets no writes beyond URL healing, label included."""
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(
            stories_root, "shipped", closed=True, jira_key="METH-200", feature_branch="true"
        )
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False

        actions: list[SyncAction] = []
        sync_epics(epic_index, client, actions, _TEST_SHAPE)

        client.add_label.assert_not_called()

    def _member_story_labels(self, tmp_path: Path, flag: str | None) -> list[str]:
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key="METH-200", feature_branch=flag)
        _write_epic_story(stories_root, "billing", "invoice-pdf", jira_key=None)
        story = load_all_stories(stories_root)["invoice-pdf"]
        fields = build_jira_fields(
            story,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            tmp_path,
            stories_root,
            DEFAULT_PHASE_REGEX,
        )
        labels = fields["labels"]
        assert isinstance(labels, list)
        return labels

    def test_member_story_payload_carries_the_label(self, tmp_path: Path) -> None:
        labels = self._member_story_labels(tmp_path, "true")
        assert "feature-branch" in labels
        # Add-only: the story's own labels are untouched.
        assert "framework" in labels

    @pytest.mark.parametrize("flag", [None, "false"])
    def test_member_story_payload_omits_the_label(self, tmp_path: Path, flag: str | None) -> None:
        assert "feature-branch" not in self._member_story_labels(tmp_path, flag)


class TestSyncEpics:
    """AC6–AC9, AC14, AC17–AC18 — the Epic sync pass."""

    def test_creates_epic_and_writes_back_key(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        marker = _write_epic_marker(stories_root, "billing", jira_key=None)
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.create_epic.return_value = {"key": "METH-200"}

        actions: list[SyncAction] = []
        mapping = sync_epics(epic_index, client, actions, _TEST_SHAPE)

        client.create_epic.assert_called_once_with("Billing", None)
        assert mapping == {"billing": "METH-200"}
        assert [a.action for a in actions] == ["epic_created"]
        assert actions[0].jira_key == "METH-200"
        # Key written back into the marker, which is renamed to <KEY>.md (METH-69).
        renamed = marker.with_name("METH-200.md")
        assert fm.load(str(renamed)).metadata["jira_key"] == "METH-200"

    def test_updates_summary_only_when_changed(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key="METH-200")
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.get_issue.return_value = {"fields": {"summary": "Old Title"}}

        actions: list[SyncAction] = []
        sync_epics(epic_index, client, actions, _TEST_SHAPE)

        client.update_issue.assert_called_once_with("METH-200", {"summary": "Billing"})
        assert [a.action for a in actions] == ["epic_updated"]

    def test_no_update_when_summary_unchanged(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key="METH-200")
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.get_issue.return_value = {"fields": {"summary": "Billing"}}

        actions: list[SyncAction] = []
        sync_epics(epic_index, client, actions, _TEST_SHAPE)

        client.update_issue.assert_not_called()
        assert actions == []

    def test_closed_epic_generates_no_create_or_update(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "shipped", closed=True, jira_key=None)
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False

        actions: list[SyncAction] = []
        mapping = sync_epics(epic_index, client, actions, _TEST_SHAPE)

        client.create_epic.assert_not_called()
        client.update_issue.assert_not_called()
        assert mapping == {}
        assert actions == []

    def test_retired_epic_is_never_transitioned_from_the_repo(self, tmp_path: Path) -> None:
        """METH-71 AC3 — closure flows Jira → repo, never repo → Jira.

        The epic is retired (marker under ``done/``) and its Epic is not yet Done
        in Jira: the sync must still leave the Jira status alone.
        """
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "shipped", closed=True, jira_key="METH-200")
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.get_issue_status.return_value = "In Progress"

        actions: list[SyncAction] = []
        sync_epics(epic_index, client, actions, _TEST_SHAPE)

        client.transition_issue.assert_not_called()
        assert [a.action for a in actions] == []

    def test_a_leftover_status_field_transitions_nothing(self, tmp_path: Path) -> None:
        """METH-71 AC2/AC3 — a stale ``status: closed`` is inert, not a Done signal."""
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(
            stories_root, "billing", deprecated_status="closed", jira_key="METH-200"
        )
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.get_issue.return_value = {"fields": {"summary": "Billing"}}

        actions: list[SyncAction] = []
        mapping = sync_epics(epic_index, client, actions, _TEST_SHAPE)

        client.transition_issue.assert_not_called()
        # Still an open epic by position, so it stays in the parenting map.
        assert mapping == {"billing": "METH-200"}

    def test_create_carries_epic_file_url(self, tmp_path: Path) -> None:
        """METH-56 AC1 — the create payload anchors the Epic to its epic.md URL."""
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key=None)
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.search_by_story_file_url.return_value = None
        client.create_epic.return_value = {"key": "METH-200"}

        sync_epics(
            epic_index,
            client,
            [],
            _TEST_SHAPE,
            "https://github.com/org/repo",
            tmp_path,
        )

        expected_url = "https://github.com/org/repo/blob/main/docs/stories/billing/epic.md"
        client.search_by_story_file_url.assert_called_once_with(expected_url)
        client.create_epic.assert_called_once_with("Billing", expected_url)

    def test_dedupe_hit_adopts_without_create(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """METH-56 AC2 — a URL hit adopts the existing Epic instead of creating one."""
        stories_root = tmp_path / "docs" / "stories"
        marker = _write_epic_marker(stories_root, "billing", jira_key=None)
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.search_by_story_file_url.return_value = "METH-93"

        actions: list[SyncAction] = []
        with caplog.at_level(logging.INFO, logger="methodology_framework.jira_sync"):
            mapping = sync_epics(
                epic_index,
                client,
                actions,
                _TEST_SHAPE,
                "https://github.com/org/repo",
                tmp_path,
            )

        client.create_epic.assert_not_called()
        assert mapping == {"billing": "METH-93"}
        assert [a.action for a in actions] == ["epic_created"]
        assert actions[0].jira_key == "METH-93"
        assert actions[0].details["dedupe"] is True
        assert fm.load(str(marker.with_name("METH-93.md"))).metadata["jira_key"] == "METH-93"
        assert "Dedupe: found existing Epic METH-93" in caplog.text

    def test_existing_key_never_enters_dedupe_guard(self, tmp_path: Path) -> None:
        """METH-56 AC5 — pre-existing Epics with no URL field are still adopted by key."""
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key="METH-200")
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.get_issue.return_value = {"fields": {"summary": "Billing"}}

        mapping = sync_epics(
            epic_index,
            client,
            [],
            _TEST_SHAPE,
            "https://github.com/org/repo",
            tmp_path,
        )

        client.search_by_story_file_url.assert_not_called()
        client.create_epic.assert_not_called()
        assert mapping == {"billing": "METH-200"}

    def test_dedupe_search_failure_degrades_to_create(self, tmp_path: Path) -> None:
        """A failed dedupe search must never fail the sync — fall back to create."""
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key=None)
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.search_by_story_file_url.side_effect = RuntimeError("field not on Epic screen")
        client.create_epic.return_value = {"key": "METH-200"}

        mapping = sync_epics(
            epic_index,
            client,
            [],
            _TEST_SHAPE,
            "https://github.com/org/repo",
            tmp_path,
        )

        assert mapping == {"billing": "METH-200"}

    def test_unmerged_writeback_does_not_duplicate_epic(self, tmp_path: Path) -> None:
        """METH-56 AC3 — incident regression (RepoFactory, 2026-07-30).

        Two consecutive sync runs where the first run's epic.md writeback never
        reaches main (pull-request writeback mode). The second run must adopt the
        first run's Epic rather than minting a new one, and member stories must
        stay parented to it.
        """
        stories_root = tmp_path / "docs" / "stories"
        marker = _write_epic_marker(stories_root, "billing", jira_key=None)
        _write_epic_story(stories_root, "billing", "invoice-emails", jira_key="METH-300")
        original_marker_text = marker.read_text(encoding="utf-8")
        epic_url = "https://github.com/org/repo/blob/main/docs/stories/billing/epic.md"

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.search_by_story_file_url.return_value = None
        client.create_epic.return_value = {"key": "METH-85"}

        first = sync_epics(
            discover_epics(stories_root),
            client,
            [],
            _TEST_SHAPE,
            "https://github.com/org/repo",
            tmp_path,
        )
        assert first == {"billing": "METH-85"}

        # The writeback PR has not merged: main's epic.md still has a null key
        # (and is still named epic.md — the marker rename rode the same PR),
        # while Jira now carries the Epic with its epic-file URL.
        marker.with_name("METH-85.md").unlink()
        marker.write_text(original_marker_text, encoding="utf-8")
        client.create_epic.reset_mock()
        client.search_by_story_file_url.return_value = "METH-85"

        second = sync_epics(
            discover_epics(stories_root),
            client,
            [],
            _TEST_SHAPE,
            "https://github.com/org/repo",
            tmp_path,
        )

        client.create_epic.assert_not_called()
        client.search_by_story_file_url.assert_called_with(epic_url)
        # The parent key member stories converge to is unchanged across runs.
        assert second == first == {"billing": "METH-85"}
        assert fm.load(str(marker.with_name("METH-85.md"))).metadata["jira_key"] == "METH-85"

    def test_dry_run_prints_actions_without_network(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        marker = _write_epic_marker(stories_root, "billing", jira_key=None)
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = True

        actions: list[SyncAction] = []
        mapping = sync_epics(epic_index, client, actions, _TEST_SHAPE)

        client.create_epic.assert_not_called()
        client.update_issue.assert_not_called()
        assert [a.action for a in actions] == ["epic_created"]
        assert mapping == {"billing": "DRY-RUN-EPIC-billing"}
        # Dry-run must not touch epic.md.
        assert fm.load(str(marker)).metadata["jira_key"] is None


class TestEpicDedupeLookupOrder:
    """METH-70 — the dedupe guard resolves key-first, then current URL, then variants."""

    _REPO = "https://github.com/org/repo"

    def test_frontmatter_key_adopts_without_url_search(self, tmp_path: Path) -> None:
        """Leg 1 — a keyed marker resolves by direct GET, never by JQL."""
        stories_root = tmp_path / "docs" / "stories"
        marker = _write_epic_marker(stories_root, "billing", jira_key="METH-200")
        epic = discover_epics(stories_root)[marker.parent]

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.get_issue.return_value = {"key": "METH-200", "fields": {}}

        found = _find_existing_epic(
            epic,
            client,
            _TEST_SHAPE,
            f"{self._REPO}/blob/main/docs/stories/billing/epic.md",
        )

        assert found == "METH-200"
        client.get_issue.assert_called_once_with("METH-200")
        client.search_by_story_file_url.assert_not_called()

    def test_unreadable_key_falls_back_to_url_search(self, tmp_path: Path) -> None:
        """A key that does not resolve must degrade to the URL legs, not hard-fail."""
        stories_root = tmp_path / "docs" / "stories"
        marker = _write_epic_marker(stories_root, "billing", jira_key="METH-200")
        epic = discover_epics(stories_root)[marker.parent]
        url = f"{self._REPO}/blob/main/docs/stories/billing/epic.md"

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.get_issue.side_effect = RuntimeError("404 issue does not exist")
        client.search_by_story_file_url.return_value = "METH-93"

        assert _find_existing_epic(epic, client, _TEST_SHAPE, url) == "METH-93"
        assert client.search_by_story_file_url.call_args_list[0].args == (url,)

    def test_current_url_is_searched_before_variants(self, tmp_path: Path) -> None:
        """Leg 2 stays today's behavior — a current-URL hit needs no variant search."""
        stories_root = tmp_path / "docs" / "stories"
        marker = _write_epic_marker(stories_root, "billing", jira_key=None)
        epic = discover_epics(stories_root)[marker.parent]
        url = f"{self._REPO}/blob/main/docs/stories/billing/epic.md"

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.search_by_story_file_url.return_value = "METH-93"

        assert _find_existing_epic(epic, client, _TEST_SHAPE, url) == "METH-93"
        client.search_by_story_file_url.assert_called_once_with(url)
        client.get_issue.assert_not_called()

    def test_swapped_filename_variant_adopts_instead_of_creating(self, tmp_path: Path) -> None:
        """REPOF-85/90/91/92 shape — Jira points at the pre-rename ``epic.md`` URL.

        The marker has been renamed to ``<KEY>.md`` on disk while its frontmatter
        key is null (the keyed writeback never reached ``main``), so the current
        URL misses and the swapped-filename variant must hit.
        """
        stories_root = tmp_path / "docs" / "stories"
        marker_dir = stories_root / "billing"
        marker_dir.mkdir(parents=True)
        (marker_dir / "METH-85.md").write_text(
            "---\ntitle: Billing\nstatus: open\njira_key: null\n---\n\n# Billing\n",
            encoding="utf-8",
        )
        epic_index = discover_epics(stories_root)
        prior_url = f"{self._REPO}/blob/main/docs/stories/billing/epic.md"

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.search_by_story_file_url.side_effect = lambda url: (
            "METH-85" if url == prior_url else None
        )

        actions: list[SyncAction] = []
        mapping = sync_epics(epic_index, client, actions, _TEST_SHAPE, self._REPO, tmp_path)

        client.create_epic.assert_not_called()
        assert mapping == {"billing": "METH-85"}
        assert actions[0].details["dedupe"] is True
        assert fm.load(str(marker_dir / "METH-85.md")).metadata["jira_key"] == "METH-85"

    def test_stripped_done_variant_resolves_the_pre_move_url(self, tmp_path: Path) -> None:
        """Same shape via the other path change — the epic directory moved under ``done/``.

        A retired epic takes no CREATE/UPDATE at all (it is closed by position),
        so the lookup legs are exercised directly: the pre-move URL must still
        resolve rather than reading as a fresh epic.
        """
        stories_root = tmp_path / "docs" / "stories"
        marker = _write_epic_marker(stories_root, "billing", closed=True, title="Billing")
        epic = discover_epics(stories_root)[marker.parent]
        prior_url = f"{self._REPO}/blob/main/docs/stories/billing/epic.md"
        current_url = f"{self._REPO}/blob/main/docs/stories/done/billing/epic.md"

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.search_by_story_file_url.side_effect = lambda url: (
            "METH-85" if url == prior_url else None
        )

        assert _find_existing_epic(epic, client, _TEST_SHAPE, current_url) == "METH-85"
        searched = [c.args[0] for c in client.search_by_story_file_url.call_args_list]
        assert searched[0] == current_url
        assert searched[-1] == prior_url

    def test_renamed_and_moved_marker_adopts(self, tmp_path: Path) -> None:
        """Both path changes at once still resolve — the variants compose."""
        stories_root = tmp_path / "docs" / "stories"
        marker_dir = stories_root / "done" / "billing"
        marker_dir.mkdir(parents=True)
        (marker_dir / "METH-85.md").write_text(
            "---\ntitle: Billing\nstatus: open\njira_key: null\n---\n\n# Billing\n",
            encoding="utf-8",
        )
        epic = discover_epics(stories_root)[marker_dir]
        prior_url = f"{self._REPO}/blob/main/docs/stories/billing/epic.md"

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.search_by_story_file_url.side_effect = lambda url: (
            "METH-85" if url == prior_url else None
        )

        current_url = f"{self._REPO}/blob/main/docs/stories/done/billing/METH-85.md"
        assert _find_existing_epic(epic, client, _TEST_SHAPE, current_url) == "METH-85"
        searched = [c.args[0] for c in client.search_by_story_file_url.call_args_list]
        assert searched[0] == current_url
        assert searched[-1] == prior_url

    def test_no_hit_on_any_variant_still_creates(self, tmp_path: Path) -> None:
        """No hit means create — the variants must not suppress the create path."""
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key=None)
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.search_by_story_file_url.return_value = None
        client.create_epic.return_value = {"key": "METH-200"}

        mapping = sync_epics(epic_index, client, [], _TEST_SHAPE, self._REPO, tmp_path)

        client.create_epic.assert_called_once()
        assert mapping == {"billing": "METH-200"}


class TestEpicMarkerRenameOnWriteback:
    """METH-69 — a synced epic's marker is renamed to ``<KEY>.md``."""

    @staticmethod
    def _git_repo(tmp_path: Path) -> Path:
        subprocess.run(["git", "init", "-q"], cwd=str(tmp_path), check=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.com"], cwd=str(tmp_path), check=True
        )
        subprocess.run(["git", "config", "user.name", "Test"], cwd=str(tmp_path), check=True)
        return tmp_path

    def test_created_epic_renames_marker_and_keeps_frontmatter(self, tmp_path: Path) -> None:
        repo = self._git_repo(tmp_path)
        stories_root = repo / "docs" / "stories"
        marker = _write_epic_marker(stories_root, "billing", jira_key=None)
        subprocess.run(["git", "add", "-A"], cwd=str(repo), check=True)
        subprocess.run(["git", "commit", "-qm", "seed"], cwd=str(repo), check=True)
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.search_by_story_file_url.return_value = None
        client.create_epic.return_value = {"key": "METH-200"}
        client.get_issue.return_value = {"fields": {_TEST_SHAPE.cf_story_file: None}}

        actions: list[SyncAction] = []
        sync_epics(
            epic_index,
            client,
            actions,
            _TEST_SHAPE,
            "https://github.com/org/repo",
            repo,
        )

        renamed = marker.with_name("METH-200.md")
        assert not marker.exists()
        assert renamed.exists()
        # Frontmatter stays authoritative — the filename mirrors it.
        assert fm.load(str(renamed)).metadata["jira_key"] == "METH-200"
        # The URL heal waits for the next run: repointing the field at a path
        # that exists only in the working tree would blind the dedupe guard if
        # the writeback PR never merged (METH-56 AC3).
        client.update_issue.assert_not_called()
        # Staged as a git rename, so both writeback modes see a rename.
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=str(repo),
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        assert "docs/stories/billing/epic.md -> docs/stories/billing/METH-200.md" in status
        assert "epic_story_file_healed" not in [a.action for a in actions]

    def test_existing_key_on_epic_md_is_renamed(self, tmp_path: Path) -> None:
        repo = self._git_repo(tmp_path)
        stories_root = repo / "docs" / "stories"
        marker = _write_epic_marker(stories_root, "billing", jira_key="METH-200")
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.get_issue.return_value = {
            "fields": {
                "summary": "Billing",
                _TEST_SHAPE.cf_story_file: (
                    "https://github.com/org/repo/blob/main/docs/stories/billing/epic.md"
                ),
            }
        }

        sync_epics(
            epic_index,
            client,
            [],
            _TEST_SHAPE,
            "https://github.com/org/repo",
            repo,
        )

        assert not marker.exists()
        assert marker.with_name("METH-200.md").exists()
        client.update_issue.assert_called_once_with(
            "METH-200",
            {
                _TEST_SHAPE.cf_story_file: (
                    "https://github.com/org/repo/blob/main/docs/stories/billing/METH-200.md"
                )
            },
        )

    def test_keyed_marker_is_left_alone_and_url_not_rewritten(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        marker_dir = stories_root / "billing"
        marker_dir.mkdir(parents=True)
        marker = marker_dir / "METH-200.md"
        marker.write_text(
            "---\ntitle: Billing\nstatus: open\njira_key: METH-200\n---\n\n# Billing\n",
            encoding="utf-8",
        )
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.get_issue.return_value = {
            "fields": {
                "summary": "Billing",
                _TEST_SHAPE.cf_story_file: (
                    "https://github.com/org/repo/blob/main/docs/stories/billing/METH-200.md"
                ),
            }
        }

        sync_epics(
            epic_index,
            client,
            [],
            _TEST_SHAPE,
            "https://github.com/org/repo",
            tmp_path,
        )

        assert marker.exists()
        client.update_issue.assert_not_called()

    def test_closed_epic_moved_to_done_heals_its_url(self, tmp_path: Path) -> None:
        """An epic directory moved under ``done/`` gets its Story File link healed."""
        stories_root = tmp_path / "docs" / "stories"
        marker_dir = stories_root / "done" / "billing"
        marker_dir.mkdir(parents=True)
        (marker_dir / "METH-200.md").write_text(
            "---\ntitle: Billing\nstatus: closed\njira_key: METH-200\n---\n\n# Billing\n",
            encoding="utf-8",
        )
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.get_issue_status.return_value = _TEST_SHAPE.status_done
        client.get_issue.return_value = {
            "fields": {
                _TEST_SHAPE.cf_story_file: (
                    "https://github.com/org/repo/blob/main/docs/stories/billing/METH-200.md"
                )
            }
        }

        actions: list[SyncAction] = []
        sync_epics(
            epic_index,
            client,
            actions,
            _TEST_SHAPE,
            "https://github.com/org/repo",
            tmp_path,
        )

        client.update_issue.assert_called_once_with(
            "METH-200",
            {
                _TEST_SHAPE.cf_story_file: (
                    "https://github.com/org/repo/blob/main/docs/stories/done/billing/METH-200.md"
                )
            },
        )
        assert "epic_story_file_healed" in [a.action for a in actions]

    def test_one_run_heal_defer_survives_the_dedupe_hardening(self, tmp_path: Path) -> None:
        """METH-70 pin — the created-then-healed two-run sequence is unchanged.

        Run 1 renames the marker and defers the heal; run 2 (writeback merged)
        performs it. The key-first and prior-URL legs must not pull the heal
        forward or suppress it.
        """
        repo = self._git_repo(tmp_path)
        stories_root = repo / "docs" / "stories"
        marker = _write_epic_marker(stories_root, "billing", jira_key=None)
        subprocess.run(["git", "add", "-A"], cwd=str(repo), check=True)
        subprocess.run(["git", "commit", "-qm", "seed"], cwd=str(repo), check=True)
        epic_url = "https://github.com/org/repo/blob/main/docs/stories/billing/epic.md"

        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.search_by_story_file_url.return_value = None
        client.create_epic.return_value = {"key": "METH-200"}
        client.get_issue.return_value = {"fields": {_TEST_SHAPE.cf_story_file: epic_url}}

        first: list[SyncAction] = []
        sync_epics(
            discover_epics(stories_root),
            client,
            first,
            _TEST_SHAPE,
            "https://github.com/org/repo",
            repo,
        )

        client.update_issue.assert_not_called()
        assert "epic_story_file_healed" not in [a.action for a in first]

        second: list[SyncAction] = []
        sync_epics(
            discover_epics(stories_root),
            client,
            second,
            _TEST_SHAPE,
            "https://github.com/org/repo",
            repo,
        )

        client.create_epic.assert_called_once()
        healed_url = epic_url.replace("epic.md", "METH-200.md")
        assert ("METH-200", {_TEST_SHAPE.cf_story_file: healed_url}) in [
            c.args for c in client.update_issue.call_args_list
        ]
        assert "epic_story_file_healed" in [a.action for a in second]
        assert fm.load(str(marker.with_name("METH-200.md"))).metadata["jira_key"] == "METH-200"

    def test_dry_run_never_renames(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        marker = _write_epic_marker(stories_root, "billing", jira_key=None)
        epic_index = discover_epics(stories_root)

        client = MagicMock(spec=JiraClient)
        client.dry_run = True

        sync_epics(
            epic_index,
            client,
            [],
            _TEST_SHAPE,
            "https://github.com/org/repo",
            tmp_path,
        )

        assert marker.exists()
        assert not marker.with_name("DRY-RUN-EPIC-billing.md").exists()


class TestMovedStoryHealsStoryFileUrl:
    """METH-69 — a story moved between tiers UPDATEs with a rewritten URL."""

    def _story(self, rel_path: str) -> StoryMeta:
        return StoryMeta(
            slug="tier-move",
            path=Path("/fake") / rel_path,
            title="Tier Move",
            story_type="task",
            labels=[],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-1",
            body="body",
        )

    def test_move_updates_and_rewrites_url(self) -> None:
        story = self._story("docs/stories/done/stories/tier-move.md")
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.shape = _TEST_SHAPE
        client.get_issue_links.return_value = []

        actions: list[SyncAction] = []
        key = sync_story(
            story,
            {"tier-move": story},
            client,
            actions,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
        )

        assert key == "SCRUM-1"
        client.create_issue.assert_not_called()
        client.search_by_story_file_url.assert_not_called()
        assert [a.action for a in actions if a.action in ("create", "update")] == ["update"]
        sent_fields = client.update_issue.call_args[0][1]
        assert sent_fields[_TEST_SHAPE.cf_story_file] == (
            f"{_TEST_REPO_URL}/blob/main/docs/stories/done/stories/tier-move.md"
        )


class TestStoryEpicParent:
    """AC10–AC13, AC16 — issue-level story parenting to the epic's Epic key."""

    def _client(self) -> MagicMock:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.shape = _TEST_SHAPE
        client.search_by_story_file_url.return_value = None
        client.create_issue.return_value = {"key": "METH-300"}
        client.get_existing_links.return_value = []
        return client

    def test_create_sets_epic_parent_as_story_not_subtask(self) -> None:
        story = _epic_story("open-feature", jira_key=None, epic_slug="billing")
        client = self._client()
        actions: list[SyncAction] = []

        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            key = sync_story(
                story,
                {"open-feature": story},
                client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
                epic_key_by_slug={"billing": "METH-200"},
            )

        assert key == "METH-300"
        sent_fields = client.create_issue.call_args.args[0]
        assert sent_fields["parent"] == {"key": "METH-200"}
        # Epic parenting must never route through the Subtask issue type.
        assert sent_fields["issuetype"]["id"] == _TEST_SHAPE.issue_type_story
        assert any(
            a.action == "parent_set" and a.details == {"parent": "METH-200"} for a in actions
        )

    def test_update_converges_parent(self) -> None:
        story = _epic_story("open-feature", jira_key="METH-50", epic_slug="billing")
        client = self._client()
        actions: list[SyncAction] = []

        run_sync_passes(
            [story],
            {},
            client,
            actions,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
            epic_key_by_slug={"billing": "METH-200"},
        )

        client.set_issue_parent.assert_called_once_with("METH-50", "METH-200")
        assert any(a.action == "parent_set" for a in actions)

    def test_reparent_on_move_between_epics(self) -> None:
        # Story now lives under 'payments' — its parent must converge to that Epic.
        story = _epic_story("open-feature", jira_key="METH-50", epic_slug="payments")
        client = self._client()
        actions: list[SyncAction] = []

        run_sync_passes(
            [story],
            {},
            client,
            actions,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
            epic_key_by_slug={"billing": "METH-200", "payments": "METH-201"},
        )

        client.set_issue_parent.assert_called_once_with("METH-50", "METH-201")

    def test_subtask_story_never_gets_epic_parent(self) -> None:
        # Regression: a frontmatter-parent (Subtask) story inside an epic dir
        # keeps its Subtask parent and never routes through the Epic path.
        parent_story = _epic_story("parent-story", jira_key="METH-10", epic_slug="billing")
        child = _epic_story(
            "child-story", jira_key=None, epic_slug="billing", parent="parent-story"
        )
        client = self._client()
        actions: list[SyncAction] = []
        all_stories = {"parent-story": parent_story, "child-story": child}

        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            sync_story(
                child,
                all_stories,
                client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
                epic_key_by_slug={"billing": "METH-200"},
            )

        sent_fields = client.create_issue.call_args.args[0]
        assert sent_fields["issuetype"]["id"] == _TEST_SHAPE.issue_type_subtask
        assert sent_fields["parent"] == {"key": "METH-10"}
        client.set_issue_parent.assert_not_called()
        assert not any(a.action == "parent_set" for a in actions)

    def test_flat_story_syncs_without_parent(self) -> None:
        story = _epic_story("flat-feature", jira_key=None, epic_slug=None)
        client = self._client()
        actions: list[SyncAction] = []

        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            sync_story(
                story,
                {"flat-feature": story},
                client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
                epic_key_by_slug={"billing": "METH-200"},
            )

        sent_fields = client.create_issue.call_args.args[0]
        assert "parent" not in sent_fields
        client.set_issue_parent.assert_not_called()
        assert not any(a.action == "parent_set" for a in actions)


class TestCreateTimeResurrectionGuard:
    """METH-108 — a done-tier twin carrying a key blocks the create.

    Four duplicate mints (METH-85, the RWY-27 near-miss, METH-104, METH-107) had
    four different causes and one effect: a stale null-keyed copy of an
    already-executed story back in the active tier, and the next run minting a
    second ticket for it. These fixtures reproduce that effect shape.
    """

    def _client(self) -> MagicMock:
        client = _make_reconcile_client({}, [])
        client._get.return_value = {"comments": [], "total": 0}
        return client

    def test_done_twin_with_key_blocks_create_and_fails_run(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_reconcile_story(
            stories_root,
            "helm-chart",
            jira_key="CTWR-28",
            subdir=f"{DONE_TIER}/stories",
            post_exec=POPULATED_POST_EXEC,
        )
        _write_reconcile_story(stories_root, "helm-chart", jira_key=None, subdir="stories")
        client = self._client()

        with caplog.at_level(logging.ERROR):
            result, actions = _run_reconcile_main(
                ["--project-key", "CTWR", "--all"],
                tmp_path,
                client,
                monkeypatch,
            )

        assert result == 1
        client.create_issue.assert_not_called()
        assert _find_actions(actions, "create") == []
        assert "docs/stories/stories/helm-chart.md" in caplog.text
        assert f"docs/stories/{DONE_TIER}/stories/helm-chart.md" in caplog.text
        assert "CTWR-28" in caplog.text

    def test_keyed_outline_twin_does_not_block_finished_story(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        stories_root = tmp_path / "docs" / "stories"
        outline = _write_reconcile_story(
            stories_root, "helm-chart", jira_key="CTWR-28", subdir=f"{DONE_TIER}/stories"
        )
        outline.write_text(
            outline.read_text(encoding="utf-8").replace(
                "---\n", "---\nauthoring_stage: outline\n", 1
            ),
            encoding="utf-8",
        )
        finished = _write_reconcile_story(
            stories_root, "helm-chart", jira_key=None, subdir="stories"
        )
        client = self._client()

        result, _ = _run_reconcile_main(
            ["--project-key", "CTWR", "--all"], tmp_path, client, monkeypatch
        )

        assert result == 1
        client.create_issue.assert_called_once()
        assert parse_story_file(finished).jira_key == "CTWR-NEW"
        assert parse_story_file(outline).jira_key == "CTWR-28"

    def test_every_blocked_resurrection_listed_after_other_work_completes(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        stories_root = tmp_path / "docs" / "stories"
        for slug, key in (("helm-chart", "CTWR-28"), ("db-runner", "CTWR-29")):
            _write_reconcile_story(
                stories_root,
                slug,
                jira_key=key,
                subdir=f"{DONE_TIER}/stories",
                post_exec=POPULATED_POST_EXEC,
            )
            _write_reconcile_story(stories_root, slug, jira_key=None, subdir="stories")
        _write_reconcile_story(stories_root, "live-story", jira_key="CTWR-40", subdir="stories")
        client = self._client()

        with caplog.at_level(logging.ERROR):
            result, actions = _run_reconcile_main(
                ["--project-key", "CTWR", "--all"],
                tmp_path,
                client,
                monkeypatch,
            )

        assert result == 1
        client.create_issue.assert_not_called()
        # The run's other work still ran: the live story was updated before the
        # guard failed the run (the divergence-guard exit-sequencing pattern).
        assert "CTWR-40" in {a.jira_key for a in _find_actions(actions, "update")}
        assert "docs/stories/stories/helm-chart.md" in caplog.text
        assert "docs/stories/stories/db-runner.md" in caplog.text
        assert "CTWR-28" in caplog.text
        assert "CTWR-29" in caplog.text

    def test_blocked_story_is_not_also_reported_as_a_missing_create(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """The refusal reports once — not a second time under mode=all accounting."""
        stories_root = tmp_path / "docs" / "stories"
        _write_reconcile_story(
            stories_root,
            "helm-chart",
            jira_key="CTWR-28",
            subdir=f"{DONE_TIER}/stories",
            post_exec=POPULATED_POST_EXEC,
        )
        _write_reconcile_story(stories_root, "helm-chart", jira_key=None, subdir="stories")
        client = self._client()

        with caplog.at_level(logging.ERROR):
            result, _ = _run_reconcile_main(
                ["--project-key", "CTWR", "--all"],
                tmp_path,
                client,
                monkeypatch,
            )

        assert result == 1
        assert "and no ticket created" not in caplog.text

    def test_active_story_with_no_done_twin_still_creates(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_reconcile_story(stories_root, "brand-new", jira_key=None, subdir="stories")
        client = self._client()

        result, actions = _run_reconcile_main(
            ["--project-key", "CTWR", "--all"],
            tmp_path,
            client,
            monkeypatch,
        )

        assert result == 0
        client.create_issue.assert_called_once()
        assert [a.slug for a in _find_actions(actions, "create")] == ["brand-new"]

    def test_unkeyed_done_twin_does_not_block_create(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A never-synced legacy done story proves no identity, so it cannot block."""
        stories_root = tmp_path / "docs" / "stories"
        _write_reconcile_story(
            stories_root,
            "legacy-story",
            jira_key=None,
            subdir=f"{DONE_TIER}/stories",
            post_exec=POPULATED_POST_EXEC,
        )
        _write_reconcile_story(stories_root, "legacy-story", jira_key=None, subdir="stories")
        client = self._client()

        result, actions = _run_reconcile_main(
            ["--project-key", "CTWR", "--all"],
            tmp_path,
            client,
            monkeypatch,
        )

        assert client.create_issue.called
        assert "legacy-story" in [a.slug for a in _find_actions(actions, "create")]
        assert result == 0

    def test_canceled_predecessor_with_reused_slug_still_creates(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """An ``_``-canceled predecessor is not a done twin — re-filing still mints."""
        stories_root = tmp_path / "docs" / "stories"
        canceled = _write_reconcile_story(
            stories_root,
            "retry-me",
            jira_key="CTWR-50",
            subdir="stories",
        )
        canceled.rename(canceled.with_name("_retry-me.md"))
        _write_reconcile_story(stories_root, "retry-me", jira_key=None, subdir="stories")
        client = self._client()

        result, actions = _run_reconcile_main(
            ["--project-key", "CTWR", "--all"],
            tmp_path,
            client,
            monkeypatch,
        )

        assert result == 0
        assert [a.slug for a in _find_actions(actions, "create")] == ["retry-me"]


class TestDuplicateFrontmatterKeyRejection:
    """METH-108 — the RWY-27 cause class: hand-unioned conflict markers.

    A merge resolution that keeps both sides of the frontmatter yields a
    duplicated top-level key; PyYAML's last-wins read then silently nulls a
    live ``jira_key``. Parsing must report it instead.
    """

    DUPLICATED_KEY_STORY = textwrap.dedent("""\
        ---
        title: Conflict unioned story
        type: task
        labels: [phase2]
        requirements: [REQ-1]
        depends_on: []
        parent: null
        tasks: []
        estimate: 4h
        jira_key: CTWR-28
        jira_key: null
        ---

        # Conflict unioned story
    """)

    def test_parse_story_file_rejects_duplicated_top_level_key(self, tmp_path: Path) -> None:
        path = _write_story(tmp_path, "conflict-unioned.md", self.DUPLICATED_KEY_STORY)

        with pytest.raises(ValueError, match="jira_key"):
            parse_story_file(path)

    def test_duplicate_key_story_is_reported_not_read(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        stories_root = tmp_path / "docs" / "stories" / "stories"
        stories_root.mkdir(parents=True, exist_ok=True)
        (stories_root / "conflict-unioned.md").write_text(
            self.DUPLICATED_KEY_STORY, encoding="utf-8"
        )
        client = self._client() if hasattr(self, "_client") else _make_reconcile_client({}, [])
        client.dry_run = False
        client._get.return_value = {"comments": [], "total": 0}

        with caplog.at_level(logging.WARNING):
            result, _ = _run_reconcile_main(
                ["--project-key", "CTWR", "--all"],
                tmp_path,
                client,
                monkeypatch,
            )

        assert result == 1
        client.create_issue.assert_not_called()
        client.update_issue.assert_not_called()
        assert "conflict-unioned.md" in caplog.text


class TestOversizeDescription:
    """METH-129 — a body over Jira's description limit truncates with a pointer.

    The Jira description is a projection of the canonical story file, so an
    oversize body is cut at a paragraph boundary and pointed back at the file
    rather than rejected by Jira with a 400 that used to abort the whole run.
    """

    _URL_TAIL = "docs/stories/stories/oversize.md"

    _STORY_URL = f"{_TEST_REPO_URL}/blob/main/{_URL_TAIL}"

    def _story(self, body: str) -> StoryMeta:
        # The prose sits under ``## Context`` so the human-sections projection
        # keeps it; a single newline keeps the heading off a paragraph boundary.
        return StoryMeta(
            slug="oversize",
            path=Path(f"/fake/{self._URL_TAIL}"),
            title="Oversize Story",
            story_type="task",
            labels=["framework"],
            requirements=[],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="SCRUM-1",
            body=f"## Context\n{body}",
        )

    def _projected(self, body: str) -> str:
        return project_description(self._story(body).body, self._STORY_URL)

    def _fields(self, body: str) -> dict[str, Any]:
        return build_jira_fields(
            self._story(body),
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
        )

    @staticmethod
    def _adf_text(description: dict[str, Any]) -> str:
        return "\n\n".join(
            node["text"]
            for block in description["content"]
            for node in block["content"]
            if node["type"] == "text"
        )

    @staticmethod
    def _paragraph_body(length: int) -> str:
        """Paragraphs of ordinary prose, at least *length* characters long."""
        paragraph = ("lorem ipsum dolor sit amet " * 8).strip()
        blocks: list[str] = []
        total = 0
        while total < length:
            blocks.append(paragraph)
            total += len(paragraph) + 2
        body = "\n\n".join(blocks)
        return body + "x" * max(0, length - len(body))

    def test_oversize_body_is_truncated_with_the_story_file_pointer(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        body = self._paragraph_body(JIRA_DESCRIPTION_LIMIT + 5_000)
        projected = self._projected(body)
        assert len(projected) > JIRA_DESCRIPTION_LIMIT

        with caplog.at_level(logging.WARNING, logger="methodology_framework.jira_fields"):
            fields = self._fields(body)

        text = self._adf_text(fields["description"])
        assert len(text) <= JIRA_DESCRIPTION_LIMIT
        assert text.rstrip().endswith(f"{_TEST_REPO_URL}/blob/main/{self._URL_TAIL}*")
        assert "Description truncated by the Flywheel sync" in text
        assert text.count("```") % 2 == 0
        warning = next(
            r.getMessage() for r in caplog.records if "description limit" in r.getMessage()
        )
        assert "oversize" in warning
        assert str(len(projected) - JIRA_DESCRIPTION_LIMIT) in warning
        assert "(paragraph cut)" in warning
        assert "cut cut" not in warning

    def test_body_at_the_limit_is_untouched_and_silent(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        overhead = len(self._projected("x")) - 1
        size = JIRA_DESCRIPTION_LIMIT - overhead
        filler = self._paragraph_body(JIRA_DESCRIPTION_LIMIT)[:size].rstrip()
        body = filler + "x" * (size - len(filler))
        assert len(self._projected(body)) == JIRA_DESCRIPTION_LIMIT

        with caplog.at_level(logging.WARNING, logger="methodology_framework.jira_fields"):
            fields = self._fields(body)

        text = self._adf_text(fields["description"])
        assert "Description truncated" not in text
        assert [r for r in caplog.records if "description limit" in r.getMessage()] == []

    def test_fit_description_returns_the_body_unchanged_under_the_limit(self) -> None:
        body = "short body"
        assert fit_description(body, "https://example.test/story.md") == (body, None)

    def test_single_unbroken_paragraph_hard_cuts(self, caplog: pytest.LogCaptureFixture) -> None:
        body = "x" * (JIRA_DESCRIPTION_LIMIT + 5_000)

        with caplog.at_level(logging.WARNING, logger="methodology_framework.jira_fields"):
            fields = self._fields(body)

        text = self._adf_text(fields["description"])
        assert len(text) <= JIRA_DESCRIPTION_LIMIT
        assert text.rstrip().endswith(f"{_TEST_REPO_URL}/blob/main/{self._URL_TAIL}*")
        warning = next(
            r.getMessage() for r in caplog.records if "description limit" in r.getMessage()
        )
        assert "(hard cut)" in warning
        assert "cut cut" not in warning

    def test_boundaries_inside_one_spanning_fence_hard_cut(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        # Every `\n\n` in the budget sits inside a single fenced block that
        # spans the cutoff, so no candidate boundary is balanced.
        body = "```\n" + ("code line\n\ncode line\n" * 3_000)
        assert len(body) > JIRA_DESCRIPTION_LIMIT

        with caplog.at_level(logging.WARNING, logger="methodology_framework.jira_fields"):
            truncated, how = fit_description(body, "https://example.test/story.md")

        assert how == "hard"
        assert len(truncated) <= JIRA_DESCRIPTION_LIMIT
        assert truncated.rstrip().endswith("https://example.test/story.md*")

    def test_walks_back_from_a_fenced_boundary_to_the_previous_one(self) -> None:
        # The last in-budget boundary falls inside a fence; an earlier one does
        # not, so the cut lands on the earlier boundary (not the hard fallback).
        prose = self._paragraph_body(JIRA_DESCRIPTION_LIMIT - 4_000)
        fence = "```\n" + ("code line\n\n" * 600) + "```"
        body = f"{prose}\n\n{fence}\n\n{self._paragraph_body(5_000)}"
        assert len(body) > JIRA_DESCRIPTION_LIMIT

        truncated, how = fit_description(body, "https://example.test/story.md")

        assert how == "paragraph"
        assert len(truncated) <= JIRA_DESCRIPTION_LIMIT
        assert truncated.count("```") % 2 == 0
        assert truncated.rstrip().endswith("https://example.test/story.md*")
        assert truncated.startswith(prose[:100])

    def test_truncation_emits_a_ci_warning_annotation(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        self._fields(self._paragraph_body(JIRA_DESCRIPTION_LIMIT + 5_000))

        stderr = capsys.readouterr().err
        assert "::warning::" in stderr
        assert "description limit" in stderr


class TestDescriptionShortForm:
    """METH-161 — the Jira description is the seven human sections plus a file link.

    Fixtures are the shipped story template filled minimally, so the template is
    the producer: a template edit moves these tests with it.
    """

    _TEMPLATE = Path(__file__).resolve().parents[1] / "methodology" / "templates" / "story.md"
    _HUMAN = (
        "## Context",
        "## Goal",
        "## Acceptance criteria",
        "## Files",
        "## Validation",
        "## Out of scope",
        "## Dependencies",
    )
    _AGENT = ("## Execution recipe", "## Scoping notes (pre-execution)", "## Post-execution notes")
    _URL_TAIL = "docs/stories/stories/short-form.md"
    _FOOTER_PREFIX = "Full story — execution recipe, scoping notes, post-execution notes: "

    @classmethod
    def _body(cls, extra: str = "") -> str:
        text = cls._TEMPLATE.read_text(encoding="utf-8")
        content = text.split("---\n", 2)[2]
        content = content.replace("<One-line title — same as frontmatter>", "Short Form Story")
        content = content.replace("<REQ-...>, <REQ-...>", "REQ-METH-1")
        return render_body(content + extra)

    @staticmethod
    def _headings(text: str) -> list[str]:
        return [line for line in text.splitlines() if line.startswith("## ")]

    def _fields(self, body: str) -> dict[str, Any]:
        story = StoryMeta(
            slug="short-form",
            path=Path(f"/fake/{self._URL_TAIL}"),
            title="Short Form Story",
            story_type="task",
            labels=["framework"],
            requirements=["REQ-METH-1"],
            depends_on=[],
            parent=None,
            tasks=[],
            estimate="4h",
            jira_key="METH-1",
            body=body,
        )
        return build_jira_fields(
            story,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
        )

    def test_human_sections_keeps_seven_sections_in_order(self) -> None:
        body = self._body()
        assert all(heading in self._headings(body) for heading in self._AGENT)

        selected = human_sections(body)

        assert self._headings(selected) == list(self._HUMAN)
        assert selected.startswith("# Short Form Story\n\n**Requirement(s):** REQ-METH-1")
        assert "- [ ] <testable, **concrete** bullet" in render_body(selected)

    def test_human_sections_omits_appendix(self) -> None:
        body = self._body("\n\n## Appendix A\n\nAppendix prose the ticket reader never needs.\n")

        selected = human_sections(body)

        assert "## Appendix A" not in selected
        assert "Appendix prose" not in selected
        assert self._headings(selected) == list(self._HUMAN)

    def test_human_sections_omits_a_missing_section_without_placeholder(self) -> None:
        body = "# T\n\n## Context\n\nc\n\n## Execution recipe\n\nr\n\n## Dependencies\n\nd"

        assert human_sections(body) == "# T\n\n## Context\n\nc\n\n## Dependencies\n\nd"

    def test_human_sections_ignores_headings_inside_fences(self) -> None:
        body = (
            "# T\n\n## Context\n\n```markdown\n## Validation\n## Execution recipe\n```\n\n"
            "## Execution recipe\n\nrecipe text"
        )

        selected = human_sections(body)

        assert "## Execution recipe\n```" in selected
        assert "recipe text" not in selected

    def test_description_footer_carries_story_file_url(self) -> None:
        fields = self._fields(self._body())
        text = TestOversizeDescription._adf_text(fields["description"])
        url = fields[_TEST_SHAPE.cf_story_file]

        assert url == f"{_TEST_REPO_URL}/blob/main/{self._URL_TAIL}"
        assert fields["description"]["content"][-1]["content"][0]["text"] == (
            f"{self._FOOTER_PREFIX}{url}"
        )
        assert text.endswith(
            f"## Dependencies\n\n- `<slug-of-prior-story>` — short reason\n"
            f'- (or "None.")\n\n{self._FOOTER_PREFIX}{url}'
        )

    def test_description_omits_agent_blocks(self) -> None:
        body = self._body()
        assert "playbook_version:" in body and "agent_acus:" in body

        text = TestOversizeDescription._adf_text(self._fields(body)["description"])

        assert "playbook_version:" not in text
        assert "agent_acus:" not in text
        assert not any(heading in text for heading in self._AGENT)


class TestDependencyLinksInPassTwo:
    """METH-150: blocks-links are created once every key in the run is known."""

    def test_dependent_processed_before_blocker_still_gets_its_link(self) -> None:
        dependent = _make_story_meta("a-dependent", depends_on=["b-blocker"])
        blocker = _make_story_meta("b-blocker")
        all_stories = {"a-dependent": dependent, "b-blocker": blocker}

        mock_client = MagicMock(spec=JiraClient)
        mock_client.dry_run = False
        mock_client.shape = _TEST_SHAPE
        mock_client.create_issue.side_effect = [{"key": "SCRUM-1"}, {"key": "SCRUM-2"}]
        mock_client.search_by_story_file_url.return_value = None
        mock_client.get_existing_links.return_value = []
        mock_client.get_issue_status.return_value = _TEST_SHAPE.status_to_do

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            run_sync_passes(
                [dependent, blocker],
                all_stories,
                mock_client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                Path("/repo"),
                Path("/repo/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )

        link_actions = [a for a in actions if a.action == "link"]
        assert len(link_actions) == 1
        assert link_actions[0].details == {"blocker_key": "SCRUM-2", "blocked_key": "SCRUM-1"}


class _FakeGit:
    """Stands in for ``subprocess.run`` in ``jira_sync``: a tiny model of origin."""

    def __init__(
        self,
        remote_branches: set[str] | None = None,
        merged: set[str] | None = None,
        push_returncode: int = 0,
        push_stderr: str = "",
    ) -> None:
        self.remote = set(remote_branches or ())
        self.merged = set(merged or ())
        self.push_returncode = push_returncode
        self.push_stderr = push_stderr
        self.calls: list[list[str]] = []

    def commands(self, name: str) -> list[list[str]]:
        return [c for c in self.calls if c[1] == name]

    def __call__(self, argv: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        self.calls.append(list(argv))
        cmd = argv[1]
        if cmd == "ls-remote":
            branch = argv[-1]
            out = f"0123abcd\trefs/heads/{branch}\n" if branch in self.remote else ""
            return subprocess.CompletedProcess(argv, 0, out, "")
        if cmd == "push":
            if self.push_returncode == 0:
                self.remote.add(argv[-1].split("refs/heads/", 1)[1])
            return subprocess.CompletedProcess(argv, self.push_returncode, "", self.push_stderr)
        if cmd == "symbolic-ref":
            return subprocess.CompletedProcess(argv, 0, "origin/main\n", "")
        if cmd == "merge-base":
            if argv[-1].startswith("origin/fb/"):
                # Default-into-FB probe: a fake FB is cut from the tip, so it contains it.
                return subprocess.CompletedProcess(argv, 0, "", "")
            branch = argv[-2].removeprefix("origin/")
            return subprocess.CompletedProcess(argv, 0 if branch in self.merged else 1, "", "")
        if cmd == "fetch":
            return subprocess.CompletedProcess(argv, 0, "", "")
        # git mv et al.: fail, so callers take their plain-filesystem fallback.
        return subprocess.CompletedProcess(argv, 1, "", "not a git repository")


def _fb_story(
    slug: str,
    epic_slug: str | None,
    *,
    feature_branch: bool,
    depends_on: list[str] | None = None,
    jira_key: str | None = None,
) -> StoryMeta:
    story = _epic_story(slug, jira_key=jira_key, epic_slug=epic_slug)
    story.path = Path(f"/repo/docs/stories/{epic_slug or 'flat'}/{slug}.md")
    story.depends_on = depends_on or []
    story.epic_feature_branch = feature_branch
    return story


class TestFeatureBranchCreation:
    """METH-150 — the sync creates fb/<slug> on first sync of an FB-shaped epic."""

    def test_sync_epics_creates_the_fb_branch_once(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key=None, feature_branch="true")
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.create_epic.return_value = {"key": "METH-200"}
        client.get_issue.return_value = {"fields": {"summary": "Billing"}}
        git = _FakeGit()

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.subprocess.run", git):
            sync_epics(discover_epics(stories_root), client, actions, _TEST_SHAPE, None, tmp_path)
            # Second run: the epic is keyed now and the branch exists.
            sync_epics(discover_epics(stories_root), client, actions, _TEST_SHAPE, None, tmp_path)
            epic = next(iter(discover_epics(stories_root).values()))
            assert ensure_feature_branch(epic, tmp_path, dry_run=False) is None

        created = [a for a in actions if a.action == "fb_branch_created"]
        assert len(created) == 1
        assert created[0].slug == "billing"
        assert created[0].jira_key == "METH-200"
        assert created[0].details == {"branch": "fb/billing"}
        assert git.commands("push") == [["git", "push", "origin", "HEAD:refs/heads/fb/billing"]]
        assert ["git", "ls-remote", "--heads", "origin", "fb/billing"] in git.calls
        assert fb_branch_create_failures(actions) == []

    def test_sync_epics_dry_run_records_the_fb_branch_without_pushing(
        self, tmp_path: Path
    ) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key=None, feature_branch="true")
        client = MagicMock(spec=JiraClient)
        client.dry_run = True
        git = _FakeGit()

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.subprocess.run", git):
            sync_epics(discover_epics(stories_root), client, actions, _TEST_SHAPE, None, tmp_path)

        created = [a for a in actions if a.action == "fb_branch_created"]
        assert [a.details for a in created] == [{"branch": "fb/billing", "dry_run": True}]
        assert git.commands("push") == []

    def test_sync_epics_skips_default_branch_shaped_epics(self, tmp_path: Path) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key=None)
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.create_epic.return_value = {"key": "METH-200"}
        git = _FakeGit()

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.subprocess.run", git):
            sync_epics(discover_epics(stories_root), client, actions, _TEST_SHAPE, None, tmp_path)

        assert git.commands("ls-remote") == []
        assert git.commands("push") == []

    def test_sync_epics_records_a_refused_fb_branch_push(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key=None, feature_branch="true")
        _write_epic_marker(stories_root, "portal", jira_key=None)
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.create_epic.side_effect = [{"key": "METH-200"}, {"key": "METH-201"}]
        stderr = "remote: error: GH013: Repository rule violations for refs/heads/fb/billing."
        git = _FakeGit(push_returncode=1, push_stderr=stderr)

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.subprocess.run", git):
            mapping = sync_epics(
                discover_epics(stories_root), client, actions, _TEST_SHAPE, None, tmp_path
            )

        failed = [a for a in actions if a.action == "fb_branch_create_failed"]
        assert len(failed) == 1
        assert failed[0].slug == "billing"
        assert failed[0].jira_key == "METH-200"
        assert failed[0].details == {"branch": "fb/billing", "error": stderr}
        assert [a.action for a in actions if a.action == "fb_branch_created"] == []
        # The rest of the epic pass carried on.
        assert mapping == {"billing": "METH-200", "portal": "METH-201"}
        # ...and the run is marked to fail at the end.
        assert fb_branch_create_failures(actions) == failed
        err = capsys.readouterr().err
        assert "::error::" in err
        assert "fb/billing" in err
        assert "bypass" in err

    def test_main_exits_nonzero_after_a_refused_fb_branch_push(self) -> None:
        from methodology_framework.sync_stories_to_jira import _log_fb_branch_create_failures

        refused = SyncAction(
            action="fb_branch_create_failed",
            slug="billing",
            jira_key="METH-200",
            details={"branch": "fb/billing", "error": "denied"},
        )
        assert _log_fb_branch_create_failures([refused]) is True
        assert _log_fb_branch_create_failures([]) is False


class TestFeatureBranchHolds:
    """METH-150 — fb_branch_missing and dep_on_unmerged_fb holds."""

    _ROOT = Path("/repo")

    def _reconcile(
        self,
        story: StoryMeta,
        all_stories: dict[str, StoryMeta],
        status_map: dict[str, str],
        git: _FakeGit,
    ) -> list[SyncAction]:
        url = build_story_file_url(story, _TEST_REPO_URL, self._ROOT)
        assert story.jira_key is not None
        client = _make_reconcile_client(status_map, [(story.jira_key, url)])
        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.subprocess.run", git):
            reconcile_waiting_set(
                all_stories,
                client,
                actions,
                _TEST_SHAPE,
                _TEST_REPO_URL,
                self._ROOT,
                branch_probe=FeatureBranchProbe(self._ROOT),
            )
        return actions

    def test_fb_story_holds_until_the_branch_exists(self) -> None:
        story = _fb_story("invoice-pdf", "billing", feature_branch=True, jira_key="CTWR-28")
        all_stories = {story.slug: story}
        status_map = {"CTWR-28": _TEST_SHAPE.status_waiting}

        # Target-set transition: no branch on origin -> Waiting, not Ready.
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.get_issue_status.return_value = _TEST_SHAPE.status_to_do
        with patch(f"{_SYNC_MOD}.subprocess.run", _FakeGit()):
            target = determine_transition(
                story,
                all_stories,
                client,
                _TEST_SHAPE,
                branch_probe=FeatureBranchProbe(self._ROOT),
            )
        assert target == _TEST_SHAPE.transition_waiting

        # Run 1 sweep: still no branch -> held with the epic slug.
        actions1 = self._reconcile(story, all_stories, status_map, _FakeGit())
        held = [a for a in actions1 if a.action == "reconcile_held"]
        assert [a.details["reason"] for a in held] == ["fb_branch_missing:billing"]
        assert [a for a in actions1 if a.action == "reconcile_promoted"] == []

        # Run 2 sweep: the branch now exists -> promoted.
        actions2 = self._reconcile(story, all_stories, status_map, _FakeGit({"fb/billing"}))
        promoted = [a for a in actions2 if a.action == "reconcile_promoted"]
        assert [a.jira_key for a in promoted] == ["CTWR-28"]

    def test_fb_branch_probe_is_cached_per_epic_per_run(self) -> None:
        a = _fb_story("a", "billing", feature_branch=True)
        b = _fb_story("b", "billing", feature_branch=True)
        git = _FakeGit({"fb/billing"})
        probe = FeatureBranchProbe(self._ROOT)
        with patch(f"{_SYNC_MOD}.subprocess.run", git):
            assert feature_branch_hold_reason(a, {"a": a, "b": b}, probe) is None
            assert feature_branch_hold_reason(b, {"a": a, "b": b}, probe) is None
        assert len(git.commands("ls-remote")) == 1

    @pytest.mark.parametrize("dependent_epic", ["portal", None])
    def test_cross_fb_dependency_holds_until_the_fb_merges(
        self, dependent_epic: str | None
    ) -> None:
        blocker = _fb_story("tax-calc", "billing", feature_branch=True, jira_key="CTWR-25")
        dependent = _fb_story(
            "invoice-pdf",
            dependent_epic,
            feature_branch=dependent_epic is not None,
            depends_on=["tax-calc"],
            jira_key="CTWR-28",
        )
        all_stories = {blocker.slug: blocker, dependent.slug: dependent}
        status_map = {"CTWR-25": _TEST_SHAPE.status_done, "CTWR-28": _TEST_SHAPE.status_waiting}
        branches = {"fb/billing", "fb/portal"}

        unmerged = _FakeGit(branches)
        actions1 = self._reconcile(dependent, all_stories, status_map, unmerged)
        held = [a for a in actions1 if a.action == "reconcile_held"]
        assert [a.details["reason"] for a in held] == ["dep_on_unmerged_fb:tax-calc"]
        assert ["git", "merge-base", "--is-ancestor", "origin/fb/billing", "origin/main"] in (
            unmerged.calls
        )

        merged = _FakeGit(branches, merged={"fb/billing"})
        actions2 = self._reconcile(dependent, all_stories, status_map, merged)
        promoted = [a for a in actions2 if a.action == "reconcile_promoted"]
        assert [a.jira_key for a in promoted] == ["CTWR-28"]

    def test_same_fb_dependency_is_not_held_on_the_merge(self) -> None:
        blocker = _fb_story("tax-calc", "billing", feature_branch=True)
        dependent = _fb_story(
            "invoice-pdf", "billing", feature_branch=True, depends_on=["tax-calc"]
        )
        git = _FakeGit({"fb/billing"})
        with patch(f"{_SYNC_MOD}.subprocess.run", git):
            reason = feature_branch_hold_reason(
                dependent,
                {blocker.slug: blocker, dependent.slug: dependent},
                FeatureBranchProbe(self._ROOT),
            )
        assert reason is None
        assert git.commands("merge-base") == []


class TestFeatureBranchLabelRemoval:
    """METH-150 — a story that leaves an FB epic loses ``feature-branch``."""

    def test_remove_label_uses_the_update_remove_verb(self) -> None:
        fake_self = MagicMock()
        JiraClient.remove_label(fake_self, "METH-5", "feature-branch")
        fake_self._put.assert_called_once_with(
            "/issue/METH-5", {"update": {"labels": [{"remove": "feature-branch"}]}}
        )

    def _sync(self, story: StoryMeta, labeled: set[str]) -> tuple[MagicMock, list[SyncAction]]:
        client = MagicMock(spec=JiraClient)
        client.dry_run = False
        client.shape = _TEST_SHAPE
        client.get_issue_links.return_value = []
        actions: list[SyncAction] = []
        sync_story(
            story,
            {story.slug: story},
            client,
            actions,
            _TEST_SHAPE,
            _TEST_REPO_URL,
            Path("/repo"),
            Path("/repo/docs/stories"),
            DEFAULT_PHASE_REGEX,
            feature_branch_labeled_keys=labeled,
        )
        return client, actions

    def test_story_leaving_an_fb_epic_loses_the_label(self) -> None:
        story = _fb_story("invoice-pdf", None, feature_branch=False, jira_key="METH-5")
        client, actions = self._sync(story, {"METH-5"})

        removed = [a for a in actions if a.action == "label_removed"]
        assert len(removed) == 1
        assert removed[0].jira_key == "METH-5"
        assert removed[0].details == {"label": "feature-branch"}
        client.remove_label.assert_called_once_with("METH-5", "feature-branch")

    def test_story_still_in_an_fb_epic_keeps_the_label(self) -> None:
        story = _fb_story("invoice-pdf", "billing", feature_branch=True, jira_key="METH-5")
        client, actions = self._sync(story, {"METH-5"})
        assert [a for a in actions if a.action == "label_removed"] == []
        client.remove_label.assert_not_called()

    def test_unlabeled_story_is_left_alone(self) -> None:
        story = _fb_story("invoice-pdf", None, feature_branch=False, jira_key="METH-5")
        client, actions = self._sync(story, set())
        assert [a for a in actions if a.action == "label_removed"] == []
        client.remove_label.assert_not_called()


class TestEpicClosureNotice:
    """METH-150 — an open non-FB epic whose members are all Done is announced."""

    def test_all_done_non_fb_epic_logs_a_closure_notice(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        stories_root = tmp_path / "docs" / "stories"
        _write_epic_marker(stories_root, "billing", jira_key="METH-200")
        _write_epic_marker(stories_root, "portal", jira_key="METH-300", feature_branch="true")
        _write_epic_marker(stories_root, "reports", jira_key="METH-400")
        epic_index = discover_epics(stories_root)

        done, todo = _TEST_SHAPE.status_done, _TEST_SHAPE.status_to_do
        canceled = _epic_story("dropped", jira_key="METH-203", epic_slug="billing")
        canceled.is_canceled = True
        waived = _epic_story("waived", jira_key="METH-204", epic_slug="billing")
        waived.waived = True
        stories = [
            _epic_story("a", jira_key="METH-201", epic_slug="billing"),
            _epic_story("b", jira_key="METH-202", epic_slug="billing"),
            canceled,
            waived,
            _epic_story("c", jira_key="METH-301", epic_slug="portal"),
            _epic_story("d", jira_key="METH-401", epic_slug="reports"),
            _epic_story("e", jira_key="METH-402", epic_slug="reports"),
        ]
        statuses = {
            "METH-201": done,
            "METH-202": done,
            "METH-203": todo,
            "METH-204": todo,
            "METH-301": done,
            "METH-401": done,
            "METH-402": todo,
        }

        with caplog.at_level(logging.INFO, logger=_SYNC_MOD):
            log_closable_non_fb_epics(
                epic_index,
                {s.slug: s for s in stories},
                _TEST_SHAPE,
                StatusIndex(statuses=statuses),
            )

        notices = [r.getMessage() for r in caplog.records if "can be closed" in r.getMessage()]
        assert notices == [
            "Epic METH-200 (billing): every member story is Done — the Epic can be closed."
        ]


# ---------------------------------------------------------------------------
# Tests: estimate → Story Points projection (sync-projects-estimate-to-story-points)
# ---------------------------------------------------------------------------

_POINTS_CF = "customfield_10051"


def _points_story(estimate: str = "8h", parent: str | None = None) -> StoryMeta:
    return StoryMeta(
        slug="points-story",
        path=Path("/fake/docs/stories/points-story.md"),
        title="Points Story",
        story_type="task",
        labels=[],
        requirements=[],
        depends_on=[],
        parent=parent,
        tasks=[],
        estimate=estimate,
        jira_key=None,
        body="Body",
    )


def _points_fields(
    story: StoryMeta, shape: JiraShape, mapping: dict[str, int] | None = None
) -> dict[str, Any]:
    kwargs: dict[str, Any] = {}
    if mapping is not None:
        kwargs["story_points_by_estimate"] = mapping
    return build_jira_fields(
        story,
        shape,
        _TEST_REPO_URL,
        Path("/fake"),
        Path("/fake/docs/stories"),
        DEFAULT_PHASE_REGEX,
        **kwargs,
    )


class TestStoryPointsMapping:
    @pytest.mark.parametrize(
        ("estimate", "points"),
        [
            ("1h", 1),
            ("2h", 1),
            ("3h", 2),
            ("4h", 2),
            ("6h", 3),
            ("8h", 3),
            ("12h", 5),
            ("16h", 5),
            ("24h", 8),
        ],
    )
    def test_every_default_bucket(self, estimate: str, points: int) -> None:
        from methodology_framework.jira_fields import (
            DEFAULT_STORY_POINTS_BY_ESTIMATE,
            story_points_for,
        )

        assert DEFAULT_STORY_POINTS_BY_ESTIMATE[estimate] == points
        assert story_points_for(estimate, DEFAULT_STORY_POINTS_BY_ESTIMATE) == points

    def test_default_has_exactly_the_documented_buckets(self) -> None:
        from methodology_framework.jira_fields import DEFAULT_STORY_POINTS_BY_ESTIMATE

        assert dict(DEFAULT_STORY_POINTS_BY_ESTIMATE) == {
            "1h": 1,
            "2h": 1,
            "3h": 2,
            "4h": 2,
            "6h": 3,
            "8h": 3,
            "12h": 5,
            "16h": 5,
            "24h": 8,
        }

    @pytest.mark.parametrize("estimate", ["08h", "8 h", "8H", " 8h ", "8.0h"])
    def test_hand_typed_estimates_normalize(self, estimate: str) -> None:
        from methodology_framework.jira_fields import (
            DEFAULT_STORY_POINTS_BY_ESTIMATE,
            story_points_for,
        )

        assert story_points_for(estimate, DEFAULT_STORY_POINTS_BY_ESTIMATE) == 3

    @pytest.mark.parametrize("estimate", [None, "", "5h", "TBD", "1d"])
    def test_unmatched_or_missing_is_none(self, estimate: str | None) -> None:
        from methodology_framework.jira_fields import (
            DEFAULT_STORY_POINTS_BY_ESTIMATE,
            story_points_for,
        )

        assert story_points_for(estimate, DEFAULT_STORY_POINTS_BY_ESTIMATE) is None


class TestStoryPointsBindings:
    def test_bindings_override_replaces_default(self, tmp_path: Path) -> None:
        from methodology_framework.jira_fields import read_story_points_mapping

        bindings = tmp_path / "playbook-bindings.yml"
        bindings.write_text(
            'playbook_bindings:\n  PROJECT_KEY: "METH"\n'
            'STORY_POINTS_BY_ESTIMATE: {"4h": 3, "8h": 5}\n',
            encoding="utf-8",
        )
        mapping = read_story_points_mapping(bindings)
        assert dict(mapping) == {"4h": 3, "8h": 5}
        shape = dataclasses.replace(_TEST_SHAPE, cf_story_points=_POINTS_CF)
        assert _points_fields(_points_story("8h"), shape, dict(mapping))[_POINTS_CF] == 5
        # Replaced, not merged: a default-only bucket is no longer mapped.
        assert _POINTS_CF not in _points_fields(_points_story("24h"), shape, dict(mapping))

    @pytest.mark.parametrize(
        "content",
        [
            None,
            'playbook_bindings:\n  PROJECT_KEY: "METH"\n'
            "# STORY_POINTS_BY_ESTIMATE: {} # unset = package default\n",
            "STORY_POINTS_BY_ESTIMATE: {}\n",
            "STORY_POINTS_BY_ESTIMATE: [1, 2]\n",
            'STORY_POINTS_BY_ESTIMATE: {"8h": "three"}\n',
            "STORY_POINTS_BY_ESTIMATE: {: bad\n",
        ],
    )
    def test_absent_or_unusable_bindings_fall_back_to_default(
        self, tmp_path: Path, content: str | None
    ) -> None:
        from methodology_framework.jira_fields import (
            DEFAULT_STORY_POINTS_BY_ESTIMATE,
            read_story_points_mapping,
        )

        bindings = tmp_path / "playbook-bindings.yml"
        if content is not None:
            bindings.write_text(content, encoding="utf-8")
        assert dict(read_story_points_mapping(bindings)) == dict(DEFAULT_STORY_POINTS_BY_ESTIMATE)

    def test_this_repos_bindings_leave_the_default_in_force(self) -> None:
        from methodology_framework.jira_fields import (
            DEFAULT_STORY_POINTS_BY_ESTIMATE,
            read_story_points_mapping,
        )

        repo_bindings = Path(__file__).resolve().parents[1] / ".flywheel" / "playbook-bindings.yml"
        assert dict(read_story_points_mapping(repo_bindings)) == dict(
            DEFAULT_STORY_POINTS_BY_ESTIMATE
        )


class TestStoryPointsBuildFields:
    def test_written_when_field_and_points_present(self) -> None:
        shape = dataclasses.replace(_TEST_SHAPE, cf_story_points=_POINTS_CF)
        fields = _points_fields(_points_story("8h"), shape)
        assert fields[_POINTS_CF] == 3
        # Agent Estimate is untouched: hours stay, points are added beside them.
        assert fields[_TEST_SHAPE.cf_agent_estimate] == 8.0

    def test_not_written_when_project_has_no_field(self) -> None:
        assert _TEST_SHAPE.cf_story_points is None
        fields = _points_fields(_points_story("8h"), _TEST_SHAPE)
        assert _POINTS_CF not in fields
        assert None not in fields

    def test_not_written_when_estimate_unmapped(self) -> None:
        shape = dataclasses.replace(_TEST_SHAPE, cf_story_points=_POINTS_CF)
        assert _POINTS_CF not in _points_fields(_points_story("5h"), shape)

    def test_not_written_for_subtasks(self) -> None:
        shape = dataclasses.replace(_TEST_SHAPE, cf_story_points=_POINTS_CF)
        fields = _points_fields(_points_story("8h", parent="parent-story"), shape)
        assert _POINTS_CF not in fields

    def test_create_and_update_payloads_carry_points(self) -> None:
        shape = dataclasses.replace(_TEST_SHAPE, cf_story_points=_POINTS_CF)
        client = MagicMock()
        client.dry_run = True
        client.search_by_story_file_url.return_value = None

        created: list[SyncAction] = []
        new_story = _points_story("4h")
        with patch(f"{_SYNC_MOD}.write_jira_key_to_frontmatter"):
            sync_story(
                new_story,
                {new_story.slug: new_story},
                client,
                created,
                shape,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
                story_points_by_estimate={"4h": 7},
            )
        create = next(a for a in created if a.action == "create")
        assert create.details["fields"][_POINTS_CF] == 7

        def _update_payload(estimate: str) -> dict[str, Any]:
            story = dataclasses.replace(_points_story(estimate), jira_key="METH-1")
            actions: list[SyncAction] = []
            sync_story(
                story,
                {story.slug: story},
                client,
                actions,
                shape,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
            )
            updates = [a for a in actions if a.action == "update"]
            assert len(updates) == 1
            fields: dict[str, Any] = updates[0].details["fields"]
            return fields

        # An edited estimate re-projects; an unchanged one re-sends the same value.
        assert _update_payload("8h")[_POINTS_CF] == 3
        assert _update_payload("16h")[_POINTS_CF] == 5
        assert _update_payload("16h") == _update_payload("16h")


# ---------------------------------------------------------------------------
# METH-169 — the sync merges the default branch into every open feature branch
# ---------------------------------------------------------------------------

# ``patch(f"{_SYNC_MOD}.subprocess.run", ...)`` replaces ``run`` on the shared
# ``subprocess`` module, so the fixture's own git calls go through the original.
_REAL_RUN = subprocess.run
_LOOP_IDENTITY = "flywheel-loop[bot] <154758707+flywheel-loop[bot]@users.noreply.github.com>"


def _real_git(cwd: Path, *args: str) -> str:
    proc = _REAL_RUN(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


class _BareOrigin:
    """A bare ``origin`` with ``main`` and ``fb/<slug>``, plus two clones.

    ``work`` is the sync's checkout (the code under test runs there); ``other``
    stands in for everyone else pushing to origin (story PRs merging, operators).
    """

    def __init__(self, tmp_path: Path, slugs: tuple[str, ...] = ("billing",)) -> None:
        self.origin = tmp_path / "origin.git"
        _REAL_RUN(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], check=True)
        self.other = tmp_path / "other"
        _REAL_RUN(["git", "clone", "-q", str(self.origin), str(self.other)], check=True)
        self.commit(self.other, "README.md", "seed\n", "seed")
        _real_git(self.other, "push", "-q", "origin", "HEAD:refs/heads/main")
        for slug in slugs:
            _real_git(self.other, "push", "-q", "origin", f"HEAD:refs/heads/fb/{slug}")
        self.work = tmp_path / "work"
        _REAL_RUN(["git", "clone", "-q", str(self.origin), str(self.work)], check=True)

    @staticmethod
    def commit(repo: Path, path: str, text: str, message: str) -> str:
        (repo / path).write_text(text, encoding="utf-8")
        _real_git(repo, "add", path)
        _real_git(repo, "commit", "-q", "-m", message)
        return _real_git(repo, "rev-parse", "HEAD")

    def commit_on(self, branch: str, path: str, text: str, message: str) -> str:
        """Commit on origin's *branch* from the ``other`` clone and push it."""
        _real_git(self.other, "fetch", "-q", "origin")
        _real_git(self.other, "checkout", "-q", "--detach", f"origin/{branch}")
        sha = self.commit(self.other, path, text, message)
        _real_git(self.other, "push", "-q", "origin", f"HEAD:refs/heads/{branch}")
        return sha

    def tip(self, branch: str) -> str:
        return _real_git(self.origin, "rev-parse", f"refs/heads/{branch}")

    def contains(self, branch: str, sha: str) -> bool:
        proc = _REAL_RUN(
            ["git", "merge-base", "--is-ancestor", sha, f"refs/heads/{branch}"],
            cwd=str(self.origin),
            check=False,
        )
        return proc.returncode == 0


def _fb_epic(slug: str = "billing", jira_key: str | None = "METH-200") -> EpicMeta:
    return EpicMeta(
        slug=slug,
        path=Path(f"/repo/docs/stories/{slug}/{jira_key or 'epic'}.md"),
        title=slug.title(),
        status="open",
        jira_key=jira_key,
        feature_branch=True,
    )


class _GitSpy:
    """Real git with hooks: record argv, fake chosen pushes/fetches, run a hook before push."""

    def __init__(
        self,
        push_results: list[tuple[int, str]] | None = None,
        before_push: Any = None,
        fail_fetch_for: str | None = None,
    ) -> None:
        self.calls: list[list[str]] = []
        self.push_results = list(push_results or [])
        self.before_push = before_push
        self.fail_fetch_for = fail_fetch_for

    def commands(self, name: str) -> list[list[str]]:
        return [c for c in self.calls if name in c[1:3]]

    def __call__(self, argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        self.calls.append(list(argv))
        if "fetch" in argv and self.fail_fetch_for and any(self.fail_fetch_for in a for a in argv):
            return subprocess.CompletedProcess(
                argv, 128, "", "fatal: unable to access 'https://github.com/': Could not resolve"
            )
        if "push" in argv:
            if self.before_push is not None:
                self.before_push()
            if self.push_results:
                code, stderr = self.push_results.pop(0)
                return subprocess.CompletedProcess(argv, code, "", stderr)
        return _REAL_RUN(argv, **kwargs)


def _comment_client(dry_run: bool = False) -> MagicMock:
    """A Jira client whose comments round-trip: add_comment feeds the comment GET."""
    client = MagicMock(spec=JiraClient)
    client.dry_run = dry_run
    client.get_issue.return_value = {"fields": {"summary": "Billing"}}
    posted: list[str] = []

    def _get(path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        comments = [
            {
                "body": {
                    "type": "doc",
                    "content": [
                        {"type": "paragraph", "content": [{"type": "text", "text": body}]}
                    ],
                }
            }
            for body in posted
        ]
        return {
            "comments": comments[int((params or {}).get("startAt", "0")) :],
            "total": len(comments),
        }

    client._get.side_effect = _get
    client.add_comment.side_effect = lambda key, body: posted.append(body)
    return client


def _keyed_fb_marker(stories_root: Path, slug: str, key: str, *, closed: bool = False) -> None:
    marker = _write_epic_marker(
        stories_root, slug, jira_key=key, feature_branch="true", closed=closed
    )
    marker.rename(marker.with_name(f"{key}.md"))


def _fb_default_actions(actions: list[SyncAction]) -> list[SyncAction]:
    return [a for a in actions if a.action.startswith("fb_default_")]


class TestMergeDefaultBranchIntoFeatureBranch:
    """METH-169 — fb_default_merged / _conflict / _failed / _stale / _skipped."""

    def test_fb_default_up_to_date_branch_returns_none(self, tmp_path: Path) -> None:
        origin = _BareOrigin(tmp_path)
        before = origin.tip("fb/billing")

        result = merge_default_branch_into_feature_branch(
            _fb_epic(), origin.work, "main", dry_run=False
        )

        assert result is None
        assert origin.tip("fb/billing") == before

    def test_fb_default_behind_branch_gets_a_loop_app_merge_commit(self, tmp_path: Path) -> None:
        origin = _BareOrigin(tmp_path)
        fb_own = origin.commit_on("fb/billing", "feature.txt", "fb work\n", "fb story")
        main_tip = origin.commit_on("main", "main.txt", "main work\n", "main story")

        result = merge_default_branch_into_feature_branch(
            _fb_epic(), origin.work, "main", dry_run=False
        )

        assert result is not None
        assert result.action == "fb_default_merged"
        assert result.slug == "billing"
        assert result.jira_key == "METH-200"
        tip = origin.tip("fb/billing")
        assert result.details == {"branch": "fb/billing", "merged_sha": tip}
        assert origin.contains("fb/billing", main_tip)
        assert origin.contains("fb/billing", fb_own)
        fmt = _real_git(origin.origin, "log", "-1", "--format=%P|%an <%ae>|%cn <%ce>|%s", tip)
        parents, author, committer, subject = fmt.split("|")
        assert len(parents.split()) == 2
        assert author == _LOOP_IDENTITY
        assert committer == _LOOP_IDENTITY
        assert subject == "merge main into fb/billing (sync)"
        # The sync's own checkout is never left holding the merge worktree.
        assert len(_real_git(origin.work, "worktree", "list").splitlines()) == 1

    def test_fb_default_conflict_aborts_holds_and_comments_once(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        origin = _BareOrigin(tmp_path)
        origin.commit_on("fb/billing", "shared.txt", "fb side\n", "fb edit")
        origin.commit_on("main", "shared.txt", "main side\n", "main edit")
        before = origin.tip("fb/billing")
        stories_root = tmp_path / "stories"
        _keyed_fb_marker(stories_root, "billing", "METH-200")
        client = _comment_client()

        actions: list[SyncAction] = []
        for _run in range(2):
            sync_epics(
                discover_epics(stories_root), client, actions, _TEST_SHAPE, None, origin.work
            )

        conflicts = _fb_default_actions(actions)
        assert [a.action for a in conflicts] == ["fb_default_merge_conflict"] * 2
        assert conflicts[0].details == {"branch": "fb/billing", "paths": ["shared.txt"]}
        assert origin.tip("fb/billing") == before
        text = fb_default_merge_conflict_comment("fb/billing", ["shared.txt"])
        assert text == (
            "Default branch cannot be merged into fb/billing automatically — conflicts in: "
            "shared.txt. Resolve with a PR into fb/billing; the sync resumes merging once "
            "the branch contains the default branch's tip."
        )
        client.add_comment.assert_called_once_with("METH-200", text)
        err = capsys.readouterr().err
        assert "::warning::" in err
        assert "shared.txt" in err
        assert "::error::" not in err
        # A conflict is the operator's to resolve: the run's exit code is unchanged.
        assert fb_default_merge_failures(actions) == []
        assert len(_real_git(origin.work, "worktree", "list").splitlines()) == 1

    def test_fb_default_closed_epic_is_skipped(self, tmp_path: Path) -> None:
        origin = _BareOrigin(tmp_path)
        origin.commit_on("main", "main.txt", "main work\n", "main story")
        before = origin.tip("fb/billing")
        stories_root = tmp_path / "stories"
        _keyed_fb_marker(stories_root, "billing", "METH-200", closed=True)
        spy = _GitSpy()

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.subprocess.run", spy):
            sync_epics(
                discover_epics(stories_root),
                _comment_client(),
                actions,
                _TEST_SHAPE,
                None,
                origin.work,
            )

        assert _fb_default_actions(actions) == []
        assert spy.commands("merge") == [] and spy.commands("push") == []
        assert origin.tip("fb/billing") == before

    def test_fb_default_dry_run_logs_and_pushes_nothing(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        origin = _BareOrigin(tmp_path)
        origin.commit_on("main", "main.txt", "main work\n", "main story")
        before = origin.tip("fb/billing")
        spy = _GitSpy()

        with caplog.at_level(logging.INFO), patch(f"{_SYNC_MOD}.subprocess.run", spy):
            result = merge_default_branch_into_feature_branch(
                _fb_epic(), origin.work, "main", dry_run=True
            )

        assert result is not None
        assert result.action == "fb_default_merged"
        assert result.details == {"branch": "fb/billing", "dry_run": True}
        assert "[DRY RUN] Would merge main into fb/billing" in caplog.text
        assert spy.commands("push") == []
        assert origin.tip("fb/billing") == before

    def test_fb_default_stale_tip_is_retried_once_and_lands(self, tmp_path: Path) -> None:
        origin = _BareOrigin(tmp_path)
        main_tip = origin.commit_on("main", "main.txt", "main work\n", "main story")
        interlopers: list[str] = []

        def story_pr_merges_into_fb() -> None:
            if not interlopers:
                interlopers.append(
                    origin.commit_on("fb/billing", "late.txt", "late\n", "fb story merged")
                )

        spy = _GitSpy(before_push=story_pr_merges_into_fb)
        with patch(f"{_SYNC_MOD}.subprocess.run", spy):
            result = merge_default_branch_into_feature_branch(
                _fb_epic(), origin.work, "main", dry_run=False
            )

        assert result is not None and result.action == "fb_default_merged"
        assert len(spy.commands("push")) == 2
        assert origin.contains("fb/billing", interlopers[0])
        assert origin.contains("fb/billing", main_tip)
        assert result.details["merged_sha"] == origin.tip("fb/billing")

    def test_fb_default_second_stale_rejection_records_stale(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        origin = _BareOrigin(tmp_path)
        main_tip = origin.commit_on("main", "main.txt", "main work\n", "main story")
        interlopers: list[str] = []

        def story_pr_merges_into_fb() -> None:
            n = len(interlopers)
            interlopers.append(
                origin.commit_on("fb/billing", f"late{n}.txt", "late\n", f"fb story {n}")
            )

        spy = _GitSpy(before_push=story_pr_merges_into_fb)
        with patch(f"{_SYNC_MOD}.subprocess.run", spy):
            result = merge_default_branch_into_feature_branch(
                _fb_epic(), origin.work, "main", dry_run=False
            )

        assert result is not None and result.action == "fb_default_merge_stale"
        assert result.details["branch"] == "fb/billing"
        assert len(spy.commands("push")) == 2
        # Origin holds only what the other pushers put there; this run added nothing.
        assert origin.tip("fb/billing") == interlopers[-1]
        assert not origin.contains("fb/billing", main_tip)
        assert fb_default_merge_failures([result]) == []
        err = capsys.readouterr().err
        assert "::warning::" not in err and "::error::" not in err

    def test_fb_default_remote_rejected_push_fails_without_retry(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        origin = _BareOrigin(tmp_path)
        origin.commit_on("main", "main.txt", "main work\n", "main story")
        before = origin.tip("fb/billing")
        stderr = (
            "To github.com:invoice-cloud/Flywheel.git\n"
            " ! [remote rejected] HEAD -> fb/billing (protected branch hook declined)\n"
            "error: failed to push some refs to 'github.com:invoice-cloud/Flywheel.git'"
        )
        spy = _GitSpy(push_results=[(1, stderr)])
        with patch(f"{_SYNC_MOD}.subprocess.run", spy):
            result = merge_default_branch_into_feature_branch(
                _fb_epic(), origin.work, "main", dry_run=False
            )

        assert result is not None and result.action == "fb_default_merge_failed"
        assert result.details == {"branch": "fb/billing", "error": stderr.strip()}
        assert len(spy.commands("push")) == 1
        assert origin.tip("fb/billing") == before
        assert fb_default_merge_failures([result]) == [result]
        err = capsys.readouterr().err
        assert "::error::" in err and "fb/billing" in err

    def test_fb_default_fetch_first_rejection_takes_the_retry_path(self, tmp_path: Path) -> None:
        origin = _BareOrigin(tmp_path)
        main_tip = origin.commit_on("main", "main.txt", "main work\n", "main story")
        stderr = (
            " ! [rejected]        HEAD -> fb/billing (fetch first)\n"
            "error: failed to push some refs to 'origin'"
        )
        spy = _GitSpy(push_results=[(1, stderr)])
        with patch(f"{_SYNC_MOD}.subprocess.run", spy):
            result = merge_default_branch_into_feature_branch(
                _fb_epic(), origin.work, "main", dry_run=False
            )

        assert result is not None and result.action == "fb_default_merged"
        assert len(spy.commands("push")) == 2
        assert origin.contains("fb/billing", main_tip)

    def test_fb_default_unrecognized_rejection_fails_loud(self, tmp_path: Path) -> None:
        origin = _BareOrigin(tmp_path)
        origin.commit_on("main", "main.txt", "main work\n", "main story")
        spy = _GitSpy(push_results=[(1, "error: something nobody has seen before")])
        with patch(f"{_SYNC_MOD}.subprocess.run", spy):
            result = merge_default_branch_into_feature_branch(
                _fb_epic(), origin.work, "main", dry_run=False
            )

        assert result is not None and result.action == "fb_default_merge_failed"
        assert len(spy.commands("push")) == 1

    def test_fb_default_fetch_failure_skips_and_the_next_epic_still_merges(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        origin = _BareOrigin(tmp_path, slugs=("alpha", "beta"))
        main_tip = origin.commit_on("main", "main.txt", "main work\n", "main story")
        alpha_before = origin.tip("fb/alpha")
        stories_root = tmp_path / "stories"
        _keyed_fb_marker(stories_root, "alpha", "METH-200")
        _keyed_fb_marker(stories_root, "beta", "METH-201")
        spy = _GitSpy(fail_fetch_for="fb/alpha")

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.subprocess.run", spy):
            sync_epics(
                discover_epics(stories_root),
                _comment_client(),
                actions,
                _TEST_SHAPE,
                None,
                origin.work,
            )

        by_slug = {a.slug: a for a in _fb_default_actions(actions)}
        assert by_slug["alpha"].action == "fb_default_merge_skipped"
        assert by_slug["alpha"].details["reason"] == "fetch failed"
        assert by_slug["beta"].action == "fb_default_merged"
        assert origin.tip("fb/alpha") == alpha_before
        assert origin.contains("fb/beta", main_tip)
        # No merge or push was attempted for the epic whose fetch failed.
        alpha_writes = [
            c for c in spy.commands("merge") + spy.commands("push") if any("alpha" in a for a in c)
        ]
        assert alpha_writes == []
        assert fb_default_merge_failures(actions) == []
        assert fb_branch_create_failures(actions) == []
        err = capsys.readouterr().err
        assert err.count("::warning::") == 1
        assert "alpha" in err and "Could not resolve" in err

    @pytest.mark.parametrize(
        ("stderr", "expected"),
        [
            (" ! [rejected]        HEAD -> fb/x (fetch first)", "stale"),
            (" ! [rejected]        HEAD -> fb/x (non-fast-forward)", "stale"),
            (" ! [remote rejected] HEAD -> fb/x (protected branch hook declined)", "refused"),
            (
                "remote: error: GH013: Repository rule violations found\n"
                " ! [remote rejected] HEAD -> fb/x"
                " (push declined due to repository rule violations)",
                "refused",
            ),
            (
                "remote: Permission to o/r.git denied to someone.\n"
                "fatal: unable to access 'https://github.com/o/r.git/': The requested URL "
                "returned error: 403",
                "refused",
            ),
            ("something unrecognized", "refused"),
            ("", "refused"),
        ],
    )
    def test_fb_default_push_rejection_classifier(self, stderr: str, expected: str) -> None:
        assert classify_push_rejection(stderr) == expected

    def test_fb_default_merge_failure_fails_the_run(self) -> None:
        from methodology_framework.sync_stories_to_jira import _log_fb_branch_create_failures

        refused = SyncAction(
            action="fb_default_merge_failed",
            slug="billing",
            jira_key="METH-200",
            details={"branch": "fb/billing", "error": "denied"},
        )
        assert _log_fb_branch_create_failures([refused]) is True
        stale = SyncAction(action="fb_default_merge_stale", slug="billing")
        conflict = SyncAction(action="fb_default_merge_conflict", slug="billing")
        assert _log_fb_branch_create_failures([stale, conflict]) is False

    def test_fb_default_skips_a_jira_terminal_epic_before_any_git_call(
        self, tmp_path: Path
    ) -> None:
        """METH-171 — the directory tier lags Jira, so Jira terminality is read too."""
        origin = _BareOrigin(tmp_path)
        origin.commit_on("main", "main.txt", "main work\n", "main story")
        before = origin.tip("fb/billing")
        stories_root = tmp_path / "stories"
        _keyed_fb_marker(stories_root, "billing", "METH-200")
        index = StatusIndex(statuses={"METH-200": _TEST_SHAPE.status_done})
        spy = _GitSpy()

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.subprocess.run", spy):
            sync_epics(
                discover_epics(stories_root),
                _comment_client(),
                actions,
                _TEST_SHAPE,
                None,
                origin.work,
                status_index=index,
            )

        assert _fb_default_actions(actions) == []
        for name in ("ls-remote", "fetch", "merge-base", "merge", "push"):
            assert spy.commands(name) == [], name
        assert origin.tip("fb/billing") == before


# ---------------------------------------------------------------------------
# METH-171 — the FB is judged at epic retirement: deleted, or warned on a squash
# ---------------------------------------------------------------------------


def _close_fb(origin: _BareOrigin, how: str) -> None:
    """Close ``fb/billing`` into ``main`` with a merge commit or a squash, as a PR would."""
    origin.commit_on("fb/billing", "feature.txt", "fb work\n", "fb story")
    _real_git(origin.other, "fetch", "-q", "origin")
    _real_git(origin.other, "checkout", "-q", "--detach", "origin/main")
    if how == "merge":
        _real_git(origin.other, "merge", "-q", "--no-ff", "origin/fb/billing", "-m", "METH-200")
    else:
        _real_git(origin.other, "merge", "-q", "--squash", "origin/fb/billing")
        _real_git(origin.other, "commit", "-q", "-m", "METH-200")
    _real_git(origin.other, "push", "-q", "origin", "HEAD:refs/heads/main")


def _origin_has(origin: _BareOrigin, branch: str) -> bool:
    proc = _REAL_RUN(
        ["git", "show-ref", "--verify", "--quiet", f"refs/heads/{branch}"],
        cwd=str(origin.origin),
        check=False,
    )
    return proc.returncode == 0


def _annotations(err: str) -> list[str]:
    return [line for line in err.splitlines() if line.startswith("::")]


class TestFeatureBranchRetirement:
    """METH-171 — fb_deleted / fb_delete_failed / fb_squash_merged / fb_probe_failed."""

    _SQUASH_WARNING = (
        "::warning::fb/billing: Epic METH-200 is terminal but the branch tip is not an "
        "ancestor of main — the closing PR was squash-merged; dependents release only by "
        "retirement, and the branch is kept (deleting it would lose the reviewed history)"
    )

    def _setup(self, tmp_path: Path, close: str) -> tuple[_BareOrigin, Path]:
        origin = _BareOrigin(tmp_path)
        _close_fb(origin, close)
        stories_root = tmp_path / "stories"
        _keyed_fb_marker(stories_root, "billing", "METH-200")
        return origin, stories_root

    def _sweep(
        self,
        origin: _BareOrigin,
        stories_root: Path,
        actions: list[SyncAction],
        *,
        dry_run: bool = False,
    ) -> list[str]:
        return sweep_epic_done_moves(
            discover_epics(stories_root),
            {},
            _comment_client(dry_run),
            _TEST_SHAPE,
            stories_root,
            origin.work,
            dry_run=dry_run,
            status_index=StatusIndex(statuses={"METH-200": _TEST_SHAPE.status_done}),
            actions=actions,
            branch_probe=FeatureBranchProbe(origin.work),
        )

    @staticmethod
    def _run_unaffected(refusals: list[str], actions: list[SyncAction]) -> None:
        from methodology_framework.sync_stories_to_jira import _log_fb_branch_create_failures

        assert refusals == []
        assert _log_fb_branch_create_failures(actions) is False

    @staticmethod
    def _fb_actions(actions: list[SyncAction]) -> list[SyncAction]:
        return [a for a in actions if a.action.startswith("fb_")]

    def test_merge_commit_close_deletes_the_branch(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        origin, stories_root = self._setup(tmp_path, "merge")

        actions: list[SyncAction] = []
        refusals = self._sweep(origin, stories_root, actions)

        assert [(a.action, a.slug, a.jira_key, a.details) for a in self._fb_actions(actions)] == [
            ("fb_deleted", "billing", "METH-200", {"branch": "fb/billing"})
        ]
        assert not _origin_has(origin, "fb/billing")
        assert (stories_root / DONE_TIER / "billing").is_dir()
        assert _annotations(capsys.readouterr().err) == []
        self._run_unaffected(refusals, actions)

    def test_squash_close_warns_and_keeps_the_branch(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        origin, stories_root = self._setup(tmp_path, "squash")
        before = origin.tip("fb/billing")

        actions: list[SyncAction] = []
        refusals = self._sweep(origin, stories_root, actions)

        assert [(a.action, a.slug, a.jira_key, a.details) for a in self._fb_actions(actions)] == [
            ("fb_squash_merged", "billing", "METH-200", {"branch": "fb/billing"})
        ]
        assert origin.tip("fb/billing") == before
        assert (stories_root / DONE_TIER / "billing").is_dir()
        assert _annotations(capsys.readouterr().err) == [self._SQUASH_WARNING]
        self._run_unaffected(refusals, actions)

    @pytest.mark.parametrize(
        ("close", "expected"), [("merge", "fb_deleted"), ("squash", "fb_squash_merged")]
    )
    def test_terminal_epic_with_an_active_directory_gets_no_default_merge(
        self, tmp_path: Path, close: str, expected: str
    ) -> None:
        """One pass, Jira terminal, directory still active: epic pass then retirement."""
        origin, stories_root = self._setup(tmp_path, close)
        # main is ahead of the FB either way, so the epic pass would merge without the skip.
        assert not origin.contains("fb/billing", origin.tip("main"))
        index = StatusIndex(statuses={"METH-200": _TEST_SHAPE.status_done})
        client = _comment_client()
        probe = FeatureBranchProbe(origin.work)
        epic_index = discover_epics(stories_root)

        actions: list[SyncAction] = []
        sync_epics(
            epic_index,
            client,
            actions,
            _TEST_SHAPE,
            None,
            origin.work,
            branch_probe=probe,
            status_index=index,
        )
        refusals = sweep_epic_done_moves(
            epic_index,
            {},
            client,
            _TEST_SHAPE,
            stories_root,
            origin.work,
            status_index=index,
            actions=actions,
            branch_probe=probe,
        )

        assert [a.action for a in self._fb_actions(actions)] == [expected]
        assert (stories_root / DONE_TIER / "billing").is_dir()
        assert not (stories_root / "billing").exists()
        self._run_unaffected(refusals, actions)

    def test_failed_fallback_status_read_skips_the_default_merge(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        origin = _BareOrigin(tmp_path)
        origin.commit_on("main", "main.txt", "main work\n", "main story")
        before = origin.tip("fb/billing")
        stories_root = tmp_path / "stories"
        _keyed_fb_marker(stories_root, "billing", "METH-200")
        client = _comment_client()
        client.get_issue_status.side_effect = requests.Timeout("read timed out")
        spy = _GitSpy()

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.subprocess.run", spy):
            sync_epics(
                discover_epics(stories_root), client, actions, _TEST_SHAPE, None, origin.work
            )

        fb = _fb_default_actions(actions)
        assert [a.action for a in fb] == ["fb_default_merge_skipped"]
        assert fb[0].details == {
            "branch": "fb/billing",
            "reason": "status read failed",
            "error": "read timed out",
        }
        assert spy.commands("merge") == [] and spy.commands("push") == []
        assert origin.tip("fb/billing") == before
        warnings = _annotations(capsys.readouterr().err)
        assert len(warnings) == 1 and warnings[0].startswith("::warning::")
        assert "status read failed" in warnings[0] and "read timed out" in warnings[0]
        self._run_unaffected([], actions)

    def test_unexpected_error_in_the_index_fallback_read_skips_the_default_merge(
        self, tmp_path: Path
    ) -> None:
        origin = _BareOrigin(tmp_path)
        origin.commit_on("main", "main.txt", "main work\n", "main story")
        before = origin.tip("fb/billing")
        stories_root = tmp_path / "stories"
        _keyed_fb_marker(stories_root, "billing", "METH-200")
        client = _comment_client()
        client.get_issue_status.side_effect = KeyError("status")
        # METH-200 is not prefetched, so status_of takes its live fallback read.
        index = StatusIndex(client=client)

        actions: list[SyncAction] = []
        sync_epics(
            discover_epics(stories_root),
            client,
            actions,
            _TEST_SHAPE,
            None,
            origin.work,
            status_index=index,
        )

        fb = _fb_default_actions(actions)
        assert [(a.action, a.details["reason"]) for a in fb] == [
            ("fb_default_merge_skipped", "status read failed")
        ]
        assert origin.tip("fb/billing") == before

    def test_dry_run_records_the_delete_and_keeps_the_branch(self, tmp_path: Path) -> None:
        origin, stories_root = self._setup(tmp_path, "merge")
        before = origin.tip("fb/billing")
        spy = _GitSpy()

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.subprocess.run", spy):
            refusals = self._sweep(origin, stories_root, actions, dry_run=True)

        assert [(a.action, a.details) for a in self._fb_actions(actions)] == [
            ("fb_deleted", {"branch": "fb/billing", "dry_run": True})
        ]
        assert spy.commands("push") == []
        assert origin.tip("fb/billing") == before
        self._run_unaffected(refusals, actions)

    def test_refused_delete_warns_and_the_next_run_retries(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        origin, stories_root = self._setup(tmp_path, "merge")
        hook = origin.origin / "hooks" / "pre-receive"
        hook.write_text("#!/bin/sh\necho 'read-only origin' >&2\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)

        actions: list[SyncAction] = []
        refusals = self._sweep(origin, stories_root, actions)

        fb = self._fb_actions(actions)
        assert [a.action for a in fb] == ["fb_delete_failed"]
        assert fb[0].details["branch"] == "fb/billing"
        assert "[remote rejected]" in fb[0].details["error"]
        assert _origin_has(origin, "fb/billing")
        assert (stories_root / DONE_TIER / "billing").is_dir()
        warnings = _annotations(capsys.readouterr().err)
        assert len(warnings) == 1 and warnings[0].startswith("::warning::")
        assert "fb/billing" in warnings[0]
        self._run_unaffected(refusals, actions)

        # The next run (directory already under done/) retries and deletes.
        hook.unlink()
        retry: list[SyncAction] = []
        self._sweep(origin, stories_root, retry)
        assert [a.action for a in self._fb_actions(retry)] == ["fb_deleted"]
        assert not _origin_has(origin, "fb/billing")

    def test_branch_moved_after_the_ancestry_check_is_not_deleted(self, tmp_path: Path) -> None:
        origin, stories_root = self._setup(tmp_path, "merge")
        late: list[str] = []

        def story_pr_lands_on_the_fb() -> None:
            if not late:
                late.append(origin.commit_on("fb/billing", "late.txt", "late\n", "late merge"))

        spy = _GitSpy(before_push=story_pr_lands_on_the_fb)
        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.subprocess.run", spy):
            refusals = self._sweep(origin, stories_root, actions)

        fb = self._fb_actions(actions)
        assert [a.action for a in fb] == ["fb_delete_failed"]
        assert "stale info" in fb[0].details["error"]
        assert origin.tip("fb/billing") == late[0]
        self._run_unaffected(refusals, actions)

    def test_failed_ancestry_probe_skips_the_epic_and_the_next_run_retries(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        origin, stories_root = self._setup(tmp_path, "squash")
        before = origin.tip("fb/billing")
        spy = _GitSpy(fail_fetch_for="fb/billing")

        actions: list[SyncAction] = []
        with patch(f"{_SYNC_MOD}.subprocess.run", spy):
            refusals = self._sweep(origin, stories_root, actions)

        fb = self._fb_actions(actions)
        assert [a.action for a in fb] == ["fb_probe_failed"]
        assert fb[0].details["branch"] == "fb/billing"
        assert "Could not resolve" in fb[0].details["error"]
        assert spy.commands("push") == []
        assert origin.tip("fb/billing") == before
        assert (stories_root / DONE_TIER / "billing").is_dir()
        warnings = _annotations(capsys.readouterr().err)
        assert len(warnings) == 1 and warnings[0].startswith("::warning::")
        assert "'billing'" in warnings[0] and "Could not resolve" in warnings[0]
        self._run_unaffected(refusals, actions)

        retry: list[SyncAction] = []
        self._sweep(origin, stories_root, retry)
        assert [a.action for a in self._fb_actions(retry)] == ["fb_squash_merged"]
        assert origin.tip("fb/billing") == before

    def test_ancestry_is_tri_state_and_is_merged_stays_boolean(self, tmp_path: Path) -> None:
        origin, _ = self._setup(tmp_path, "merge")
        assert FeatureBranchProbe(origin.work).ancestry("fb/billing") is True
        origin.commit_on("fb/billing", "late.txt", "late\n", "after the close")
        assert FeatureBranchProbe(origin.work).ancestry("fb/billing") is False

        probe = FeatureBranchProbe(origin.work)
        with patch(f"{_SYNC_MOD}.subprocess.run", _GitSpy(fail_fetch_for="fb/billing")):
            assert probe.ancestry("fb/billing") is None
            assert probe.is_merged("fb/billing") is False
        assert "Could not resolve" in probe.ancestry_error("fb/billing")


# ---------------------------------------------------------------------------
# METH-170 — the UPDATE PUT is skipped when the projection is unchanged
# ---------------------------------------------------------------------------

_UNCHANGED_SHAPE = dataclasses.replace(_TEST_SHAPE, cf_story_points="customfield_10200")


def _unchanged_story(**overrides: Any) -> StoryMeta:
    values: dict[str, Any] = {
        "slug": "steady",
        "path": Path("/fake/docs/stories/stories/steady.md"),
        "title": "Steady Story",
        "story_type": "task",
        "labels": ["framework", "sync"],
        "requirements": ["REQ-METH-4.5", "REQ-METH-3.12"],
        "depends_on": [],
        "parent": None,
        "tasks": [],
        "estimate": "8h",
        "jira_key": "METH-7",
        "body": "## Context\n\nFirst block.\n\n## Goal\n\nSecond block\nspans two lines.",
    }
    values.update(overrides)
    return StoryMeta(**values)


def _projected(story: StoryMeta) -> dict[str, Any]:
    fields = build_jira_fields(
        story,
        _UNCHANGED_SHAPE,
        _TEST_REPO_URL,
        Path("/fake"),
        Path("/fake/docs/stories"),
        DEFAULT_PHASE_REGEX,
    )
    return {k: v for k, v in fields.items() if k not in ("project", "issuetype")}


def _as_jira_echoes(projected: dict[str, Any]) -> dict[str, Any]:
    """The ticket's fields as Jira returns them after a save of *projected*."""
    current = dict(projected)
    current["labels"] = list(reversed(projected["labels"]))
    reqs = projected[_UNCHANGED_SHAPE.cf_requirement_ids]
    current[_UNCHANGED_SHAPE.cf_requirement_ids] = ", ".join(reversed(reqs.split(", ")))
    estimate_cf = _UNCHANGED_SHAPE.cf_agent_estimate
    current[estimate_cf] = int(projected[estimate_cf])
    content: list[dict[str, Any]] = []
    for node in projected["description"]["content"]:
        text = node["content"][0]["text"]
        half = len(text) // 2
        content.append(
            {
                "type": "paragraph",
                "content": [
                    {"type": "text", "text": text[:half], "marks": [{"type": "strong"}]},
                    {"type": "text", "text": text[half:]},
                ],
            }
        )
        content.append({"type": "paragraph", "content": []})
    current["description"] = {"type": "doc", "version": 1, "content": content}
    return current


def _unchanged_client(dry_run: bool = False) -> MagicMock:
    client = MagicMock(spec=JiraClient)
    client.dry_run = dry_run
    client.shape = _UNCHANGED_SHAPE
    client.get_issue_links.return_value = []
    return client


def _run_unchanged(
    stories: list[StoryMeta],
    client: MagicMock,
    projections: dict[str, dict[str, Any]] | None,
) -> list[SyncAction]:
    actions: list[SyncAction] = []
    index = StatusIndex(
        statuses={s.jira_key: _UNCHANGED_SHAPE.status_to_do for s in stories if s.jira_key},
        projections=projections,
        client=client,
    )
    run_sync_passes(
        stories,
        {s.slug: s for s in stories},
        client,
        actions,
        _UNCHANGED_SHAPE,
        _TEST_REPO_URL,
        Path("/fake"),
        Path("/fake/docs/stories"),
        DEFAULT_PHASE_REGEX,
        status_index=index,
    )
    return actions


class TestUpdateSkippedWhenProjectionUnchanged:
    def test_identical_projection_records_unchanged_and_issues_no_put(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        story = _unchanged_story()
        client = _unchanged_client()
        current = _as_jira_echoes(_projected(story))

        with caplog.at_level(logging.INFO, logger=_SYNC_MOD):
            actions = _run_unchanged([story], client, {"METH-7": current})

        client.update_issue.assert_not_called()
        assert [a.action for a in actions if a.action in ("update", "unchanged")] == ["unchanged"]
        assert "METH-7: unchanged — no PUT" in caplog.text
        # Transitions and link reconciliation are not gated on the comparison.
        client.transition_issue.assert_called_once()
        client.get_issue_links.assert_called_once_with("METH-7")  # the link prefetch read

    def test_unchanged_story_still_converges_its_epic_parent(self) -> None:
        story = _unchanged_story()
        client = _unchanged_client()
        current = _as_jira_echoes(_projected(story))
        actions: list[SyncAction] = []

        with patch(f"{_SYNC_MOD}._resolve_epic_parent_key", return_value="METH-1"):
            sync_story(
                story,
                {story.slug: story},
                client,
                actions,
                _UNCHANGED_SHAPE,
                _TEST_REPO_URL,
                Path("/fake"),
                Path("/fake/docs/stories"),
                DEFAULT_PHASE_REGEX,
                projection_prefetch={"METH-7": current},
            )

        client.update_issue.assert_not_called()
        client.set_issue_parent.assert_called_once_with("METH-7", "METH-1")
        client.get_issue_links.assert_called_once_with("METH-7")

    def test_one_changed_label_puts_the_full_field_set(self) -> None:
        story = _unchanged_story()
        client = _unchanged_client()
        projected = _projected(story)
        current = _as_jira_echoes(projected)
        current["labels"] = ["framework"]

        actions = _run_unchanged([story], client, {"METH-7": current})

        client.update_issue.assert_called_once()
        key, sent = client.update_issue.call_args.args
        assert key == "METH-7"
        assert sent == projected
        assert [a.action for a in actions if a.action in ("update", "unchanged")] == ["update"]

    def test_whitespace_only_description_difference_is_unchanged(self) -> None:
        story = _unchanged_story()
        client = _unchanged_client()
        projected = _projected(story)
        current = dict(projected)
        current["labels"] = list(projected["labels"])
        reworded = _unchanged_story(
            body="\n\n## Context  \n\n\n\n  First block.\n\n## Goal\n\n"
            "Second block\nspans two lines.\n\n"
        )
        current["description"] = _projected(reworded)["description"]

        actions = _run_unchanged([story], client, {"METH-7": current})

        client.update_issue.assert_not_called()
        assert "unchanged" in [a.action for a in actions]

    def test_substantive_description_change_puts(self) -> None:
        story = _unchanged_story()
        client = _unchanged_client()
        current = _as_jira_echoes(_projected(_unchanged_story(body="## Context\n\nOld words.")))
        current["description"] = _as_jira_echoes(
            _projected(_unchanged_story(body="## Context\n\nOld words."))
        )["description"]

        _run_unchanged([story], client, {"METH-7": current})

        client.update_issue.assert_called_once()

    def test_missing_prefetch_row_puts(self) -> None:
        story = _unchanged_story()
        client = _unchanged_client()

        actions = _run_unchanged([story], client, {"METH-99": {}})

        client.update_issue.assert_called_once()
        assert "unchanged" not in [a.action for a in actions]

    def test_no_projection_prefetch_puts_as_before(self) -> None:
        story = _unchanged_story()
        client = _unchanged_client()

        _run_unchanged([story], client, None)

        client.update_issue.assert_called_once()

    def test_dry_run_reports_updated_and_says_why(self, caplog: pytest.LogCaptureFixture) -> None:
        story = _unchanged_story()
        client = _unchanged_client(dry_run=True)

        with caplog.at_level(logging.INFO, logger=_SYNC_MOD):
            actions = _run_unchanged([story], client, {})

        assert [a.action for a in actions if a.action in ("update", "unchanged")] == ["update"]
        lines = [r.getMessage() for r in caplog.records if "projection prefetch" in r.getMessage()]
        assert len(lines) == 1
        assert "every keyed ticket is reported as updated" in lines[0]


class TestProjectionPrefetch:
    def test_field_ids_come_from_the_shape(self) -> None:
        assert projection_field_ids(_UNCHANGED_SHAPE) == [
            "summary",
            "description",
            "labels",
            "parent",
            _UNCHANGED_SHAPE.cf_story_file,
            _UNCHANGED_SHAPE.cf_requirement_ids,
            _UNCHANGED_SHAPE.cf_agent_estimate,
            "customfield_10200",
        ]

    def test_absent_story_points_field_is_not_requested(self) -> None:
        assert _TEST_SHAPE.cf_story_points is None
        assert all(f is not None for f in projection_field_ids(_TEST_SHAPE))
        assert len(projection_field_ids(_TEST_SHAPE)) == 7

    def test_widened_prefetch_is_one_search_filling_statuses_and_projections(self) -> None:
        client = _unchanged_client()
        cf = _UNCHANGED_SHAPE.cf_story_file
        client.search_project_issue_states.return_value = [
            ("METH-7", "10000", "https://x/a.md", {"summary": "S", cf: "https://x/a.md"}),
        ]

        index = StatusIndex.prefetch(client, projection_fields=["summary", cf])

        client.search_project_issue_states.assert_called_once_with(
            page_size=100, fields=["summary", cf]
        )
        assert index.statuses == {"METH-7": "10000"}
        assert index.story_file_urls == {"METH-7": "https://x/a.md"}
        assert index.projections == {"METH-7": {"summary": "S", cf: "https://x/a.md"}}

    def test_prefetch_search_raises_every_ticket_puts_and_warns_once(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        client = _unchanged_client()
        client.search_project_issue_states.side_effect = [
            requests.ConnectionError("page 2 reset"),
            [("METH-7", "10000", None), ("METH-8", "10000", None)],
        ]
        stories = [_unchanged_story(), _unchanged_story(slug="other", jira_key="METH-8")]

        with patch(f"{_SYNC_MOD}.emit_annotation") as annotate:
            index = StatusIndex.prefetch(client, projection_fields=["summary"])

        # The status read is retried without the projection fields: the run goes on as today.
        assert client.search_project_issue_states.call_args_list[1].kwargs == {"page_size": 100}
        assert index.statuses == {"METH-7": "10000", "METH-8": "10000"}
        assert index.projections is None
        annotate.assert_called_once_with(
            "::warning::projection prefetch failed — every UPDATE will PUT as before: page 2 reset"
        )

        actions: list[SyncAction] = []
        run_sync_passes(
            stories,
            {s.slug: s for s in stories},
            client,
            actions,
            _UNCHANGED_SHAPE,
            _TEST_REPO_URL,
            Path("/fake"),
            Path("/fake/docs/stories"),
            DEFAULT_PHASE_REGEX,
            status_index=index,
        )
        assert client.update_issue.call_count == 2

    def test_partial_page_set_is_discarded(self) -> None:
        client = JiraClient("https://example.invalid", "METH", "token")
        client.shape = _UNCHANGED_SHAPE
        page1 = {
            "issues": [{"key": "METH-7", "fields": {"status": {"id": "10000"}, "summary": "S"}}],
            "nextPageToken": "tok",
            "isLast": False,
        }
        status_only = {
            "issues": [{"key": "METH-7", "fields": {"status": {"id": "10000"}}}],
            "isLast": True,
        }
        with patch.object(
            client, "_post", side_effect=[page1, requests.HTTPError("429"), status_only]
        ):
            with patch(f"{_SYNC_MOD}.emit_annotation"):
                index = StatusIndex.prefetch(client, projection_fields=["summary"])

        assert index.projections is None
        assert index.statuses == {"METH-7": "10000"}


class TestMalformedProjectionPage:
    def test_issue_with_null_fields_degrades_to_status_only(self) -> None:
        client = JiraClient("https://example.invalid", "METH", "token")
        client.shape = _UNCHANGED_SHAPE
        malformed = {"issues": [{"key": "METH-7", "fields": None}], "isLast": True}
        status_only = {
            "issues": [{"key": "METH-7", "fields": {"status": {"id": "10000"}}}],
            "isLast": True,
        }
        with patch.object(client, "_post", side_effect=[malformed, status_only]):
            with patch(f"{_SYNC_MOD}.emit_annotation") as annotate:
                index = StatusIndex.prefetch(client, projection_fields=["summary"])

        annotate.assert_called_once()
        assert index.projections is None
        assert index.statuses == {"METH-7": "10000"}


class TestUnchangedAccounting:
    def test_unchanged_action_is_counted_beside_updated(self) -> None:
        steady = _unchanged_story()
        edited = _unchanged_story(slug="edited", jira_key="METH-8")
        actions = [
            SyncAction(action="unchanged", slug="steady", jira_key="METH-7"),
            SyncAction(action="update", slug="edited", jira_key="METH-8"),
        ]

        outcomes = build_story_accounting(
            {"steady": steady, "edited": edited},
            {"steady", "edited"},
            actions,
            all_mode=True,
        )

        assert {o.slug: o.category for o in outcomes} == {
            "steady": "unchanged",
            "edited": "updated",
        }
        assert "1 updated, 1 unchanged" in accounting_summary_line(outcomes)


class TestProjectionDiffers:
    _REQ = _UNCHANGED_SHAPE.cf_requirement_ids

    def _differs(self, projected: dict[str, Any], current: dict[str, Any]) -> list[str]:
        return projection_differs(projected, current, comma_set_fields=(self._REQ,))

    def test_identical_projection_differs_in_nothing(self) -> None:
        projected = _projected(_unchanged_story())
        assert self._differs(projected, _as_jira_echoes(projected)) == []

    def test_lists_and_comma_joined_fields_compare_as_sets(self) -> None:
        assert self._differs({"labels": ["a", "b"]}, {"labels": ["b", "a"]}) == []
        assert self._differs({"labels": ["a", "b"]}, {"labels": ["a"]}) == ["labels"]
        assert self._differs({self._REQ: "R-1, R-2"}, {self._REQ: "R-2,R-1"}) == []
        assert self._differs({self._REQ: "R-1, R-2"}, {self._REQ: "R-1"}) == [self._REQ]

    def test_none_is_absent_numbers_are_floats_strings_are_stripped(self) -> None:
        assert self._differs({self._REQ: None, "cf_x": None}, {}) == []
        assert self._differs({"cf_n": 8.0, "cf_p": 3}, {"cf_n": 8, "cf_p": 3.0}) == []
        assert self._differs({"cf_n": 8.0}, {"cf_n": 4}) == ["cf_n"]
        assert self._differs({"summary": "Title"}, {"summary": "Title  "}) == []
        assert self._differs({"summary": "Title"}, {"summary": "Other"}) == ["summary"]
        assert self._differs({"cf_x": "value"}, {}) == ["cf_x"]

    def test_parent_compares_by_key(self) -> None:
        current = {"parent": {"id": "1", "key": "METH-1", "fields": {"summary": "p"}}}
        assert self._differs({"parent": {"key": "METH-1"}}, current) == []
        assert self._differs({"parent": {"key": "METH-2"}}, current) == ["parent"]

    def test_description_compares_block_text_not_adf_json(self) -> None:
        projected = {"description": text_to_adf("one\n\ntwo")}
        current = {
            "description": {
                "type": "doc",
                "version": 1,
                "content": [
                    {"type": "paragraph", "content": [{"type": "text", "text": "on"}]},
                    {"type": "paragraph", "content": []},
                ],
            }
        }
        assert self._differs(projected, current) == ["description"]
        current["description"]["content"][0]["content"].append(
            {"type": "text", "text": "e", "marks": [{"type": "em"}]}
        )
        current["description"]["content"].append(
            {"type": "paragraph", "content": [{"type": "text", "text": "two"}]}
        )
        assert self._differs(projected, current) == []
        assert self._differs(projected, {"description": None}) == ["description"]


_MARKDOWNISH = [
    "word",
    "[text](https://example.com/a)",
    "# Heading",
    "- bullet",
    "**bold**",
    "`code`",
    "REQ-METH-4.5",
    "—",
    "  ",
    "\t",
]


def _generated_markdownish_texts() -> list[str]:
    """Deterministic spread of block/line/separator shapes over the markdown-ish tokens."""
    separators = ["\n\n", "\n\n\n", "\n\n  \n\n"]
    pairs = list(itertools.product(_MARKDOWNISH, repeat=2))
    texts = [""]
    for n, (first, second) in enumerate(pairs):
        lines = [f"{first} {second}", second, f"{second}{first}"][: 1 + n % 3]
        block = "\n".join(lines)
        sep = separators[n % len(separators)]
        texts.append(block + sep + texts[-1][: 40 * (n % 4)] + sep * (n % 2))
    return texts


def _block_normalized(text: str) -> str:
    return "\n\n".join(b.strip() for b in text.split("\n\n") if b.strip())


class TestAdfToText:
    def test_round_trip_over_generated_markdownish_text(self) -> None:
        texts = _generated_markdownish_texts()
        assert len(texts) > 100
        for text in texts:
            assert adf_to_text(text_to_adf(text)) == _block_normalized(text), repr(text)

    def test_split_and_marked_text_nodes_concatenate_per_block(self) -> None:
        doc = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [
                        {"type": "text", "text": "See "},
                        {
                            "type": "text",
                            "text": "the story",
                            "marks": [{"type": "link", "attrs": {"href": "https://x"}}],
                        },
                        {"type": "text", "text": " now", "marks": [{"type": "strong"}]},
                        {"type": "hardBreak"},
                        {"type": "text", "text": "second line "},
                    ],
                },
                {"type": "paragraph", "content": []},
                {"type": "paragraph"},
                {"type": "paragraph", "content": [{"type": "text", "text": "  next  "}]},
            ],
        }
        assert adf_to_text(doc) == "See the story now\nsecond line\n\nnext"
        expected = "See the story now\nsecond line\n\nnext"
        assert adf_to_text(doc) == adf_to_text(text_to_adf(expected))

    def test_non_documents_read_as_empty(self) -> None:
        assert adf_to_text(None) == ""
        assert adf_to_text({"type": "doc"}) == ""


class TestAgentAddedStoryRefusals:
    """METH-215 — a story file an agent identity added is refused (REQ-METH-4.5.1)."""

    _IDENTITIES = ["devin-ai-integration\\[bot\\]", "flywheel-loop\\[bot\\]"]
    _PERSON = "Pat Person <pat@example.com>"

    @staticmethod
    def _git(repo: Path, *args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=str(repo), check=True, capture_output=True, text=True
        ).stdout.strip()

    def _repo(self, tmp_path: Path) -> Path:
        self._git(tmp_path, "init", "-q")
        self._git(tmp_path, "config", "user.email", "committer@example.com")
        self._git(tmp_path, "config", "user.name", "Committer")
        return tmp_path

    def _commit(self, repo: Path, author: str, message: str) -> str:
        self._git(repo, "add", "-A")
        self._git(repo, "commit", "-qm", message, "--author", author)
        return self._git(repo, "rev-parse", "HEAD")

    def _add_story(self, repo: Path, slug: str, author: str) -> tuple[Path, str]:
        _write_reconcile_story(repo / "docs" / "stories", slug, jira_key=None, subdir="stories")
        sha = self._commit(repo, author, f"docs(stories): file {slug}")
        return Path("docs/stories/stories") / f"{slug}.md", sha

    def _refusals(self, repo: Path, paths: list[Path]) -> list[tuple[Path, str, str]]:
        from methodology_framework.sync_stories_to_jira import agent_added_story_refusals

        return agent_added_story_refusals(
            paths, Path("docs/stories"), repo_root=repo, identities=self._IDENTITIES
        )

    def test_story_added_by_an_agent_identity_is_refused(self, tmp_path: Path) -> None:
        from methodology_framework.sync_stories_to_jira import agent_added_story_refusals

        repo = self._repo(tmp_path)
        by_name, name_sha = self._add_story(
            repo, "by-name", "flywheel-loop[bot] <loop@users.noreply.github.com>"
        )
        by_email, email_sha = self._add_story(
            repo, "by-email", "Devin <devin-ai-integration[bot]>"
        )
        never_added = Path("docs/stories/stories/never-added.md")

        assert self._refusals(repo, [by_name, by_email, never_added]) == [
            (by_name, name_sha, "flywheel-loop\\[bot\\]"),
            (by_email, email_sha, "devin-ai-integration\\[bot\\]"),
        ]
        no_identities = agent_added_story_refusals(
            [by_name], Path("docs/stories"), repo_root=repo, identities=[]
        )
        assert no_identities == []

    def test_story_moved_between_tiers_by_an_agent_is_not_refused(self, tmp_path: Path) -> None:
        repo = self._repo(tmp_path)
        self._add_story(repo, "moved-story", self._PERSON)
        done = repo / "docs" / "stories" / "done" / "stories"
        done.mkdir(parents=True)
        self._git(repo, "mv", "docs/stories/stories/moved-story.md", "docs/stories/done/stories/")
        self._commit(repo, "flywheel-loop[bot] <loop@users.noreply.github.com>", "retire")

        assert self._refusals(repo, [Path("docs/stories/done/stories/moved-story.md")]) == []

    def test_story_added_by_an_unlisted_bot_is_not_refused(self, tmp_path: Path) -> None:
        repo = self._repo(tmp_path)
        path, _ = self._add_story(
            repo, "factory-story", "repofactory[bot] <factory@users.noreply.github.com>"
        )

        assert self._refusals(repo, [path]) == []

    def test_story_added_by_a_person_is_not_refused(self, tmp_path: Path) -> None:
        repo = self._repo(tmp_path)
        path, _ = self._add_story(repo, "person-story", self._PERSON)

        assert self._refusals(repo, [path]) == []

    def test_refusal_creates_no_ticket_and_fails_the_run(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        repo = self._repo(tmp_path)
        bindings = repo / ".flywheel" / "playbook-bindings.yml"
        bindings.parent.mkdir(parents=True)
        bindings.write_text(
            'AGENT_COMMIT_IDENTITIES: ["devin-ai-integration\\\\[bot\\\\]", '
            '"flywheel-loop\\\\[bot\\\\]"]\n',
            encoding="utf-8",
        )
        self._commit(repo, self._PERSON, "bindings")
        refused, refused_sha = self._add_story(
            repo, "agent-story", "devin-ai-integration[bot] <devin@users.noreply.github.com>"
        )
        self._add_story(repo, "person-story", self._PERSON)
        client = _make_reconcile_client({}, [])

        result, actions = _run_reconcile_main(
            ["--project-key", "CTWR", "--all"], repo, client, monkeypatch
        )

        assert result == 1
        summaries = [call.args[0]["summary"] for call in client.create_issue.call_args_list]
        assert summaries == ["Person Story"]
        assert [a.slug for a in _find_actions(actions, "create")] == ["person-story"]
        err = capsys.readouterr().err
        assert (
            f"Refused {refused.as_posix()}: added in {refused_sha[:7]} by "
            "devin-ai-integration\\[bot\\] — a story's author is a person (REQ-METH-4.5.1); "
            "re-file it from a pull request opened as a person."
        ) in err
