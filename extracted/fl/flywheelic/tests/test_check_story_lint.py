"""Tests for the story lint from METH-99, promoted to enforcing in METH-127.

Fixtures are **producer-built**: every story is derived from the shipped story template
(`methodology/templates/story.md`) with named sections replaced, so a template edit that
moves a heading or a default breaks these tests loudly instead of silently loosening the
lint.
"""

from __future__ import annotations

import logging
import os
import re
import stat
import textwrap
from pathlib import Path, PurePath
from typing import Any, Iterable, cast

import pytest
import yaml

from methodology_framework.check_story_lint import (
    PARSE_RULE_ID,
    R1,
    R2,
    R3,
    R4,
    R5,
    R6,
    R7,
    R8,
    R9,
    R10,
    R11,
    R12,
    R12_PACKAGE_ROOT,
    R13,
    R14,
    R15,
    R16,
    R17,
    R18,
    R19,
    R20,
    RULE_COHORT_FLOORS,
    SYNC_MANAGED_LABELS,
    _section_numbers,
    active_story_files,
    check_cited_sections,
    check_named_code,
    files_bullets,
    lint_stories,
    load_stories,
    main,
    rule_applies,
)
from methodology_framework.flywheel_skeleton import (
    CONSUMER_WORKFLOW_DESTINATIONS,
    SKELETON_INVENTORY,
    TEMPLATE_MAP,
    WRAPPER_DESTINATIONS,
)
from methodology_framework.jira_fields import RESERVED_TRIGGER_LABEL
from methodology_framework.story_model import FEATURE_BRANCH_LABEL
from methodology_framework.story_parser import parse_story_file

REPO_ROOT = Path(__file__).resolve().parents[1]
STORY_TEMPLATE = (REPO_ROOT / "methodology" / "templates" / "story.md").read_text(encoding="utf-8")
WORKFLOWS_DIR = REPO_ROOT / ".github" / "workflows"
TEMPLATE_ROOT = REPO_ROOT / "src" / "methodology_framework" / "templates" / "github_workflows"
REUSABLE_LINT = WORKFLOWS_DIR / "story-lint.yml"
CONSUMER_LINT = TEMPLATE_ROOT / "consumer" / "story-lint.yml"
WRAPPER_LINT = TEMPLATE_ROOT / "wrappers" / "flywheel-story-lint.yml"

REPLAY_AC_ONLY = """
- The consumer replays a duplicate event without double-writing.
- Exit code is 0 on a clean run.
"""

REPLAY_AC_WITH_ORDERING = """
- The consumer replays a duplicate event without double-writing.
- An out-of-order delivery leaves the newer value in place.
"""

SUITE_VALIDATION_NO_FLOOR = """
```bash
python -m pytest tests/test_thing.py -q
```
"""

SUITE_VALIDATION_WITH_FLOOR = """
```bash
# toolchain floor: python >= 3.12 — bootstrap with `uv venv -p 3.12`
python -m pytest tests/test_thing.py -q
```
"""

# R4/R5 fire only at the 1.5.0 cohort floor, so their fixtures carry the current stamp.
R4_R5_COHORT = "1.5.0"

VAGUE_AC = """
- The new check works correctly.
- The operator sees a helpful message.
"""

VAGUE_AC_WITH_ANCHOR = """
- `python -m methodology_framework.check_story_lint` works correctly.
- The operator sees a helpful message.
"""

SLACK_CONTEXT = (
    "The behavior was agreed in "
    "https://invoice-cloud.slack.com/archives/C0123ABCD/p1699999999 — see the thread."
)

CONFLUENCE_CONTEXT = (
    "Registered requirement page: "
    "https://invoicecloud.atlassian.net/wiki/spaces/REQ/pages/1234/Requirements-registry."
)

TRACKER_CONTEXT = (
    "Upstream defect: https://github.com/anthropics/claude-code/issues/67198, tracked in "
    "methodology/vendor-issues.md."
)


DEFAULT_VALIDATION = """
```bash
test -f docs/thing.md
```
"""


def _template_section(heading: str) -> str:
    """The shipped template's own body for ``## <heading>``, verbatim."""
    match = re.search(
        rf"^## {re.escape(heading)}\n(?P<body>.*?)(?=^## )",
        STORY_TEMPLATE,
        re.DOTALL | re.MULTILINE,
    )
    assert match, f"template has no '## {heading}' section"
    return match.group("body")


def _replace_section(text: str, heading: str, body: str) -> str:
    """Replace one ``## <heading>`` section's body, keeping the rest of the template."""
    pattern = re.compile(rf"^## {re.escape(heading)}\n.*?(?=^## )", re.DOTALL | re.MULTILINE)
    assert pattern.search(text), f"template has no '## {heading}' section"
    return pattern.sub(f"## {heading}\n\n{body.strip()}\n\n", text, count=1)


def write_story(
    directory: Path,
    stem: str,
    *,
    templated_under: str | None = "1.3.0",
    depends_on: Iterable[str] = (),
    acceptance_criteria: str | None = None,
    context: str | None = None,
    files: str | None = None,
    validation: str | None = None,
    jira_key: str | None = None,
    requirements: Iterable[str] | None = None,
    regression_test: dict[str, str] | None = None,
) -> Path:
    """Write a story built from the shipped template, with the given sections replaced."""
    text = STORY_TEMPLATE
    text = text.replace(
        "title: <One-line title — becomes the Jira summary>", f"title: {stem} story"
    )
    text = text.replace("depends_on: []", f"depends_on: [{', '.join(depends_on)}]")
    if templated_under is None:
        text = re.sub(r"^templated_under: .*\n", "", text, count=1, flags=re.MULTILINE)
    else:
        text = re.sub(
            r"^templated_under: .*$",
            f"templated_under: {templated_under}",
            text,
            count=1,
            flags=re.MULTILINE,
        )
    if requirements is not None:
        assert re.search(r"^requirements: .*$", text, flags=re.MULTILINE)
        text = re.sub(
            r"^requirements: .*$",
            f"requirements: [{', '.join(requirements)}]",
            text,
            count=1,
            flags=re.MULTILINE,
        )
    if jira_key is not None:
        assert re.search(r"^jira_key: null$", text, flags=re.MULTILINE)
        text = re.sub(
            r"^jira_key: null$", f"jira_key: {jira_key}", text, count=1, flags=re.MULTILINE
        )
    if regression_test is not None:
        declaration = yaml.safe_dump({"regression_test": regression_test})
        text = text.replace("---\n", "---\n" + declaration, 1)
    text = _replace_section(text, "Files", files or f"- `src/{stem}.py` — (new) — the change")
    if acceptance_criteria is not None:
        text = _replace_section(text, "Acceptance criteria", acceptance_criteria)
    if context is not None:
        text = _replace_section(text, "Context", context)
    # R10 is structural, so the template's placeholder Validation would fire on every
    # fixture; stories get one runnable line unless a test supplies its own section.
    text = _replace_section(text, "Validation", validation or DEFAULT_VALIDATION)

    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{stem}.md"
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """An empty repo root with an active and a done story tier."""
    (tmp_path / "docs" / "stories" / "stories").mkdir(parents=True)
    (tmp_path / "docs" / "stories" / "done" / "stories").mkdir(parents=True)
    return tmp_path


def active_tier(repo_root: Path) -> Path:
    return repo_root / "docs" / "stories" / "stories"


def done_tier(repo_root: Path) -> Path:
    return repo_root / "docs" / "stories" / "done" / "stories"


def run_lint(repo_root: Path) -> list[str]:
    return [
        violation.render() for violation in lint_stories(repo_root / "docs" / "stories", repo_root)
    ]


def rules_reported(lines: Iterable[str]) -> list[str]:
    return [line.split(":", 1)[0] for line in lines]


# ---------------------------------------------------------------------------
# Tier scoping — done/ and _-prefixed stories are never scanned
# ---------------------------------------------------------------------------


class TestTierScoping:
    def test_done_tier_and_canceled_stories_are_not_discovered(self, repo: Path) -> None:
        active = write_story(active_tier(repo), "active-story")
        write_story(done_tier(repo), "retired-story")
        write_story(active_tier(repo), "_canceled-story")
        (active_tier(repo) / "README.md").write_text("index\n", encoding="utf-8")

        assert active_story_files(repo / "docs" / "stories") == [active]

    def test_done_tier_violation_is_never_reported(self, repo: Path) -> None:
        write_story(
            done_tier(repo),
            "retired-replay-story",
            acceptance_criteria=REPLAY_AC_ONLY,
            validation=SUITE_VALIDATION_NO_FLOOR,
        )
        assert run_lint(repo) == []

    def test_canceled_story_violation_is_never_reported(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "_parked-replay-story",
            acceptance_criteria=REPLAY_AC_ONLY,
            validation=SUITE_VALIDATION_NO_FLOOR,
        )
        assert run_lint(repo) == []


# ---------------------------------------------------------------------------
# Fail-closed reading
# ---------------------------------------------------------------------------


class TestFailClosed:
    def test_unparseable_story_is_a_violation(self, repo: Path) -> None:
        path = active_tier(repo) / "no-title.md"
        path.write_text("---\ntype: task\n---\n\n# Body only\n", encoding="utf-8")

        lines = run_lint(repo)
        assert rules_reported(lines) == [PARSE_RULE_ID]
        assert "docs/stories/stories/no-title.md" in lines[0]

    def test_broken_frontmatter_is_a_violation(self, repo: Path) -> None:
        path = active_tier(repo) / "broken-frontmatter.md"
        path.write_text("---\ntitle: [unclosed\n---\n\n# Body\n", encoding="utf-8")

        assert rules_reported(run_lint(repo)) == [PARSE_RULE_ID]

    def test_undecodable_story_is_a_violation(self, repo: Path) -> None:
        (active_tier(repo) / "binary.md").write_bytes(b"---\ntitle: \xff\xfe\n---\n")

        assert rules_reported(run_lint(repo)) == [PARSE_RULE_ID]

    @pytest.mark.skipif(os.geteuid() == 0, reason="root reads unreadable files")
    def test_unreadable_story_is_a_violation(self, repo: Path) -> None:
        path = write_story(active_tier(repo), "locked-story")
        path.chmod(stat.S_IWUSR)
        try:
            lines = run_lint(repo)
        finally:
            path.chmod(stat.S_IRUSR | stat.S_IWUSR)

        assert rules_reported(lines) == [PARSE_RULE_ID]
        assert "unreadable" in lines[0]

    def test_missing_stories_root_exits_non_zero(self, repo: Path, capsys: Any) -> None:
        exit_code = main(["--repo-root", str(repo), "--stories-root", "docs/nowhere"])

        assert exit_code == 1
        assert "stories root not found" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# Cohort gating
# ---------------------------------------------------------------------------


class TestCohortGating:
    def _story(self, repo_root: Path, templated_under: str | None) -> Any:
        write_story(active_tier(repo_root), "cohort-story", templated_under=templated_under)
        stories, violations = load_stories(repo_root / "docs" / "stories", repo_root)
        assert violations == []
        assert len(stories) == 1
        return stories[0]

    def test_floors_match_the_appendix(self) -> None:
        assert RULE_COHORT_FLOORS == {
            R1: None,
            R2: "1.2.0",
            R3: "1.3.0",
            R4: "1.5.0",
            R5: "1.5.0",
            R6: None,
            R7: None,
            R8: None,
            R9: "1.7.0",
            R10: None,
            R11: "1.8.0",
            R12: "1.8.0",
            R13: "1.8.0",
            R14: None,
            R15: None,
            R16: "1.9.0",
            R17: "1.9.0",
            R18: "1.9.0",
            R19: None,
            R20: None,
        }

    def test_structural_rule_applies_without_a_stamp(self, repo: Path) -> None:
        assert rule_applies(R1, self._story(repo, None)) is True

    def test_missing_stamp_exempts_gated_rules_and_logs(
        self, repo: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        story = self._story(repo, None)
        with caplog.at_level(logging.INFO, logger="methodology_framework.check_story_lint"):
            assert rule_applies(R2, story) is False
            assert rule_applies(R3, story) is False

        assert "exempt from R2" in caplog.text, "the exemption must be logged, not silent"
        assert "exempt from R3" in caplog.text

    def test_unparseable_stamp_exempts_gated_rules_and_logs(
        self, repo: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        story = self._story(repo, "not-a-version")
        with caplog.at_level(logging.INFO, logger="methodology_framework.check_story_lint"):
            assert rule_applies(R2, story) is False

        assert "not a dotted spec version" in caplog.text

    @pytest.mark.parametrize(
        ("stamp", "r2_applies", "r3_applies"),
        [
            ("1.1.0", False, False),
            ("1.2.0", True, False),
            ("1.3.0", True, True),
            # Semantic, not lexical: "1.10.0" < "1.2.0" as strings, above it as a version.
            ("1.10.0", True, True),
        ],
    )
    def test_floors_are_compared_semantically(
        self, repo: Path, stamp: str, r2_applies: bool, r3_applies: bool
    ) -> None:
        story = self._story(repo, stamp)
        assert rule_applies(R2, story) is r2_applies
        assert rule_applies(R3, story) is r3_applies

    @pytest.mark.parametrize(
        ("stamp", "applies"),
        [("1.4.0", False), ("1.5.0", True), ("1.10.0", True)],
    )
    def test_the_new_rules_start_at_their_own_floor(
        self, repo: Path, stamp: str, applies: bool
    ) -> None:
        story = self._story(repo, stamp)
        assert rule_applies(R4, story) is applies
        assert rule_applies(R5, story) is applies

    def test_missing_stamp_exempts_the_new_rules_and_logs(
        self, repo: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        story = self._story(repo, None)
        with caplog.at_level(logging.INFO, logger="methodology_framework.check_story_lint"):
            assert rule_applies(R4, story) is False
            assert rule_applies(R5, story) is False

        assert "exempt from R4" in caplog.text
        assert "exempt from R5" in caplog.text


# ---------------------------------------------------------------------------
# R2 — replay AC requires an out-of-order AC beside it
# ---------------------------------------------------------------------------


class TestReplayAcRule:
    def test_violating_story_is_reported(self, repo: Path) -> None:
        write_story(active_tier(repo), "replay-story", acceptance_criteria=REPLAY_AC_ONLY)

        lines = run_lint(repo)
        assert lines == [
            "R2: docs/stories/stories/replay-story.md: acceptance criteria mention "
            "replay/idempotency without an out-of-order-delivery criterion beside them "
            '(out-of-order, monotonic or "stale") — methodology/devin-story-format.md '
            '§ "Style notes"'
        ]

    @pytest.mark.parametrize(
        "criteria",
        [
            REPLAY_AC_WITH_ORDERING,
            "- Replay is idempotent.\n- The sequence counter is monotonic.",
            "- Idempotent writes.\n- A stale update is dropped.",
            "- Replaying works.\n- Out of order arrivals are dropped.",
        ],
    )
    def test_conforming_story_is_silent(self, repo: Path, criteria: str) -> None:
        write_story(active_tier(repo), "replay-story", acceptance_criteria=criteria)
        assert run_lint(repo) == []

    def test_story_without_replay_criteria_is_silent(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "plain-story",
            acceptance_criteria="- The CLI exits non-zero on violations.",
        )
        assert run_lint(repo) == []

    def test_pre_cohort_story_is_exempt(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "old-replay-story",
            templated_under="1.1.0",
            acceptance_criteria=REPLAY_AC_ONLY,
        )
        assert run_lint(repo) == []

    def test_unstamped_story_is_exempt(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "unstamped-replay-story",
            templated_under=None,
            jira_key="PROJ-1",
            acceptance_criteria=REPLAY_AC_ONLY,
        )
        assert run_lint(repo) == []


# ---------------------------------------------------------------------------
# R3 — a suite-invoking Validation block states its toolchain floor
# ---------------------------------------------------------------------------


class TestValidationFloorRule:
    def test_violating_story_is_reported(self, repo: Path) -> None:
        write_story(active_tier(repo), "suite-story", validation=SUITE_VALIDATION_NO_FLOOR)

        lines = run_lint(repo)
        assert lines == [
            "R3: docs/stories/stories/suite-story.md: Validation invokes a test suite "
            "without stating its toolchain floor (a floor / requires-python / uv venv / "
            "PYTHONPATH / install-free comment) — story-format 1.3.0 environment leg"
        ]

    @pytest.mark.parametrize(
        "validation",
        [
            SUITE_VALIDATION_WITH_FLOOR,
            "```bash\n# install-free: PYTHONPATH=src python -m pytest -q\npytest -q\n```",
            "```bash\n# requires-python 3.12\nnpm test\n```",
        ],
    )
    def test_conforming_story_is_silent(self, repo: Path, validation: str) -> None:
        write_story(active_tier(repo), "suite-story", validation=validation)
        assert run_lint(repo) == []

    @pytest.mark.parametrize(
        "validation",
        [
            "```bash\nruff check src/\n```",
            "```bash\ndocker compose up -d\n```",
        ],
    )
    def test_block_without_a_suite_invocation_is_silent(self, repo: Path, validation: str) -> None:
        write_story(active_tier(repo), "no-suite-story", validation=validation)
        assert run_lint(repo) == []

    def test_docker_compose_exec_is_a_suite_invocation(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "compose-story",
            validation="```bash\ndocker compose exec api pytest -q\n```",
        )
        assert rules_reported(run_lint(repo)) == [R3]

    def test_pre_cohort_story_is_exempt(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "old-suite-story",
            templated_under="1.2.0",
            validation=SUITE_VALIDATION_NO_FLOOR,
        )
        assert run_lint(repo) == []

    def test_unstamped_story_is_exempt(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "unstamped-suite-story",
            templated_under=None,
            jira_key="PROJ-1",
            validation=SUITE_VALIDATION_NO_FLOOR,
        )
        assert run_lint(repo) == []


# ---------------------------------------------------------------------------
# R4 — a vague AC bullet with no concrete anchor beside it
# ---------------------------------------------------------------------------


class TestAcConcretenessRule:
    def test_violating_story_is_reported(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "vague-story",
            templated_under=R4_R5_COHORT,
            acceptance_criteria=VAGUE_AC,
        )

        lines = run_lint(repo)
        assert lines == [
            "R4: docs/stories/stories/vague-story.md: acceptance criteria bullet is vague "
            "with no concrete anchor beside it (no path, backticked token, command, "
            'number or field name): "works correctly" in "The new check works '
            'correctly." — methodology/devin-story-format.md § "Style notes"'
        ]

    @pytest.mark.parametrize(
        "bullet",
        [
            "- The new check works correctly.",
            "- The new check works as expected.",
            "- The new check behaves as expected.",
            "- The new check handles gracefully.",
            "- The new check gracefully handles whatever the operator throws at it.",
            "- The new check is improved.",
            "- The output looks right.",
            "- The output matches the spec.",
            "- The new check properly reports every offending bullet.",
        ],
    )
    def test_each_named_phrase_is_a_trigger(self, repo: Path, bullet: str) -> None:
        write_story(
            active_tier(repo),
            "vague-story",
            templated_under=R4_R5_COHORT,
            acceptance_criteria=bullet,
        )
        assert rules_reported(run_lint(repo)) == [R4]

    @pytest.mark.parametrize(
        "criteria",
        [
            VAGUE_AC_WITH_ANCHOR,
            "- The CLI exits properly with code 2 on violations.",
            "- `check_story_lint` handles gracefully every story it cannot read.",
            "- The CLI gracefully handles an unreadable story: `PARSE` is reported.",
            "- A malformed story works as expected: src/broken.md is reported as PARSE.",
            "- The sidecar writes templated_under, and works correctly on a rerun.",
        ],
    )
    def test_a_bullet_carrying_an_anchor_is_silent(self, repo: Path, criteria: str) -> None:
        write_story(
            active_tier(repo),
            "anchored-story",
            templated_under=R4_R5_COHORT,
            acceptance_criteria=criteria,
        )
        assert run_lint(repo) == []

    def test_an_anchor_on_the_bullets_second_line_still_counts(self, repo: Path) -> None:
        """A wrapped bullet is one bullet — reading it line-by-line would be a false red."""
        write_story(
            active_tier(repo),
            "wrapped-story",
            templated_under=R4_R5_COHORT,
            acceptance_criteria=(
                "- The lint works correctly when the stories root is missing:\n"
                "  it prints `stories root not found` and exits 1."
            ),
        )
        assert run_lint(repo) == []

    def test_the_clean_template_story_is_silent(self, repo: Path) -> None:
        write_story(active_tier(repo), "clean-story", templated_under=R4_R5_COHORT)
        assert run_lint(repo) == []

    def test_every_offending_bullet_is_named_in_one_entry(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "vague-story",
            templated_under=R4_R5_COHORT,
            acceptance_criteria="- The check works correctly.\n- The output looks right.",
        )

        lines = run_lint(repo)
        assert len(lines) == 1
        assert '"works correctly"' in lines[0]
        assert '"looks right"' in lines[0]

    def test_pre_cohort_story_is_exempt(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "old-vague-story",
            templated_under="1.4.0",
            acceptance_criteria=VAGUE_AC,
        )
        assert run_lint(repo) == []

    def test_unstamped_story_is_exempt(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "unstamped-vague-story",
            templated_under=None,
            jira_key="PROJ-1",
            acceptance_criteria=VAGUE_AC,
        )
        assert run_lint(repo) == []


# ---------------------------------------------------------------------------
# R5 — external sources (§ 3.14: requirements are the sole door)
# ---------------------------------------------------------------------------


class TestExternalSourceRule:
    def test_violating_story_is_reported(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "chat-story",
            templated_under=R4_R5_COHORT,
            context=SLACK_CONTEXT,
        )

        lines = run_lint(repo)
        assert lines == [
            "R5: docs/stories/stories/chat-story.md: story prose cites "
            "unversioned-context external source(s) invoice-cloud.slack.com — "
            "methodology requirements § 3.14 makes registered requirements the sole door "
            "for external context; promote the content into a REQ row, spec section or "
            "decision record and cite that"
        ]

    @pytest.mark.parametrize(
        "url",
        [
            "https://invoice-cloud.slack.com/archives/C1/p2",
            "https://files.slack.com/files-pri/T1-F2/notes.txt",
            "https://teams.microsoft.com/l/message/19:abc/1699",
            "https://invoicecloud.sharepoint.com/sites/team/Shared%20Documents/notes.docx",
            "https://docs.google.com/document/d/abc/edit",
            "https://drive.google.com/file/d/abc/view",
            "https://meet.google.com/abc-defg-hij",
            "https://invoicecloud.zoom.us/rec/share/abc",
            "https://discord.com/channels/1/2",
        ],
    )
    def test_each_denied_host_and_its_subdomains_fire(self, repo: Path, url: str) -> None:
        write_story(
            active_tier(repo),
            "chat-story",
            templated_under=R4_R5_COHORT,
            context=f"Background: {url}",
        )
        assert rules_reported(run_lint(repo)) == [R5]

    @pytest.mark.parametrize(
        "context",
        [
            CONFLUENCE_CONTEXT,
            TRACKER_CONTEXT,
            "Prior art: docs/stories/done/stories/story-lint.md and REQ-3.14.",
            "Upstream source: https://github.com/invoice-cloud/Flywheel/blob/main/README.md.",
            "Spec: https://docs.python.org/3/library/re.html.",
            "Ticket: https://invoicecloud.atlassian.net/browse/METH-113.",
        ],
    )
    def test_versioned_and_citable_referents_are_silent(self, repo: Path, context: str) -> None:
        write_story(
            active_tier(repo),
            "cited-story",
            templated_under=R4_R5_COHORT,
            context=context,
        )
        assert run_lint(repo) == []

    def test_several_hosts_are_named_once_each_in_one_entry(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "chat-story",
            templated_under=R4_R5_COHORT,
            context=(
                "Threads: https://a.slack.com/archives/C1/p2 and "
                "https://a.slack.com/archives/C1/p3, notes at "
                "https://docs.google.com/document/d/abc/edit."
            ),
        )

        lines = run_lint(repo)
        assert len(lines) == 1
        assert "a.slack.com, docs.google.com" in lines[0]

    def test_the_audit_blocks_are_out_of_scan_scope(self, repo: Path) -> None:
        """The router writes an external ``agent_session_url`` into them by design."""
        path = write_story(active_tier(repo), "audited-story", templated_under=R4_R5_COHORT)
        text = path.read_text(encoding="utf-8")
        text = text.replace(
            'agent_session_url: ""',
            'agent_session_url: "https://docs.google.com/document/d/session/edit"',
        )
        text = text.replace(
            'understanding_of_goal: ""',
            'understanding_of_goal: "agreed at https://a.slack.com/archives/C1/p2"',
        )
        path.write_text(text, encoding="utf-8")

        assert run_lint(repo) == []

    def test_pre_cohort_story_is_exempt(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "old-chat-story",
            templated_under="1.4.0",
            context=SLACK_CONTEXT,
        )
        assert run_lint(repo) == []

    def test_unstamped_story_is_exempt(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "unstamped-chat-story",
            templated_under=None,
            jira_key="PROJ-1",
            context=SLACK_CONTEXT,
        )
        assert run_lint(repo) == []


# ---------------------------------------------------------------------------
# R6 — a never-synced story with no templated_under stamp (structural)
# ---------------------------------------------------------------------------


class TestUnstampedNeverSyncedRule:
    def test_unstamped_null_key_story_is_reported(self, repo: Path) -> None:
        write_story(active_tier(repo), "hand-typed-story", templated_under=None)
        lines = run_lint(repo)
        assert rules_reported(lines) == [R6]
        assert "methodology/templates/story.md" in lines[0]

    def test_unstamped_keyed_story_is_not_reported(self, repo: Path) -> None:
        write_story(active_tier(repo), "pre-cohort-story", templated_under=None, jira_key="PROJ-7")
        assert run_lint(repo) == []

    def test_stamped_null_key_story_is_not_reported(self, repo: Path) -> None:
        write_story(active_tier(repo), "templated-story", templated_under="1.6.0")
        assert run_lint(repo) == []

    def test_unparseable_stamp_null_key_story_is_reported(self, repo: Path) -> None:
        write_story(active_tier(repo), "bad-stamp-story", templated_under="not-a-version")
        assert rules_reported(run_lint(repo)) == [R6]

    def test_null_key_exemption_log_names_r6(
        self, repo: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        write_story(active_tier(repo), "hand-typed-story", templated_under=None)
        write_story(active_tier(repo), "pre-cohort-story", templated_under=None, jira_key="PROJ-7")
        with caplog.at_level(logging.INFO, logger="methodology_framework.check_story_lint"):
            run_lint(repo)

        assert (
            "hand-typed-story.md: exempt from R2 — no templated_under stamp "
            "(never synced; R6 reports it)" in caplog.text
        )
        assert (
            "pre-cohort-story.md: exempt from R2 — no templated_under stamp "
            "(pre-cohort story)" in caplog.text
        )


# ---------------------------------------------------------------------------
# R7 — a never-synced story under a closed done/ epic (structural)
# ---------------------------------------------------------------------------


def closed_epic(repo_root: Path, slug: str = "closed-epic") -> Path:
    """A closed epic directory under done/, carrying a keyed marker."""
    directory = repo_root / "docs" / "stories" / "done" / slug
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "PROJ-90.md").write_text(
        "---\ntitle: Closed epic\njira_key: PROJ-90\n---\n\n# Closed epic\n", encoding="utf-8"
    )
    return directory


class TestNeverSyncedUnderDoneEpicRule:
    def test_r7_reports_a_null_key_story_under_a_done_epic(self, repo: Path) -> None:
        write_story(closed_epic(repo), "late-story", templated_under="1.6.0")

        assert run_lint(repo) == [
            "R7: docs/stories/done/closed-epic/late-story.md: never-synced story "
            "(jira_key: null) under a done/ epic — closed epics never create work; "
            "file it under an open epic or flat"
        ]

    def test_r7_ignores_keyed_done_tier_stories(self, repo: Path) -> None:
        write_story(closed_epic(repo), "retired-story", jira_key="PROJ-91")
        write_story(done_tier(repo), "retired-flat-story", jira_key="PROJ-92")
        write_story(
            closed_epic(repo),
            "retired-replay-story",
            jira_key="PROJ-93",
            acceptance_criteria=REPLAY_AC_ONLY,
            validation=SUITE_VALIDATION_NO_FLOOR,
        )

        assert run_lint(repo) == []

    def test_r7_ignores_a_canceled_story_under_a_done_epic(self, repo: Path) -> None:
        write_story(closed_epic(repo), "_dropped-story")

        assert run_lint(repo) == []


# ---------------------------------------------------------------------------
# R8 — depends_on naming a canceled story (structural)
# ---------------------------------------------------------------------------


class TestCanceledDependencyRule:
    def test_r8_reports_a_depends_on_naming_a_canceled_story(self, repo: Path) -> None:
        # The canceled story sits in another tier: slugs match by stem, not by path.
        write_story(done_tier(repo), "_dropped-story", jira_key="PROJ-94")
        write_story(active_tier(repo), "dependent-story", depends_on=["dropped-story"])

        assert run_lint(repo) == [
            "R8: docs/stories/stories/dependent-story.md: depends_on names canceled story "
            "'dropped-story' — the dependency can never resolve; drop or replace it"
        ]

    def test_r8_ignores_an_unresolved_but_not_canceled_slug(self, repo: Path) -> None:
        write_story(active_tier(repo), "dependent-story", depends_on=["companion-pr-story"])

        assert run_lint(repo) == []

    def test_r8_ignores_a_canceled_slug_with_a_live_twin(self, repo: Path) -> None:
        write_story(active_tier(repo), "_refiled-story")
        write_story(active_tier(repo), "refiled-story")
        write_story(active_tier(repo), "dependent-story", depends_on=["refiled-story"])

        assert run_lint(repo) == []


# ---------------------------------------------------------------------------
# R9 — requirements cite ids that resolve in the configured registry
# ---------------------------------------------------------------------------

R9_COHORT = "1.7.0"

REGISTRY_DOC = """# Test requirements

## 3. Principles

### 3.2 Something

```text
# 9.9 a fenced comment is not a heading
```

Prose naming section 7.7 is not a heading either. Literal row: REQ-LIT-04.
"""


def write_registry(repo_root: Path, entries: list[dict[str, str]] | None) -> None:
    """Write a bindings file (with ``REQ_REGISTRY`` when *entries* is not None) and its doc."""
    (repo_root / "docs").mkdir(exist_ok=True)
    (repo_root / "docs" / "requirements.md").write_text(REGISTRY_DOC, encoding="utf-8")
    config: dict[str, Any] = {"playbook_bindings": {"PROJECT_KEY": "PROJ"}}
    if entries is not None:
        config["REQ_REGISTRY"] = entries
    (repo_root / ".flywheel").mkdir(exist_ok=True)
    (repo_root / ".flywheel" / "playbook-bindings.yml").write_text(
        yaml.safe_dump(config, sort_keys=False), encoding="utf-8"
    )


SECTION_ENTRY = {"path": "docs/requirements.md", "mode": "section", "prefix": "REQ-T"}
LITERAL_ENTRY = {"path": "docs/requirements.md", "mode": "literal"}
R9_UNCONFIGURED = "R9: unconfigured — add REQ_REGISTRY to .flywheel/playbook-bindings.yml"


BOLD_CLAUSE_COHORT = "1.8.0"
BOLD_CLAUSE_PATH = "docs/adopter-requirements.md"
BOLD_CLAUSE_SEARCHED = f"{BOLD_CLAUSE_PATH} (section, REQ-X)"
BOLD_CLAUSE_DOC = """# Adopter requirements

**5.2 Conformance to Control Tower.** Control Tower's API contract …

**3.11** Inputs are human-authored.

```text
**9.9** not a clause
```

Prose citing **7.7** mid-line is not a clause.

6.6 An unbolded number at line start is not a clause.
"""


def write_bold_clause_registry(repo_root: Path) -> None:
    """A section-mode registry whose clauses are bold paragraph leaders, not headings."""
    write_registry(repo_root, [{"path": BOLD_CLAUSE_PATH, "mode": "section", "prefix": "REQ-X"}])
    (repo_root / BOLD_CLAUSE_PATH).write_text(BOLD_CLAUSE_DOC, encoding="utf-8")


class TestRequirementsResolveRule:
    def test_r9_reports_an_empty_requirements_list(self, repo: Path) -> None:
        write_registry(repo, [SECTION_ENTRY])
        write_story(active_tier(repo), "empty-reqs", templated_under=R9_COHORT, requirements=[])

        assert run_lint(repo) == [
            "R9: docs/stories/stories/empty-reqs.md: requirements is empty — cite at least one "
            "id from the registry (REQ_REGISTRY in .flywheel/playbook-bindings.yml)"
        ]

    def test_pre_cohort_story_is_exempt_and_logged(
        self, repo: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        write_registry(repo, [SECTION_ENTRY])
        write_story(active_tier(repo), "empty-reqs", templated_under="1.6.0", requirements=[])

        with caplog.at_level(logging.INFO, logger="methodology_framework.check_story_lint"):
            assert run_lint(repo) == []

        assert "docs/stories/stories/empty-reqs.md: exempt from R9" in caplog.text
        assert "below the rule's 1.7.0 floor" in caplog.text

    def test_section_mode_id_resolves_against_a_heading_number(self, repo: Path) -> None:
        write_registry(repo, [SECTION_ENTRY])
        write_story(
            active_tier(repo),
            "cites-section",
            templated_under=R9_COHORT,
            requirements=["REQ-T-3.2"],
        )

        assert run_lint(repo) == []

    def test_section_mode_resolves_a_top_level_section(self, repo: Path) -> None:
        write_registry(repo, [SECTION_ENTRY])
        write_story(
            active_tier(repo), "cites-top", templated_under=R9_COHORT, requirements=["REQ-T-3"]
        )

        assert run_lint(repo) == []

    @pytest.mark.parametrize(
        "requirement",
        [
            "REQ-T-9.9",  # a fenced '# 9.9' line is not a heading
            "REQ-T-7.7",  # a number inside prose is not a heading
            "REQ-T-3.2.1",
            "REQ-X-3.2",  # wrong prefix
        ],
    )
    def test_section_mode_unresolved_id_is_reported(self, repo: Path, requirement: str) -> None:
        write_registry(repo, [SECTION_ENTRY])
        write_story(
            active_tier(repo),
            "cites-missing",
            templated_under=R9_COHORT,
            requirements=[requirement],
        )

        assert run_lint(repo) == [
            f"R9: docs/stories/stories/cites-missing.md: requirement id '{requirement}' resolves "
            "in no configured registry entry (searched: docs/requirements.md (section, REQ-T))"
        ]

    def test_r9_section_mode_resolves_a_bold_clause_leader(self, repo: Path) -> None:
        write_bold_clause_registry(repo)
        write_story(
            active_tier(repo),
            "cites-leaders",
            templated_under=BOLD_CLAUSE_COHORT,
            requirements=["REQ-X-5.2", "REQ-X-3.11"],
        )
        write_story(
            active_tier(repo),
            "cites-fenced",
            templated_under=BOLD_CLAUSE_COHORT,
            requirements=["REQ-X-9.9"],
        )

        assert run_lint(repo) == [
            "R9: docs/stories/stories/cites-fenced.md: requirement id 'REQ-X-9.9' resolves "
            f"in no configured registry entry (searched: {BOLD_CLAUSE_SEARCHED})"
        ]

    @pytest.mark.parametrize(
        "requirement",
        [
            "REQ-X-9.9",  # a bold leader inside a fence is not a clause
            "REQ-X-7.7",  # '**' not at line start is not a clause
            "REQ-X-6.6",  # an unbolded number at line start is not a clause
        ],
    )
    def test_r9_bold_clause_leader_must_open_a_line_outside_a_fence(
        self, repo: Path, requirement: str
    ) -> None:
        write_bold_clause_registry(repo)
        write_story(
            active_tier(repo),
            "cites-non-leader",
            templated_under=BOLD_CLAUSE_COHORT,
            requirements=[requirement],
        )

        assert run_lint(repo) == [
            f"R9: docs/stories/stories/cites-non-leader.md: requirement id '{requirement}' "
            f"resolves in no configured registry entry (searched: {BOLD_CLAUSE_SEARCHED})"
        ]

    def test_r9_flywheel_registry_resolves_its_headings_only(self) -> None:
        text = (REPO_ROOT / "methodology" / "methodology-requirements.md").read_text(
            encoding="utf-8"
        )
        heading_numbers: set[str] = set()
        in_fence = False
        for line in text.splitlines():
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            heading = re.match(r"^#{1,6}\s+(\d+(?:\.\d+)*)\b", line)
            if heading and not in_fence:
                heading_numbers.add(heading.group(1))

        resolved = _section_numbers(text)
        assert len(resolved) == len(heading_numbers)
        assert resolved == heading_numbers

    def test_literal_mode_id_resolves_by_text(self, repo: Path) -> None:
        write_registry(repo, [LITERAL_ENTRY])
        write_story(
            active_tier(repo),
            "cites-literal",
            templated_under=R9_COHORT,
            requirements=["REQ-LIT-04"],
        )

        assert run_lint(repo) == []

    def test_literal_mode_does_not_match_a_longer_token(self, repo: Path) -> None:
        write_registry(repo, [LITERAL_ENTRY])
        write_story(
            active_tier(repo),
            "cites-prefix",
            templated_under=R9_COHORT,
            requirements=["REQ-LIT-0"],
        )

        assert rules_reported(run_lint(repo)) == [R9]

    def test_each_unresolved_id_is_its_own_violation_and_every_entry_is_searched(
        self, repo: Path
    ) -> None:
        write_registry(repo, [SECTION_ENTRY, LITERAL_ENTRY])
        write_story(
            active_tier(repo),
            "cites-mixed",
            templated_under=R9_COHORT,
            requirements=["REQ-T-3.2", "REQ-LIT-04", "REQ-NOPE-1", "REQ-T-8"],
        )

        searched = "docs/requirements.md (section, REQ-T), docs/requirements.md (literal)"
        assert run_lint(repo) == [
            "R9: docs/stories/stories/cites-mixed.md: requirement id 'REQ-NOPE-1' resolves in no "
            f"configured registry entry (searched: {searched})",
            "R9: docs/stories/stories/cites-mixed.md: requirement id 'REQ-T-8' resolves in no "
            f"configured registry entry (searched: {searched})",
        ]

    def test_ids_are_read_from_frontmatter_not_the_body(self, repo: Path) -> None:
        write_registry(repo, [SECTION_ENTRY])
        write_story(
            active_tier(repo),
            "body-only",
            templated_under=R9_COHORT,
            requirements=[],
            context="Implements REQ-T-3.2.",
        )

        assert rules_reported(run_lint(repo)) == [R9]

    @pytest.mark.parametrize("entries", [None, []])
    def test_unconfigured_registry_logs_once_and_fires_nothing(
        self,
        repo: Path,
        caplog: pytest.LogCaptureFixture,
        entries: list[dict[str, str]] | None,
    ) -> None:
        write_registry(repo, entries)
        write_story(active_tier(repo), "empty-one", templated_under=R9_COHORT, requirements=[])
        write_story(
            active_tier(repo),
            "unresolved-two",
            templated_under=R9_COHORT,
            requirements=["REQ-Z-1"],
        )

        with caplog.at_level(logging.INFO, logger="methodology_framework.check_story_lint"):
            assert run_lint(repo) == []

        assert caplog.text.count(R9_UNCONFIGURED) == 1

    def test_missing_bindings_file_is_unconfigured(
        self, repo: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        write_story(active_tier(repo), "empty-reqs", templated_under=R9_COHORT, requirements=[])

        with caplog.at_level(logging.INFO, logger="methodology_framework.check_story_lint"):
            assert run_lint(repo) == []

        assert caplog.text.count(R9_UNCONFIGURED) == 1

    @pytest.mark.parametrize(
        "entry",
        [
            {"path": "docs/requirements.md", "mode": "section"},  # section needs a prefix
            {"path": "docs/requirements.md", "mode": "fuzzy"},
            {"mode": "literal"},
            {"path": "../outside.md", "mode": "literal"},
            {"path": "/etc/passwd", "mode": "literal"},
        ],
    )
    def test_a_malformed_registry_entry_is_a_parse_violation(
        self, repo: Path, entry: dict[str, str]
    ) -> None:
        write_registry(repo, [entry])
        write_story(
            active_tier(repo), "cites", templated_under=R9_COHORT, requirements=["REQ-T-3"]
        )

        lines = run_lint(repo)
        assert rules_reported(lines) == [PARSE_RULE_ID]
        assert lines[0].startswith(
            f"{PARSE_RULE_ID}: .flywheel/playbook-bindings.yml: REQ_REGISTRY"
        )


# ---------------------------------------------------------------------------
# R10 — ## Validation present and not the template placeholder
# ---------------------------------------------------------------------------

R10_REASON = (
    "## Validation is missing or still the template placeholder — a reviewer must have "
    "commands to run"
)

PLACEHOLDER_VALIDATION = """
```bash
# concrete commands a reviewer can run to confirm the story is done
```

Expected: <plain-prose description of expected output>.
"""

ONE_RUNNABLE_LINE = """
```bash
# concrete commands a reviewer can run to confirm the story is done
test -f docs/thing.md
```

Expected: <plain-prose description of expected output>.
"""


def _drop_section(path: Path, heading: str) -> None:
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(rf"^## {re.escape(heading)}\n.*?(?=^## )", re.DOTALL | re.MULTILINE)
    assert pattern.search(text)
    path.write_text(pattern.sub("", text, count=1), encoding="utf-8")


class TestValidationPresentRule:
    def test_r10_reports_a_missing_validation_section(self, repo: Path) -> None:
        path = write_story(
            active_tier(repo), "no-validation", templated_under=None, jira_key="P-1"
        )
        _drop_section(path, "Validation")

        assert run_lint(repo) == [f"R10: docs/stories/stories/no-validation.md: {R10_REASON}"]

    def test_r10_reports_a_comment_only_block_with_placeholder_prose(self, repo: Path) -> None:
        write_story(active_tier(repo), "placeholder", validation=PLACEHOLDER_VALIDATION)

        assert run_lint(repo) == [f"R10: docs/stories/stories/placeholder.md: {R10_REASON}"]

    def test_the_unedited_template_section_is_reported(self, repo: Path) -> None:
        write_story(active_tier(repo), "as-copied", validation=_template_section("Validation"))

        assert run_lint(repo) == [f"R10: docs/stories/stories/as-copied.md: {R10_REASON}"]

    def test_r10_reports_an_empty_section(self, repo: Path) -> None:
        write_story(active_tier(repo), "empty-validation", validation="```bash\n```")

        assert rules_reported(run_lint(repo)) == [R10]

    def test_one_runnable_line_is_silent(self, repo: Path) -> None:
        write_story(active_tier(repo), "runnable", validation=ONE_RUNNABLE_LINE)

        assert run_lint(repo) == []

    def test_r10_is_structural_and_ignores_the_done_tier(self, repo: Path) -> None:
        write_story(
            done_tier(repo), "retired", jira_key="PROJ-1", validation=PLACEHOLDER_VALIDATION
        )
        write_story(
            active_tier(repo),
            "unstamped",
            templated_under=None,
            jira_key="PROJ-2",
            validation=PLACEHOLDER_VALIDATION,
        )

        assert run_lint(repo) == [f"R10: docs/stories/stories/unstamped.md: {R10_REASON}"]


# ---------------------------------------------------------------------------
# R1 — file overlap requires depends_on
# ---------------------------------------------------------------------------

OVERLAPPING_FILES = "- `src/shared/thing.py` — (modified) — the shared edit"


class TestFileOverlapRule:
    def test_overlapping_stories_report_both_sides(self, repo: Path) -> None:
        write_story(active_tier(repo), "story-a", files=OVERLAPPING_FILES)
        write_story(active_tier(repo), "story-b", files=OVERLAPPING_FILES)

        lines = run_lint(repo)
        assert lines == [
            "R1: docs/stories/stories/story-a.md: shares src/shared/thing.py with open "
            "story 'story-b' and neither story's depends_on names the other",
            "R1: docs/stories/stories/story-b.md: shares src/shared/thing.py with open "
            "story 'story-a' and neither story's depends_on names the other",
        ]

    def test_declared_dependency_clears_the_overlap(self, repo: Path) -> None:
        write_story(active_tier(repo), "story-a", files=OVERLAPPING_FILES)
        write_story(active_tier(repo), "story-b", depends_on=["story-a"], files=OVERLAPPING_FILES)
        assert run_lint(repo) == []

    def test_disjoint_stories_are_silent(self, repo: Path) -> None:
        write_story(active_tier(repo), "story-a")
        write_story(active_tier(repo), "story-b")
        assert run_lint(repo) == []

    def test_index_file_bullets_are_exempt(self, repo: Path) -> None:
        index_bullet = "- `docs/README.md` — (modified) — additive index entry"
        write_story(active_tier(repo), "story-a", files=index_bullet)
        write_story(active_tier(repo), "story-b", files=index_bullet)
        assert run_lint(repo) == []

    def test_done_tier_story_is_not_a_pairing_candidate(self, repo: Path) -> None:
        write_story(active_tier(repo), "story-a", files=OVERLAPPING_FILES)
        write_story(done_tier(repo), "story-retired", files=OVERLAPPING_FILES)
        assert run_lint(repo) == []

    def test_executed_story_is_not_a_pairing_candidate(self, repo: Path) -> None:
        """A story whose ``(new)`` file exists in the checkout has been executed."""
        shared = "- `src/shared/new_thing.py` — (new) — the shared new file"
        write_story(active_tier(repo), "story-a", files=shared)
        write_story(active_tier(repo), "story-b", files=shared)
        assert rules_reported(run_lint(repo)) == [R1, R1]

        (repo / "src" / "shared").mkdir(parents=True)
        (repo / "src" / "shared" / "new_thing.py").write_text("done\n", encoding="utf-8")
        assert run_lint(repo) == []

    def test_populated_post_exec_notes_remove_a_story_from_pairing(self, repo: Path) -> None:
        write_story(active_tier(repo), "story-a", files=OVERLAPPING_FILES)
        executed = write_story(active_tier(repo), "story-b", files=OVERLAPPING_FILES)
        executed.write_text(
            executed.read_text(encoding="utf-8").replace("actual_hours: 0", "actual_hours: 3.5"),
            encoding="utf-8",
        )
        assert run_lint(repo) == []

    def test_bullets_without_a_backticked_path_are_ignored(self, repo: Path) -> None:
        prose = "- the shared module (no path named)"
        write_story(active_tier(repo), "story-a", files=prose)
        write_story(active_tier(repo), "story-b", files=prose)
        assert run_lint(repo) == []

    def test_files_bullets_reads_paths_and_new_annotations(self, repo: Path) -> None:
        path = write_story(
            active_tier(repo),
            "story-a",
            files=(
                "- `src/one.py` — (new) — added\n"
                "- `src/two.py` — (modified) — changed\n"
                "- `README.md` — (modified) — index entry"
            ),
        )
        assert files_bullets(path.read_text(encoding="utf-8")) == [
            ("src/one.py", True),
            ("src/two.py", False),
        ]

    def test_overlap_applies_to_unstamped_stories(self, repo: Path) -> None:
        """R1 is structural: it has no cohort floor, so an unstamped story is in scope."""
        write_story(
            active_tier(repo),
            "story-a",
            templated_under=None,
            jira_key="PROJ-1",
            files=OVERLAPPING_FILES,
        )
        write_story(
            active_tier(repo),
            "story-b",
            templated_under=None,
            jira_key="PROJ-2",
            files=OVERLAPPING_FILES,
        )
        assert rules_reported(run_lint(repo)) == [R1, R1]


# ---------------------------------------------------------------------------
# CLI behavior
# ---------------------------------------------------------------------------


class TestCli:
    def test_clean_corpus_exits_zero(self, repo: Path, capsys: Any) -> None:
        write_story(active_tier(repo), "clean-story")

        exit_code = main(["--repo-root", str(repo), "--stories-root", "docs/stories"])

        assert exit_code == 0
        assert "no violations" in capsys.readouterr().out

    def test_violations_exit_non_zero_and_print_every_line(self, repo: Path, capsys: Any) -> None:
        write_story(active_tier(repo), "replay-story", acceptance_criteria=REPLAY_AC_ONLY)
        write_story(active_tier(repo), "suite-story", validation=SUITE_VALIDATION_NO_FLOOR)

        exit_code = main(["--repo-root", str(repo), "--stories-root", "docs/stories"])

        out = capsys.readouterr().out
        assert exit_code == 1
        assert "R2: docs/stories/stories/replay-story.md: " in out
        assert "R3: docs/stories/stories/suite-story.md: " in out
        assert "2 story lint violation(s)" in out

    def test_absolute_stories_root_is_honored(self, repo: Path, capsys: Any) -> None:
        write_story(active_tier(repo), "replay-story", acceptance_criteria=REPLAY_AC_ONLY)

        exit_code = main(
            ["--repo-root", str(repo), "--stories-root", str(repo / "docs" / "stories")]
        )

        assert exit_code == 1
        assert "R2: " in capsys.readouterr().out


# ---------------------------------------------------------------------------
# Workflow file set — METH-99 origin, METH-127 enforcing posture
# ---------------------------------------------------------------------------


def _load(path: Path) -> dict[Any, Any]:
    parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(parsed, dict)
    return parsed


class TestWorkflowFileSet:
    def test_reusable_lint_is_a_workflow_call_with_the_gate_inputs(self) -> None:
        workflow = _load(REUSABLE_LINT)
        inputs = workflow[True]["workflow_call"]["inputs"]
        assert set(inputs) == {
            "stories_dir",
            "advisory",
            "draft",
            "install_from_local",
            "flywheel_version",
        }
        assert inputs["advisory"]["default"] is True, "the lane ships advisory"
        assert inputs["draft"]["type"] == "boolean"
        assert inputs["draft"]["default"] is False
        assert inputs["flywheel_version"]["default"] == ""
        assert workflow["name"] == "Story lint"
        assert workflow["permissions"] == {"contents": "read"}

    def test_reusable_lint_runs_the_cli(self) -> None:
        steps = cast(list[dict[str, Any]], _load(REUSABLE_LINT)["jobs"]["story-lint"]["steps"])
        run_text = "\n".join(str(step.get("run", "")) for step in steps)
        assert "python -m methodology_framework.check_story_lint" in run_text
        assert 'if [ "$status" -ne 0 ] && [ "$ADVISORY" = "true" ]' in run_text
        lint = next(step for step in steps if step.get("name") == "Lint the active story tiers")
        assert lint["env"]["DRAFT"] == "${{ inputs.draft }}"
        assert 'if [ "$DRAFT" = "true" ]; then\n  draft_args+=(--draft)' in lint["run"]
        assert '"${draft_args[@]}" | tee story-lint.out' in lint["run"]

    def test_consumer_caller_delegates_to_the_wrapper(self) -> None:
        workflow = _load(CONSUMER_LINT)
        assert "pull_request" in workflow[True]
        assert workflow["name"] == "Story lint (caller)"
        assert set(workflow[True]["pull_request"]["types"]) == {
            "opened",
            "synchronize",
            "reopened",
            "ready_for_review",
        }
        job = workflow["jobs"]["story-lint"]
        assert job["uses"] == "./.github/workflows/flywheel-story-lint.yml"
        assert job["permissions"] == {"contents": "read"}
        assert job["with"]["draft"] == "${{ github.event.pull_request.draft }}"

    def test_wrapper_guards_the_version_then_calls_the_pinned_reusable(self) -> None:
        workflow = _load(WRAPPER_LINT)
        assert workflow["name"] == "Flywheel story lint wrapper"
        draft = workflow[True]["workflow_call"]["inputs"]["draft"]
        assert draft["type"] == "boolean"
        assert draft["default"] is False
        guard = workflow["jobs"]["version-guard"]
        assert guard["uses"] == "./.github/workflows/flywheel-version-guard.yml"
        assert guard["with"]["wrapper_file"] == ".github/workflows/flywheel-story-lint.yml"
        lint = workflow["jobs"]["story-lint"]
        assert lint["needs"] == "version-guard"
        assert lint["uses"].startswith("invoice-cloud/Flywheel/.github/workflows/story-lint.yml@v")
        assert lint["with"]["install_from_local"] is False
        assert lint["with"]["draft"] == "${{ inputs.draft }}"

    def test_new_files_join_every_skeleton_enumeration(self) -> None:
        wrapper_dest = ".github/workflows/flywheel-story-lint.yml"
        caller_dest = ".github/workflows/story-lint.yml"
        targets = [target for _, target in TEMPLATE_MAP]
        for dest in (wrapper_dest, caller_dest):
            assert dest in SKELETON_INVENTORY
            assert dest in targets
        assert wrapper_dest in WRAPPER_DESTINATIONS, (
            "the wrapper's pin must be stamped by the producer-derived pin tests"
        )
        assert caller_dest not in CONSUMER_WORKFLOW_DESTINATIONS


class TestEnforcingLane:
    def test_flywheel_ci_calls_the_reusable_lint_enforcing(self) -> None:
        job = _load(WORKFLOWS_DIR / "ci.yml")["jobs"]["story-lint"]
        assert job["uses"] == "./.github/workflows/story-lint.yml"
        assert job["with"]["advisory"] is False
        assert job["with"]["install_from_local"] is True
        assert job["with"]["draft"] == "${{ github.event.pull_request.draft }}"

    def test_flywheel_ci_adds_readiness_to_its_existing_pr_and_push_triggers(self) -> None:
        workflow = _load(WORKFLOWS_DIR / "ci.yml")
        assert workflow["name"] == "CI"
        triggers = workflow[True]
        assert triggers["push"] == {"branches": ["main", "fb/**"]}
        assert triggers["pull_request"]["branches"] == ["main", "fb/**"]
        assert set(triggers["pull_request"]["types"]) == {
            "opened",
            "synchronize",
            "reopened",
            "ready_for_review",
        }

    def test_lane_is_not_wired_into_the_required_lint_test_job(self) -> None:
        """Docs-only PRs skip the heavy lane, so it cannot gate story filing.
        Reading stories there failed unrelated code PRs (#454/#455) on defects
        they could not touch."""
        required_job = _load(WORKFLOWS_DIR / "ci.yml")["jobs"]["lint-typecheck-test"]
        run_text = "\n".join(
            str(step.get("run", "")) for step in cast(list[dict[str, Any]], required_job["steps"])
        )
        assert "check_story_lint" not in run_text


# ---------------------------------------------------------------------------
# R11 — a § "<text>" citation resolves to a heading in the cited .md file
# ---------------------------------------------------------------------------

GUIDE_PATH = "methodology/guide.md"
GUIDE_TEXT = """# Guide

## Known heading — with a dash

```markdown
## Fenced heading
```

### Second   heading
"""


def r11_r12_lines(repo_root: Path) -> list[str]:
    return [line for line in run_lint(repo_root) if line.startswith(("R11:", "R12:"))]


def write_guide(repo_root: Path) -> None:
    guide = repo_root / GUIDE_PATH
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text(GUIDE_TEXT, encoding="utf-8")


def cite(repo_root: Path, context: str, *, templated_under: str = "1.8.0") -> list[str]:
    write_guide(repo_root)
    write_story(active_tier(repo_root), "citer", templated_under=templated_under, context=context)
    return r11_r12_lines(repo_root)


class TestCitedSectionRule:
    def test_one_character_off_heading_fires(self, repo: Path) -> None:
        lines = cite(repo, f'See `{GUIDE_PATH}` § "Known heading — with a dsah" for the rule.')
        assert lines == [
            f'R11: docs/stories/stories/citer.md: section "Known heading — with a dsah" not '
            f"found in {GUIDE_PATH} — cite the heading verbatim or fix the path"
        ]

    def test_exact_heading_is_silent(self, repo: Path) -> None:
        assert cite(repo, f'See `{GUIDE_PATH}` § "Known heading — with a dash".') == []

    def test_case_is_significant(self, repo: Path) -> None:
        assert rules_reported(cite(repo, f'`{GUIDE_PATH}` § "known heading — with a dash"')) == [
            R11
        ]

    def test_fenced_heading_in_the_cited_file_does_not_count(self, repo: Path) -> None:
        assert rules_reported(cite(repo, f'`{GUIDE_PATH}` § "Fenced heading"')) == [R11]

    def test_no_md_path_in_the_unit_is_silent(self, repo: Path) -> None:
        context = f'`{GUIDE_PATH}` is the guide.\n\nIts § "Nonexistent heading" applies.'
        assert cite(repo, context) == []

    def test_placeholder_text_is_silent(self, repo: Path) -> None:
        context = f'`{GUIDE_PATH}` § "Known …" and `{GUIDE_PATH}` § "<heading>" are templates.'
        assert cite(repo, context) == []

    def test_wrapped_citation_matches_after_whitespace_collapse(self, repo: Path) -> None:
        context = (
            f'- See `{GUIDE_PATH}` § "Known heading —\n  with a dash" and § "Second heading".'
        )
        assert cite(repo, context) == []

    def test_nearest_preceding_path_is_the_referent(self, repo: Path) -> None:
        (repo / "other.md").write_text("# Other\n", encoding="utf-8")
        context = f'`other.md` then `{GUIDE_PATH}` § "Known heading — with a dash".'
        assert cite(repo, context) == []

    def test_missing_file_fires_with_the_missing_file_reason(self, repo: Path) -> None:
        lines = cite(repo, '`methodology/gone.md` § "Anything"')
        assert lines == [
            "R11: docs/stories/stories/citer.md: cited file methodology/gone.md does not exist"
        ]

    def test_fenced_citations_in_the_story_are_silent(self, repo: Path) -> None:
        context = f'```text\n`{GUIDE_PATH}` § "Nope"\n```'
        assert cite(repo, context) == []


# ---------------------------------------------------------------------------
# R12 — a backticked module.name in an AC bullet exists at the base
# ---------------------------------------------------------------------------

WIDGET_SOURCE = """import os

LIMIT = 3
NAME: str = "widget"
FIRST, SECOND = 1, 2


def build(size: int) -> int:
    def nested() -> int:
        return size
    return nested()


async def fetch() -> None:
    return None


class Gadget:
    def method(self) -> None:
        return None
"""


def name_code(
    repo_root: Path,
    acceptance_criteria: str,
    *,
    files: str | None = None,
    templated_under: str = "1.8.0",
    tier: Path | None = None,
) -> list[str]:
    package = repo_root / R12_PACKAGE_ROOT
    package.mkdir(parents=True, exist_ok=True)
    (package / "widget.py").write_text(WIDGET_SOURCE, encoding="utf-8")
    write_story(
        tier or active_tier(repo_root),
        "namer",
        templated_under=templated_under,
        acceptance_criteria=acceptance_criteria,
        files=files,
    )
    return r11_r12_lines(repo_root)


class TestNamedCodeRule:
    def test_package_root_constant(self) -> None:
        assert R12_PACKAGE_ROOT == PurePath("src") / "methodology_framework"

    def test_file_name_tokens_are_silent(self, repo: Path) -> None:
        criteria = "- `check_story_lint.py` and `pyproject.toml` and `widget.py` are read."
        assert name_code(repo, criteria) == []

    def test_undefined_function_fires(self, repo: Path) -> None:
        lines = name_code(repo, "- `widget.assemble(size)` returns the size.")
        assert lines == [
            "R12: docs/stories/stories/namer.md: widget.assemble is not defined in "
            "src/methodology_framework/widget.py — name the function the module has, "
            "or mark it new"
        ]

    def test_nested_and_method_names_are_not_top_level(self, repo: Path) -> None:
        assert rules_reported(name_code(repo, "- `widget.nested()` and `widget.method`")) == [
            R12,
            R12,
        ]

    def test_defined_names_are_silent(self, repo: Path) -> None:
        criteria = (
            "- `widget.build(size)`, `widget.fetch()`, `widget.Gadget`, `widget.LIMIT`,\n"
            "  `widget.NAME` and `widget.SECOND` exist."
        )
        assert name_code(repo, criteria) == []

    def test_new_prefix_is_silent(self, repo: Path) -> None:
        assert name_code(repo, "- New `widget.assemble()` and new `widget.other` exist.") == []

    def test_new_files_entry_is_silent(self, repo: Path) -> None:
        files = "- `src/methodology_framework/widget.py` — (new) — the module"
        assert name_code(repo, "- `widget.assemble()` exists.", files=files) == []

    def test_missing_module_file_is_silent(self, repo: Path) -> None:
        assert name_code(repo, "- `ghost.assemble()` exists.") == []

    def test_only_acceptance_criteria_are_read(self, repo: Path) -> None:
        write_story(
            active_tier(repo),
            "context-namer",
            templated_under="1.8.0",
            context="`widget.assemble()` is mentioned in context only.",
        )
        assert name_code(repo, "- `widget.build()` exists.") == []

    def test_absent_package_logs_inactive_once(
        self, repo: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        write_story(active_tier(repo), "a", templated_under="1.8.0")
        write_story(active_tier(repo), "b", templated_under="1.8.0")
        with caplog.at_level(logging.INFO, logger="methodology_framework.check_story_lint"):
            run_lint(repo)
        inactive = "R12: no package at src/methodology_framework — rule inactive"
        assert [r.getMessage() for r in caplog.records].count(inactive) == 1


class TestReferentRuleScoping:
    def test_pre_1_8_0_story_is_silent(self, repo: Path) -> None:
        assert cite(repo, '`methodology/gone.md` § "Anything"', templated_under="1.7.0") == []
        assert name_code(repo, "- `widget.assemble()`", templated_under="1.7.0") == []

    def test_done_tier_story_is_silent(self, repo: Path) -> None:
        assert name_code(repo, "- `widget.assemble()`", tier=done_tier(repo)) == []
        write_story(done_tier(repo), "citer", templated_under="1.8.0", context='`x/gone.md` § "A"')
        assert r11_r12_lines(repo) == []

    def test_live_corpus_is_clean_under_lint(self) -> None:
        assert r11_r12_lines(REPO_ROOT) == []

    def test_live_corpus_is_clean_ungated(self) -> None:
        stories, violations = load_stories(REPO_ROOT / "docs" / "stories", REPO_ROOT)
        assert violations == []
        active = REPO_ROOT / "docs" / "stories" / "stories"
        found = [
            violation.render()
            for story in stories
            if story.path.parent == active
            for violation in check_cited_sections(story, REPO_ROOT)
            + check_named_code(story, REPO_ROOT)
        ]
        assert found == []


# ---------------------------------------------------------------------------
# R13 — in-repo CLI Validation lines carry the flags this repo needs
# ---------------------------------------------------------------------------

BODY_DEFAULT = "methodology/playbooks/router-base.body.md"
BINDINGS_DEFAULT = ".flywheel/playbook-bindings.yml"


def lines_for(repo_root: Path, rule_id: str) -> list[str]:
    return [line for line in run_lint(repo_root) if line.startswith(f"{rule_id}:")]


def validate_with(repo_root: Path, command: str, *, templated_under: str = "1.8.0") -> list[str]:
    validation = f"```bash\n# toolchain floor: requires-python >=3.12\n{command}\n```\n"
    write_story(
        active_tier(repo_root), "runner", templated_under=templated_under, validation=validation
    )
    return lines_for(repo_root, R13)


def touch(repo_root: Path, relative: str) -> None:
    path = repo_root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x\n", encoding="utf-8")


class TestValidationCliRule:
    BARE = "python -m methodology_framework.build_playbook --check"

    def test_neither_default_lists_body_then_bindings(self, repo: Path) -> None:
        assert validate_with(repo, self.BARE) == [
            "R13: docs/stories/stories/runner.md: Validation invokes build_playbook without "
            f"--body (default {BODY_DEFAULT} does not exist in this repo), "
            f"--bindings (default {BINDINGS_DEFAULT} does not exist in this repo)"
        ]

    def test_only_bindings_present_lists_body_alone(self, repo: Path) -> None:
        touch(repo, BINDINGS_DEFAULT)
        assert validate_with(repo, self.BARE) == [
            "R13: docs/stories/stories/runner.md: Validation invokes build_playbook without "
            f"--body (default {BODY_DEFAULT} does not exist in this repo)"
        ]

    def test_both_defaults_present_is_silent(self, repo: Path) -> None:
        touch(repo, BODY_DEFAULT)
        touch(repo, BINDINGS_DEFAULT)
        assert validate_with(repo, self.BARE) == []

    @pytest.mark.parametrize("prefix", ["python -m", ".venv/bin/python -m", "python3 -m"])
    def test_explicit_flags_are_silent_regardless(self, repo: Path, prefix: str) -> None:
        command = (
            f"{prefix} methodology_framework.build_playbook --body b.md --bindings c.yml --check"
        )
        assert validate_with(repo, command) == []

    def test_interpreter_prefixes_all_fire(self, repo: Path) -> None:
        command = ".venv/bin/python -m methodology_framework.build_playbook --check"
        assert rules_reported(validate_with(repo, command)) == [R13]

    def test_bootstrap_jira_names_required_flags_in_order(self, repo: Path) -> None:
        command = "python -m methodology_framework.bootstrap_jira --export x"
        assert validate_with(repo, command) == [
            "R13: docs/stories/stories/runner.md: Validation invokes bootstrap_jira without "
            "--project-key, --jira-host"
        ]

    def test_bootstrap_jira_with_its_flags_is_silent(self, repo: Path) -> None:
        command = (
            "python -m methodology_framework.bootstrap_jira --project-key METH "
            "--jira-host=x.atlassian.net"
        )
        assert validate_with(repo, command) == []

    def test_one_violation_per_line(self, repo: Path) -> None:
        command = f"{self.BARE}\n{self.BARE} --verbose"
        assert rules_reported(validate_with(repo, command)) == [R13, R13]

    def test_comment_and_untokenizable_lines_are_silent(self, repo: Path) -> None:
        command = f"# {self.BARE}\npython -m methodology_framework.build_playbook 'unclosed"
        assert validate_with(repo, command) == []

    def test_pre_1_8_0_story_is_silent(self, repo: Path) -> None:
        assert validate_with(repo, self.BARE, templated_under="1.7.0") == []


# ---------------------------------------------------------------------------
# R14 — one jira_key per story file, every tier
# ---------------------------------------------------------------------------


class TestDuplicateKeyRule:
    def test_fires_once_on_the_lexically_first_path(self, repo: Path) -> None:
        write_story(active_tier(repo), "beta", jira_key="METH-9")
        write_story(active_tier(repo), "alpha", jira_key="METH-9")
        assert lines_for(repo, R14) == [
            "R14: docs/stories/stories/alpha.md: jira_key METH-9 is also carried by "
            "docs/stories/stories/beta.md — one file per ticket; retire or re-key the duplicates"
        ]

    def test_null_key_never_participates(self, repo: Path) -> None:
        write_story(active_tier(repo), "alpha", jira_key="METH-9")
        write_story(active_tier(repo), "beta")
        assert lines_for(repo, R14) == []

    def test_done_tier_file_counts(self, repo: Path) -> None:
        write_story(active_tier(repo), "alpha", jira_key="METH-9")
        write_story(done_tier(repo), "retired", jira_key="METH-9")
        assert lines_for(repo, R14) == [
            "R14: docs/stories/done/stories/retired.md: jira_key METH-9 is also carried by "
            "docs/stories/stories/alpha.md — one file per ticket; retire or re-key the duplicates"
        ]

    def test_canceled_file_counts_and_three_files_list_two_others(self, repo: Path) -> None:
        write_story(active_tier(repo), "alpha", jira_key="METH-9")
        write_story(active_tier(repo), "_canceled", jira_key="METH-9")
        write_story(done_tier(repo), "retired", jira_key="METH-9")
        assert lines_for(repo, R14) == [
            "R14: docs/stories/done/stories/retired.md: jira_key METH-9 is also carried by "
            "docs/stories/stories/_canceled.md, docs/stories/stories/alpha.md — one file per "
            "ticket; retire or re-key the duplicates"
        ]

    def test_not_gated_on_a_pre_cohort_story(self, repo: Path) -> None:
        write_story(active_tier(repo), "alpha", jira_key="METH-9", templated_under="1.0.0")
        write_story(active_tier(repo), "beta", jira_key="METH-9", templated_under=None)
        assert rules_reported(lines_for(repo, R14)) == [R14]

    def test_live_corpus_reports_no_r13_r14_r15(self) -> None:
        assert [
            line for line in run_lint(REPO_ROOT) if line.startswith(("R13:", "R14:", "R15:"))
        ] == []


# ---------------------------------------------------------------------------
# R15 — no sync-managed or reserved label in labels:
# ---------------------------------------------------------------------------


def label_story(repo_root: Path, labels: list[str], *, templated_under: str = "1.8.0") -> None:
    path = write_story(active_tier(repo_root), "labeled", templated_under=templated_under)
    rendered = ", ".join(f'"{label}"' for label in labels)
    text = re.sub(r"^labels: .*$", f"labels: [{rendered}]", path.read_text(), flags=re.M)
    path.write_text(text, encoding="utf-8")


class TestManagedLabelRule:
    FIRING = ["feature-branch", "Feature-Branch", "devin", "Devin", "DEVIN", "!meth-router"]

    def test_constant_is_the_sync_stamped_label(self) -> None:
        assert SYNC_MANAGED_LABELS == ("feature-branch",)
        assert FEATURE_BRANCH_LABEL in SYNC_MANAGED_LABELS
        assert RESERVED_TRIGGER_LABEL == "devin"

    def test_managed_and_reserved_labels_fire_one_per_label(self, repo: Path) -> None:
        label_story(repo, [*self.FIRING, "framework", "devin-integration"])
        assert lines_for(repo, R15) == sorted(
            f"R15: docs/stories/stories/labeled.md: label '{label}' is sync-managed — the "
            "sync strips it every run; remove it from labels:"
            for label in self.FIRING
        )

    def test_topic_labels_and_prefix_matches_are_silent(self, repo: Path) -> None:
        label_story(repo, ["framework", "devin-integration"])
        assert lines_for(repo, R15) == []

    def test_not_gated_on_a_pre_cohort_story(self, repo: Path) -> None:
        label_story(repo, ["feature-branch"], templated_under="1.0.0")
        assert rules_reported(lines_for(repo, R15)) == [R15]

    def test_done_tier_story_is_not_judged(self, repo: Path) -> None:
        path = write_story(done_tier(repo), "retired", jira_key="METH-1")
        text = re.sub(r"^labels: .*$", "labels: [feature-branch]", path.read_text(), flags=re.M)
        path.write_text(text, encoding="utf-8")
        assert lines_for(repo, R15) == []


TEST_STORY_RULES = {R16, R17, R18, R19}


def write_test_story_bindings(repo: Path, mode: str | None, folder: str | None = "tests") -> None:
    path = repo / ".flywheel" / "playbook-bindings.yml"
    path.parent.mkdir(exist_ok=True)
    bindings = {"TEST_FOLDER": folder} if folder is not None else {}
    if mode is not None:
        bindings["TEST_STORY_MODE"] = mode
    if mode == "run":
        bindings["RUNWAY_SUITE_LANE"] = "example/suite/.github/workflows/run.yml@v1"
    path.write_text(yaml.safe_dump(bindings), encoding="utf-8")


def write_feature(repo: Path, relative: str, text: str) -> Path:
    path = repo / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text).lstrip(), encoding="utf-8")
    return path


def write_outline(directory: Path, stem: str = "outline", **kwargs: Any) -> Path:
    path = write_story(
        directory,
        stem,
        templated_under=kwargs.pop("templated_under", "1.9.0"),
        validation=_template_section("Validation"),
        **kwargs,
    )
    text = path.read_text(encoding="utf-8").replace("---\n", "---\nauthoring_stage: outline\n", 1)
    path.write_text(
        _replace_section(text, "Goal", "Enable draft story authoring."), encoding="utf-8"
    )
    return path


class TestDraftOutlines:
    @pytest.mark.parametrize(
        ("raw", "value"),
        [(None, None), ("null", None), ("outline", "outline"), ("''", ""), ("true", True)],
    )
    def test_shared_metadata_preserves_key_presence(
        self, repo: Path, raw: str | None, value: object
    ) -> None:
        story = write_outline(active_tier(repo))
        replacement = "" if raw is None else f"authoring_stage: {raw}\n"
        story.write_text(
            story.read_text(encoding="utf-8").replace("authoring_stage: outline\n", replacement),
            encoding="utf-8",
        )
        meta = parse_story_file(story)
        assert meta.has_authoring_stage is (raw is not None)
        assert meta.authoring_stage == value

    @pytest.mark.parametrize(
        "invalid", ["null", "''", "finished", "Outline", "true", "42", "[outline]"]
    )
    def test_invalid_stage_is_not_exempt(self, repo: Path, invalid: str) -> None:
        story = write_outline(active_tier(repo))
        story.write_text(
            story.read_text(encoding="utf-8").replace(
                "authoring_stage: outline", f"authoring_stage: {invalid}"
            ),
            encoding="utf-8",
        )
        findings = lint_stories(repo / "docs/stories", repo, draft=True)
        assert {finding.rule_id for finding in findings} == {R10, R20}
        assert all(finding.path == story.relative_to(repo).as_posix() for finding in findings)

    @pytest.mark.parametrize(
        ("tier", "stem", "stamp"),
        [
            ("stories", "outline", "1.9.0"),
            ("stories", "outline", "1.0.0"),
            ("stories", "outline", None),
            ("stories", "_outline", None),
            ("done/stories", "outline", None),
        ],
    )
    def test_guard_names_stories_in_every_tier_regardless_of_stamp(
        self, repo: Path, tier: str, stem: str, stamp: str | None
    ) -> None:
        root = repo / "docs/stories"
        story = write_outline(root / tier, stem, templated_under=stamp, jira_key="METH-123")
        assert lint_stories(root, repo, draft=True) == []
        findings = lint_stories(root, repo)
        guard = [finding for finding in findings if finding.rule_id == R20]
        assert len(guard) == 1
        assert guard[0].path == story.relative_to(repo).as_posix()
        assert "only allowed in draft pull requests" in guard[0].reason

    def test_inactive_guard_accepts_the_same_frontmatter_delimiter_as_the_parser(
        self, repo: Path
    ) -> None:
        story = done_tier(repo) / "outline.md"
        story.write_text("---  \ntitle: Outline\nauthoring_stage: null\n---\n", encoding="utf-8")
        assert parse_story_file(story).has_authoring_stage
        for draft in (False, True):
            findings = lint_stories(repo / "docs/stories", repo, draft=draft)
            assert [(f.rule_id, f.path) for f in findings] == [
                (R20, story.relative_to(repo).as_posix())
            ]

    @pytest.mark.parametrize("marked", [False, True])
    def test_cli_draft_flag_and_finished_story_keep_their_own_behavior(
        self, repo: Path, capsys: Any, marked: bool
    ) -> None:
        write_test_story_bindings(repo, "rules", "scenarios")
        (repo / "scenarios").mkdir()
        regression = {"kind": "unit", "path": "tests/test_thing.py", "name": "test_thing"}
        if marked:
            write_outline(active_tier(repo), regression_test=regression)
        else:
            write_story(
                active_tier(repo),
                "ordinary",
                templated_under="1.9.0",
                validation=_template_section("Validation"),
                regression_test=regression,
            )
        args = ["--repo-root", str(repo)]
        assert main(args) == 1
        normal = capsys.readouterr().out
        assert "R10:" in normal
        assert "R18:" in normal
        assert ("R20:" in normal) is marked
        assert main([*args, "--draft"]) == (0 if marked else 1)
        draft = capsys.readouterr().out
        assert draft == ("Story lint: no violations.\n" if marked else normal)

    @pytest.mark.parametrize("stamp", ["1.0.0", "1.9.0"])
    def test_written_sections_keep_scope_and_cohort(self, repo: Path, stamp: str) -> None:
        write_test_story_bindings(repo, "rules", "scenarios")
        (repo / "scenarios").mkdir()
        files = "- `src/thing.py` — (modified)\n- `scenarios/thing.feature` — (modified)"
        outline = write_outline(active_tier(repo), templated_under=stamp, files=files)
        write_story(active_tier(repo), "other", files=files)
        outline.write_text(
            _replace_section(
                outline.read_text(encoding="utf-8"),
                "Goal",
                'Document `docs/missing.md` § "Missing heading". ' + SLACK_CONTEXT,
            ),
            encoding="utf-8",
        )
        findings = lint_stories(repo / "docs/stories", repo, draft=True)
        expected = {R1, R5, R11, R16} if stamp == "1.9.0" else {R1}
        assert {f.rule_id for f in findings if f.path.endswith("/outline.md")} == expected

    def test_all_section_specific_rules_are_exempt(self, repo: Path) -> None:
        write_test_story_bindings(repo, "rules", "scenarios")
        (repo / "scenarios").mkdir()
        package = repo / R12_PACKAGE_ROOT
        package.mkdir(parents=True)
        (package / "thing.py").touch()
        outline = write_outline(
            active_tier(repo),
            acceptance_criteria=(
                "- Replay works correctly.\n"
                "- Reference `thing.missing_behavior`.\n"
                "- Verify the behavior.\n\nScenario: Unrelated"
            ),
            regression_test={"kind": "unit", "path": "tests/test_thing.py", "name": "test_thing"},
        )
        outline.write_text(
            _replace_section(
                outline.read_text(encoding="utf-8"),
                "Validation",
                SUITE_VALIDATION_NO_FLOOR
                + "\n```bash\npython -m methodology_framework.bootstrap_jira\n```",
            ),
            encoding="utf-8",
        )
        root = repo / "docs/stories"
        assert {f.rule_id for f in lint_stories(root, repo)} == {
            R2,
            R3,
            R4,
            R12,
            R13,
            R17,
            R18,
            R20,
        }
        assert lint_stories(root, repo, draft=True) == []


class TestTestStoryLint:
    @pytest.mark.parametrize(
        ("mode", "cohort", "expected"),
        [
            ("rules", "1.9.0", TEST_STORY_RULES),
            ("run", "1.10.0", TEST_STORY_RULES),
            ("rules", "1.8.0", {R19}),
            ("rules", None, {R19}),
            (None, "1.9.0", set()),
            ("off", "1.9.0", set()),
        ],
    )
    def test_modes_and_cohort(
        self,
        repo: Path,
        caplog: pytest.LogCaptureFixture,
        mode: str | None,
        cohort: str | None,
        expected: set[str],
    ) -> None:
        caplog.set_level(logging.INFO)
        write_test_story_bindings(repo, mode)
        write_story(
            active_tier(repo),
            "mixed",
            jira_key="METH-1",
            templated_under=cohort,
            files="- `tests/login.feature`\n- `src/login.py`",
        )
        story = write_story(
            active_tier(repo),
            "code",
            jira_key="METH-2",
            templated_under=cohort,
            acceptance_criteria="Scenario: Locked account",
            regression_test={"kind": "unit", "path": "src/test_code.py", "name": "test_login"},
        )
        _drop_section(story, "Validation")
        write_feature(
            repo,
            "tests/login.feature",
            """
            Feature: Login
              @blocked
              Scenario: Locked account
        """,
        )

        rules = rules_reported(run_lint(repo))
        assert TEST_STORY_RULES.intersection(rules) == expected
        assert R10 in rules
        assert caplog.messages.count("test-story lint is off") == int(mode in (None, "off"))

    def test_missing_bindings_defaults_to_off(
        self, repo: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        caplog.set_level(logging.INFO)
        assert run_lint(repo) == []
        assert caplog.messages.count("test-story lint is off") == 1

    @pytest.mark.parametrize("mode", ["rules", "run"])
    def test_missing_test_folder_fails_lint(
        self, repo: Path, capsys: pytest.CaptureFixture[str], mode: str
    ) -> None:
        write_test_story_bindings(repo, mode, folder=None)
        assert main(["--repo-root", str(repo)]) == 1
        output = capsys.readouterr().out
        assert "PARSE: .flywheel/playbook-bindings.yml: TEST_FOLDER is required" in output

    @pytest.mark.parametrize(
        ("files", "mixed"),
        [
            ("- `./tests/sub/login.feature`\n- `tests_extra/login.feature`", True),
            ("- `./tests/`\n- `tests_extra/login.feature`", True),
            ("- `tests`\n- `tests/sub/login.feature`", False),
            ("- `tests/../tests/login.feature`\n- `tests/sub/login.feature`", True),
            ("- `tests/login.feature`\n- `README.md`", True),
            ("- `tests/login.feature`\n- `tests/sub/README.md`", False),
            ("- `tests_extra/login.feature`\n- `tests/../src/login.py`", False),
        ],
    )
    def test_r16_directory_membership(self, repo: Path, files: str, mixed: bool) -> None:
        write_test_story_bindings(repo, "rules")
        write_story(active_tier(repo), "paths", templated_under="1.9.0", files=files)
        assert (R16 in rules_reported(run_lint(repo))) is mixed

    @pytest.mark.parametrize(
        ("ac", "files", "kind", "name", "reports"),
        [
            ("    Scenario: Locked account", "src/login.py", None, None, True),
            ("  @story:code", "tests_extra/login.feature", None, None, True),
            ("\t@REQ-1", "src/login.py", None, None, True),
            (
                "- Mentions Scenario: and @story:code and @REQ-1.",
                "src/login.py",
                None,
                None,
                False,
            ),
            ("Scenario: Locked account", "tests/login.feature", None, None, False),
            ("Scenario: Locked account", "src/login.py", "scenario", "Old account", True),
            ("Scenario: Locked account", "src/login.py", "unit", "Locked account", True),
            (
                "@REQ-1\n@story:code\nScenario: Locked account",
                "src/login.py",
                "scenario",
                "Locked account",
                False,
            ),
            (
                "Scenario: Locked account\nScenario: Old account",
                "src/login.py",
                "scenario",
                "Locked account",
                True,
            ),
            (
                "@story:other\n- Refer to Locked account.",
                "src/login.py",
                "scenario",
                "Locked account",
                True,
            ),
        ],
    )
    def test_r17_scenario_lines(
        self, repo: Path, ac: str, files: str, kind: str | None, name: str | None, reports: bool
    ) -> None:
        write_test_story_bindings(repo, "rules")
        declaration = (
            {"kind": kind, "path": "tests/login.feature", "name": name}
            if kind is not None and name is not None
            else None
        )
        write_story(
            active_tier(repo),
            "code",
            templated_under="1.9.0",
            acceptance_criteria="```gherkin\n" + ac + "\n```",
            files=f"- `{files}`",
            regression_test=declaration,
        )
        assert (R17 in rules_reported(run_lint(repo))) is reports

    @pytest.mark.parametrize(
        ("kind", "name", "ac", "reports"),
        [
            ("unit", "test_login", "- Run `test_login`.", False),
            ("unit", "test_login", "- Run `test_login_retry`.", True),
            ("scenario", "Locked account", "- Verify Locked account.", False),
            ("scenario", "Locked account", "- Verify a different scenario.", True),
        ],
    )
    def test_r18_regression_name(
        self, repo: Path, kind: str, name: str, ac: str, reports: bool
    ) -> None:
        write_test_story_bindings(repo, "rules")
        write_story(
            active_tier(repo),
            "regression",
            templated_under="1.9.0",
            acceptance_criteria=ac,
            regression_test={"kind": kind, "path": "tests/login.feature", "name": name},
        )
        assert (R18 in rules_reported(run_lint(repo))) is reports

    def test_r19_resolves_scenario_tags_not_other_entities(self, repo: Path) -> None:
        write_test_story_bindings(repo, "rules", "./features/bdd/")
        write_story(active_tier(repo), "test", templated_under="1.9.0")
        write_story(active_tier(repo), "open", templated_under="1.8.0")
        write_story(active_tier(repo), "_cancelled", templated_under="1.9.0")
        write_story(done_tier(repo), "retired", templated_under="1.9.0")
        write_feature(
            repo,
            "features/bdd/nested/login.feature",
            '''
            @story:open
            Feature: Login
              @blocked @story:retired
              Scenario: Retired story
              @blocked @story:cancelled
              Scenario: Cancelled story
              @blocked @story:missing
              Scenario: Missing story
              @blocked
              Scenario: No story tag
              @blocked @story:missing
              # Multiple tag lines apply to the same scenario.
              @story:open @REQ-1
              Scenario Outline: Open story
                Given a step with docstring data
                """
                  @blocked
                  Scenario: Not Gherkin
                """
              @blocked:reason
              Scenario: Not a plain blocked tag
              Scenario: Unblocked
              @blocked
              Rule: Not a scenario tag
                Scenario: Under a blocked rule
        ''',
        )
        write_feature(
            repo,
            "features/bdd_extra/login.feature",
            """
            Feature: Outside the test folder
              @blocked
              Scenario: Ignore this one
        """,
        )

        reports = lines_for(repo, R19)
        assert len(reports) == 4
        for scenario in ("Retired story", "Cancelled story", "Missing story", "No story tag"):
            assert any(f"scenario {scenario!r}" in report for report in reports)
        assert all("features/bdd/nested/login.feature" in report for report in reports)

    @pytest.mark.parametrize("mode", ["rules", "run"])
    def test_r19_reports_retired_target_when_no_stories_are_open(
        self, repo: Path, mode: str
    ) -> None:
        write_test_story_bindings(repo, mode)
        write_story(done_tier(repo), "retired", jira_key="METH-1", templated_under="1.9.0")
        write_feature(
            repo,
            "tests/login.feature",
            """
            Feature: Login
              @blocked @story:retired
              Scenario: Retired story
            """,
        )

        assert lines_for(repo, R19) == [
            "R19: tests/login.feature: line 3: scenario 'Retired story' has @blocked "
            "but no @story:<slug> resolving to an open story"
        ]

    def test_unreadable_feature_fails_closed(self, repo: Path) -> None:
        write_test_story_bindings(repo, "rules")
        write_story(active_tier(repo), "test", templated_under="1.9.0")
        feature = write_feature(repo, "tests/binary.feature", "")
        feature.write_bytes(b"\xff")

        assert any(
            "PARSE: tests/binary.feature: unreadable feature file:" in line
            for line in run_lint(repo)
        )
