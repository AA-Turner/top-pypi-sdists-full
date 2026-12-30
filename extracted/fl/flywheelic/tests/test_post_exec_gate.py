"""Tests for the closure-PR post-execution-notes gate (METH-74)."""

from __future__ import annotations

import logging
import subprocess
from importlib import resources
from pathlib import Path

import pytest
import yaml

from methodology_framework import check_post_exec_notes
from methodology_framework.flywheel_skeleton import (
    CONSUMER_WORKFLOW_DESTINATIONS,
    SKELETON_INVENTORY,
    TEMPLATE_MAP,
    WRAPPER_DESTINATIONS,
)
from methodology_framework.post_exec_gate import (
    POST_EXEC_HEADING,
    TEMPLATE_DEFAULTS,
    GateFinding,
    GateResult,
    changes_outside_stories,
    evaluate_feature_branch_closure,
    evaluate_post_exec_gate,
    feature_branch_slug,
    is_default_post_exec_block,
    is_story_file,
    post_exec_fields,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
STORY = "docs/stories/stories/some-story.md"
OTHER_STORY = "docs/stories/stories/other-story.md"


def _post_exec_section(content: str) -> str:
    """Return the template's post-exec section text, heading included."""
    head, _, tail = content.rpartition(POST_EXEC_HEADING)
    assert head, "template has no post-execution notes heading"
    end = tail.find("\n## ")
    return POST_EXEC_HEADING + (tail if end == -1 else tail[:end])


DEFAULT_SECTION = _post_exec_section(
    (REPO_ROOT / "methodology" / "templates" / "story.md").read_text(encoding="utf-8")
)

POPULATED_SECTION = f"""{POST_EXEC_HEADING}

```yaml
actual_hours: 2.75
estimated_hours: 2.5
estimate_delta_pct: 10
ac_bullets_clarified: 0
ac_clarifications: []
drift_events: []
rescoping_required: false
rescoping_reason: ""
files_touched_outside_spec: []
surprises:
  - The template defaults had to be pinned to the packaged template.
recommended_runbook_updates: []
agent_session_url: "https://app.devin.ai/sessions/abc"
agent_acus: "pending"
```
"""

NOT_APPLICABLE_SECTION = f"""{POST_EXEC_HEADING}

```yaml
actual_hours: 0
estimated_hours: 0
estimate_delta_pct: 0
ac_bullets_clarified: 0
ac_clarifications: []
drift_events: []
rescoping_required: false
rescoping_reason: ""
files_touched_outside_spec: []
surprises: []
recommended_runbook_updates: []
agent_session_url: "not_applicable — manual gate, no agent session ran"
agent_acus: "not_applicable"
```
"""


def story(
    section: str,
    *,
    labels: tuple[str, ...] = ("framework",),
    jira_key: str | None = "METH-1",
    goal: str = "Do a thing.",
) -> str:
    """A minimal story file carrying *labels* and *section* as its notes block."""
    label_list = ", ".join(f'"{label}"' for label in labels)
    return f"""---
title: "Some story"
jira_key: {jira_key if jira_key else "null"}
type: task
estimate: 2h
labels: [{label_list}]
---

## Goal

{goal}

## Acceptance criteria

- `do-a-thing` prints `done`.

## Scoping notes (pre-execution)

```yaml
ac_verification_approach:
  - "AC 1: run do-a-thing and read its output"
confidence: "HIGH"
```

{section}
"""


def run_gate(
    files: dict[str, str],
    *,
    changed: tuple[str, ...] | None = None,
    base: dict[str, str] | None = None,
) -> object:
    """Evaluate the gate over *files*, treating all of them as changed by default.

    *base* is the same mapping as it stands on the PR's base ref; passing it turns
    on the per-file notes-writeback shape, as ``--base-ref`` does in the CLI.
    """
    paths = tuple(files) if changed is None else changed
    return evaluate_post_exec_gate(
        paths,
        files.get,
        read_base_content=None if base is None else base.get,
    )


# ---------------------------------------------------------------------------
# Default definition is the template's, not an independent guess
# ---------------------------------------------------------------------------


class TestTemplateDefaults:
    @pytest.mark.parametrize(
        "source",
        [
            "methodology/templates/story.md",
            "packaged:templates/stories/_template.md",
            "packaged:templates/seed/loop-smoke.template.md",
            "tests/fixtures/review_evals/07-retro-candidate-rules/resources/base/"
            "methodology/templates/story.md",
        ],
    )
    def test_defaults_match_the_shipped_template(self, source: str) -> None:
        if source.startswith("packaged:"):
            resource = resources.files("methodology_framework")
            for part in source.removeprefix("packaged:").split("/"):
                resource = resource.joinpath(part)
            content = resource.read_text(encoding="utf-8")
        else:
            content = (REPO_ROOT / source).read_text(encoding="utf-8")
        fields = post_exec_fields(content)
        assert fields is not None
        expected = dict(TEMPLATE_DEFAULTS)
        if source == "packaged:templates/seed/loop-smoke.template.md":
            del expected["implementation_pr"]
        assert fields == expected, (
            "the gate's default definition drifted from the story template's post-exec block"
        )

    def test_template_block_reads_as_default(self) -> None:
        assert is_default_post_exec_block(story(DEFAULT_SECTION))

    def test_populated_block_does_not_read_as_default(self) -> None:
        assert not is_default_post_exec_block(story(POPULATED_SECTION))

    @pytest.mark.parametrize("field", ["base_run", "passing_run"])
    def test_regression_evidence_alone_counts_as_populated(self, field: str) -> None:
        section = DEFAULT_SECTION.replace(f'{field}: ""', f'{field}: "pytest -q; quoted summary"')
        assert not is_default_post_exec_block(story(section))

    def test_empty_regression_evidence_values_count_as_absent(self) -> None:
        section = DEFAULT_SECTION.replace('base_run: ""', "base_run:").replace(
            'passing_run: ""', 'passing_run: "  "'
        )
        assert is_default_post_exec_block(story(section))

    @pytest.mark.parametrize("value", ["false", "{base_run: false}", "{typo: ''}"])
    def test_malformed_regression_evidence_is_not_a_template_default(self, value: str) -> None:
        section = DEFAULT_SECTION.replace(
            'regression_evidence:\n  base_run: ""\n  passing_run: ""',
            f"regression_evidence: {value}",
        )
        assert not is_default_post_exec_block(story(section))

    def test_not_applicable_block_does_not_read_as_default(self) -> None:
        assert not is_default_post_exec_block(story(NOT_APPLICABLE_SECTION))

    def test_block_is_anchored_to_the_last_heading(self) -> None:
        content = story(POPULATED_SECTION) + "\n" + DEFAULT_SECTION
        assert is_default_post_exec_block(content), (
            "an earlier populated block must not mask the real trailing block"
        )

    def test_file_without_a_block_is_not_default(self) -> None:
        assert not is_default_post_exec_block("---\ntitle: x\n---\n\n## Goal\n")


# ---------------------------------------------------------------------------
# The firing rule
# ---------------------------------------------------------------------------


class TestFiringRule:
    def test_held_manual_gate_story_files_cleanly_in_a_markdown_only_pr(self) -> None:
        """The label is a hold, not a closure promise (2026-08-19 false positive).

        Per the format spec's escape-hatch section, `manual-gate` means the story
        waits in To Do for a human transition — execution (and note population)
        happens later. Filing such a story with a default block is therefore the
        correct state, and the gate's old label leg blocked exactly this shape.
        """
        result = run_gate({STORY: story(DEFAULT_SECTION, labels=("framework", "manual-gate"))})
        assert result.ok
        assert not result.closure_shaped

    def test_manual_gate_story_in_an_implementation_pr_still_fires(self) -> None:
        """The one-PR closure pattern is caught by its own implementation files —
        the label neither adds to nor exempts from leg (ii)."""
        result = run_gate(
            {
                STORY: story(DEFAULT_SECTION, labels=("framework", "manual-gate")),
                "src/methodology_framework/thing.py": "x = 1\n",
            }
        )
        assert not result.ok
        assert [f.path for f in result.findings] == [STORY]
        assert "implementation-shaped" in result.findings[0].reason

    def test_implementation_shaped_pr_with_default_block_fails(self) -> None:
        result = run_gate(
            {
                STORY: story(DEFAULT_SECTION),
                "src/methodology_framework/thing.py": "x = 1\n",
            }
        )
        assert not result.ok
        assert [f.path for f in result.findings] == [STORY]
        assert "implementation-shaped" in result.findings[0].reason

    def test_docs_only_filing_pr_with_default_block_passes(self) -> None:
        result = run_gate({STORY: story(DEFAULT_SECTION)})
        assert result.ok
        assert result.evaluated == (STORY,)
        assert not result.closure_shaped

    def test_populated_block_passes_in_a_closure_shaped_pr(self) -> None:
        result = run_gate(
            {
                STORY: story(POPULATED_SECTION, labels=("framework", "manual-gate")),
                "src/methodology_framework/thing.py": "x = 1\n",
            }
        )
        assert result.ok
        assert result.closure_shaped

    def test_not_applicable_marker_passes_for_a_manual_gate_story(self) -> None:
        result = run_gate(
            {STORY: story(NOT_APPLICABLE_SECTION, labels=("framework", "manual-gate"))}
        )
        assert result.ok

    def test_not_applicable_on_the_session_url_alone_passes(self) -> None:
        """The marker is read off the agent fields, either of them."""
        section = NOT_APPLICABLE_SECTION.replace('agent_acus: "not_applicable"', "agent_acus: 0")
        result = run_gate({STORY: story(section, labels=("framework", "manual-gate"))})
        assert result.ok

    def test_bare_not_applicable_key_does_not_excuse_a_default_block(self) -> None:
        """METH-76: the marker counts on the agent fields, not as a key of its own.

        A bare ``not_applicable:`` line satisfied this gate while leaving
        ``done_moves``' populated-precondition unmet, so the story passed merge and
        then squatted unretired in the active tier. The two now agree.
        """
        section = DEFAULT_SECTION.replace("agent_acus:", "not_applicable: true\nagent_acus:")
        result = run_gate(
            {
                STORY: story(section, labels=("framework",)),
                "src/methodology_framework/thing.py": "x = 1\n",
            }
        )
        assert not result.ok
        assert [f.path for f in result.findings] == [STORY]

    def test_untouched_default_story_elsewhere_is_ignored(self) -> None:
        files = {
            STORY: story(POPULATED_SECTION),
            OTHER_STORY: story(DEFAULT_SECTION, labels=("framework", "manual-gate")),
            "src/methodology_framework/thing.py": "x = 1\n",
        }
        result = evaluate_post_exec_gate((STORY, "src/methodology_framework/thing.py"), files.get)
        assert result.ok
        assert result.evaluated == (STORY,)

    def test_deleted_story_path_is_skipped(self) -> None:
        result = evaluate_post_exec_gate((STORY,), {}.get)
        assert result.ok
        assert result.evaluated == ()

    @pytest.mark.parametrize(
        "path",
        [
            "docs/stories/done/old-story.md",
            "docs/stories/_template.md",
            "docs/stories/README.md",
            "methodology/templates/story.md",
            "src/methodology_framework/post_exec_gate.py",
        ],
    )
    def test_non_story_paths_are_not_evaluated(self, path: str) -> None:
        assert not is_story_file(path)
        result = run_gate({path: story(DEFAULT_SECTION, labels=("manual-gate",))})
        assert result.ok

    def test_dotted_paths_survive_normalization(self) -> None:
        result = run_gate(
            {STORY: story(DEFAULT_SECTION), "./.github/workflows/ci.yml": "on: push\n"}
        )
        assert not result.ok
        assert result.outside_paths == (".github/workflows/ci.yml",)


class TestMarkdownExemption:
    """METH-80: only non-markdown changes make a PR closure-shaped.

    PR #305 (2026-08-18) was the advisory period's first false red: the loop's
    standard filing shape commits new stories together with
    ``methodology/followups.md`` and a session-handoff doc, all documentation, and
    "outside the stories root" read those companions as implementation.
    """

    def test_pr_305_filing_shape_passes(self) -> None:
        result = run_gate(
            {
                STORY: story(DEFAULT_SECTION),
                OTHER_STORY: story(DEFAULT_SECTION),
                "methodology/followups.md": "- a followup\n",
                "docs/session-handoff-2026-08-18.md": "# handoff\n",
            }
        )
        assert result.ok
        assert result.evaluated == (OTHER_STORY, STORY)
        assert not result.closure_shaped
        assert result.outside_paths == ()
        assert "markdown-only" in result.format_summary()

    @pytest.mark.parametrize(
        "path",
        [
            "src/methodology_framework/thing.py",
            ".github/workflows/ci.yml",
            "pyproject.toml",
        ],
    )
    def test_non_markdown_change_still_fires(self, path: str) -> None:
        result = run_gate({STORY: story(DEFAULT_SECTION), path: "x\n"})
        assert not result.ok
        assert result.outside_paths == (path,)
        assert "non-markdown" in result.findings[0].reason

    def test_held_story_filed_with_markdown_companions_passes(self) -> None:
        """The adopter shape from the 2026-08-19 false positive: a held
        (`manual-gate`) forward story filed alongside markdown companions is
        authoring, not closure — the label must not convert it."""
        result = run_gate(
            {
                STORY: story(DEFAULT_SECTION, labels=("framework", "manual-gate")),
                "methodology/followups.md": "- a followup\n",
            }
        )
        assert result.ok
        assert not result.closure_shaped
        assert result.findings == ()

    @pytest.mark.parametrize("suffix", [".md", ".MD", ".Md"])
    def test_markdown_suffix_is_case_insensitive(self, suffix: str) -> None:
        assert changes_outside_stories((f"methodology/followups{suffix}",)) == ()

    def test_markdown_inside_the_stories_root_is_still_not_outside(self) -> None:
        assert changes_outside_stories((STORY, "docs/stories/done/old.md")) == ()


class TestNotesWritebackClosure:
    """METH-126: a markdown-only PR rewriting a keyed story's block is a closure.

    The router's cross-repo and feature-branch writeback PRs carry the audit
    record with no implementation file beside it, so the PR-wide shape rule reads
    them as filings and a default block sails through. Base-vs-head content is the
    only evidence used: the key on the base says the story is already filed, the
    changed block says this PR records its execution.
    """

    def test_writeback_leaving_the_block_at_the_default_fails(self) -> None:
        result = run_gate(
            {STORY: story(DEFAULT_SECTION)},
            base={STORY: story(POPULATED_SECTION)},
        )
        assert not result.ok
        assert result.outside_paths == ()
        assert result.closure_shaped
        assert result.writeback_keys == ("METH-1",)
        assert result.findings[0].reason == (
            "post-execution block rewritten on a keyed story (METH-1) but left at the "
            "template default — a notes writeback is a closure, not a filing"
        )

    def test_the_same_writeback_with_a_populated_block_passes(self) -> None:
        result = run_gate(
            {STORY: story(POPULATED_SECTION)},
            base={STORY: story(DEFAULT_SECTION)},
        )
        assert result.ok
        assert result.writeback_keys == ("METH-1",)

    def test_filing_a_new_story_passes(self) -> None:
        """(a) No base version and no key: this PR is the story's filing."""
        result = run_gate({STORY: story(DEFAULT_SECTION, jira_key=None)}, base={})
        assert result.ok
        assert result.writeback_keys == ()

    def test_the_syncs_key_writeback_passes(self) -> None:
        """(b) Frontmatter gains the key; the block is untouched."""
        result = run_gate(
            {STORY: story(DEFAULT_SECTION)},
            base={STORY: story(DEFAULT_SECTION, jira_key=None)},
        )
        assert result.ok
        assert result.writeback_keys == ()

    def test_the_populators_acu_writeback_passes(self) -> None:
        """(c) The block changes on a keyed story but stays populated."""
        result = run_gate(
            {STORY: story(POPULATED_SECTION.replace('"pending"', "41.2"))},
            base={STORY: story(POPULATED_SECTION)},
        )
        assert result.ok
        assert result.writeback_keys == ("METH-1",)

    def test_a_scope_edit_with_an_untouched_block_passes(self) -> None:
        """(d) A keyed story's prose is rewritten; the block is identical."""
        result = run_gate(
            {STORY: story(DEFAULT_SECTION, goal="Do a narrower thing.")},
            base={STORY: story(DEFAULT_SECTION)},
        )
        assert result.ok
        assert result.writeback_keys == ()

    def test_the_not_applicable_marker_is_never_a_writeback_finding(self) -> None:
        """(e) A keyed story closing with the manual-gate escape."""
        result = run_gate(
            {STORY: story(NOT_APPLICABLE_SECTION)},
            base={STORY: story(DEFAULT_SECTION)},
        )
        assert result.ok

    def test_an_implementation_shaped_pr_keeps_todays_reason(self) -> None:
        """(f) The PR-wide shape still wins when both apply."""
        result = run_gate(
            {STORY: story(DEFAULT_SECTION), "src/methodology_framework/thing.py": "x = 1\n"},
            base={STORY: story(POPULATED_SECTION)},
        )
        assert not result.ok
        assert "non-markdown" in result.findings[0].reason

    def test_a_retire_move_whose_old_path_is_unreadable_is_skipped(self) -> None:
        """(g) The head read returns None, so the file is never judged."""
        result = run_gate(
            {},
            changed=(STORY,),
            base={STORY: story(POPULATED_SECTION)},
        )
        assert result.ok
        assert result.evaluated == ()
        assert result.writeback_keys == ()

    def test_a_head_without_a_block_at_all_is_not_a_finding(self) -> None:
        """METH-103's asymmetry: no block is not a default block."""
        headless = story(DEFAULT_SECTION).rpartition(POST_EXEC_HEADING)[0]
        result = run_gate({STORY: headless}, base={STORY: story(POPULATED_SECTION)})
        assert result.ok

    def test_without_base_content_the_writeback_shape_is_not_judged(self) -> None:
        """No --base-ref: byte-identical to the PR-wide rule alone."""
        files = {STORY: story(DEFAULT_SECTION)}
        assert run_gate(files).ok
        assert run_gate(files) == run_gate(files, base=None)


class TestFailureOutput:
    def test_failure_text_names_files_and_the_remediation(self) -> None:
        result = run_gate(
            {
                STORY: story(DEFAULT_SECTION),
                OTHER_STORY: story(DEFAULT_SECTION, labels=("manual-gate",)),
                "src/methodology_framework/thing.py": "x = 1\n",
            }
        )
        text = result.format_failure()
        assert STORY in text
        assert OTHER_STORY in text
        assert POST_EXEC_HEADING in text
        assert "not_applicable" in text
        assert "methodology/devin-story-format.md" in text

    def test_summary_reports_the_pr_shape(self) -> None:
        result = run_gate({STORY: story(POPULATED_SECTION)})
        assert "1 changed story file(s) checked" in result.format_summary()
        assert "markdown-only PR (story authoring/filing shape)" in result.format_summary()

    def test_summary_names_the_non_markdown_shape(self) -> None:
        result = run_gate(
            {
                STORY: story(POPULATED_SECTION),
                "src/methodology_framework/thing.py": "x = 1\n",
            }
        )
        assert (
            "closure-shaped PR (1 changed non-markdown file(s) outside the stories root)"
            in result.format_summary()
        )

    def test_summary_names_the_notes_writeback_shape(self) -> None:
        result = run_gate(
            {STORY: story(POPULATED_SECTION)},
            base={STORY: story(DEFAULT_SECTION)},
        )
        assert (
            "closure-shaped PR (notes writeback on keyed story METH-1)" in result.format_summary()
        )


# ---------------------------------------------------------------------------
# Feature-branch closure mode (METH-122)
# ---------------------------------------------------------------------------


def member_section(
    *,
    implementation_pr: str | None = "https://github.com/o/r/pull/1",
    not_applicable: bool = False,
) -> str:
    """A populated member-story notes block, optionally missing its PR link."""
    pr_line = "" if implementation_pr is None else f'implementation_pr: "{implementation_pr}"\n'
    if not_applicable:
        agent = (
            'agent_session_url: "not_applicable \u2014 manual gate, no agent session ran"\n'
            'agent_acus: "not_applicable"\n'
        )
    else:
        agent = 'agent_session_url: "https://app.devin.ai/sessions/abc"\nagent_acus: "pending"\n'
    return f"""{POST_EXEC_HEADING}

```yaml
actual_hours: 2
estimated_hours: 2
estimate_delta_pct: 0
ac_bullets_clarified: 0
ac_clarifications: []
drift_events: []
rescoping_required: false
rescoping_reason: ""
files_touched_outside_spec: []
surprises: []
recommended_runbook_updates: []
{agent}{pr_line}```
"""


class TestFeatureBranchClosure:
    EPIC_SLUG = "my-epic"
    KEY = "METH-66"

    def _tree(
        self,
        root: Path,
        members: dict[str, str],
        *,
        marker_name: str | None = None,
        feature_branch: bool = True,
        epic_dir: str | None = None,
    ) -> Path:
        """Materialize a stories root holding the FB epic, a flat story and a done tier."""
        stories_root = root / "docs" / "stories"
        directory = stories_root / (epic_dir or self.EPIC_SLUG)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / (marker_name or f"{self.KEY}.md")).write_text(
            f"""---
title: "An epic"
jira_key: {self.KEY if marker_name != "epic.md" else "null"}
feature_branch: {"true" if feature_branch else "false"}
---

# An epic
""",
            encoding="utf-8",
        )
        (directory / "README.md").write_text("# members\n", encoding="utf-8")
        (directory / "_template.md").write_text(story(DEFAULT_SECTION), encoding="utf-8")
        for name, content in members.items():
            path = directory / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        (stories_root / "stories").mkdir(parents=True, exist_ok=True)
        (stories_root / "stories" / "flat.md").write_text(story(DEFAULT_SECTION), encoding="utf-8")
        (stories_root / "done").mkdir(parents=True, exist_ok=True)
        (stories_root / "done" / "retired.md").write_text(story(DEFAULT_SECTION), encoding="utf-8")
        return stories_root

    def test_every_member_closed_passes(self, tmp_path: Path) -> None:
        stories_root = self._tree(
            tmp_path,
            {
                "one.md": story(member_section()),
                "nested/two.md": story(member_section()),
            },
        )
        result = evaluate_feature_branch_closure(
            self.EPIC_SLUG, self.KEY, stories_root=stories_root
        )
        assert result.ok, result.format_failure()
        assert len(result.evaluated) == 2
        assert result.format_summary() == (
            "Post-execution notes gate (feature-branch closure): epic "
            f"{self.EPIC_SLUG} ({self.KEY}), 2 member story file(s) checked, all closed."
        )

    def test_a_member_with_a_default_block_is_named(self, tmp_path: Path) -> None:
        stories_root = self._tree(
            tmp_path,
            {"one.md": story(member_section()), "two.md": story(DEFAULT_SECTION)},
        )
        result = evaluate_feature_branch_closure(
            self.EPIC_SLUG, self.KEY, stories_root=stories_root
        )
        assert not result.ok
        text = result.format_failure()
        assert "two.md" in text
        assert "one.md" not in text
        assert "template post-execution block" in text
        assert "waive" in text

    def test_a_member_without_an_implementation_pr_is_named(self, tmp_path: Path) -> None:
        stories_root = self._tree(
            tmp_path, {"two.md": story(member_section(implementation_pr=None))}
        )
        result = evaluate_feature_branch_closure(
            self.EPIC_SLUG, self.KEY, stories_root=stories_root
        )
        assert [finding.path for finding in result.findings] == [
            f"{stories_root}/{self.EPIC_SLUG}/two.md"
        ]
        assert "`implementation_pr`" in result.findings[0].reason

    def test_a_waived_member_passes(self, tmp_path: Path) -> None:
        waived = story(DEFAULT_SECTION).replace("type: task", "type: task\nwaived: true")
        stories_root = self._tree(tmp_path, {"one.md": story(member_section()), "two.md": waived})
        result = evaluate_feature_branch_closure(
            self.EPIC_SLUG, self.KEY, stories_root=stories_root
        )
        assert result.ok, result.format_failure()

    def test_not_applicable_does_not_excuse_the_implementation_pr(self, tmp_path: Path) -> None:
        stories_root = self._tree(
            tmp_path,
            {"two.md": story(member_section(implementation_pr=None, not_applicable=True))},
        )
        result = evaluate_feature_branch_closure(
            self.EPIC_SLUG, self.KEY, stories_root=stories_root
        )
        assert len(result.findings) == 1
        assert "`implementation_pr`" in result.findings[0].reason

    def test_a_prefixed_title_is_a_finding(self, tmp_path: Path) -> None:
        stories_root = self._tree(tmp_path, {"one.md": story(member_section())})
        result = evaluate_feature_branch_closure(
            self.EPIC_SLUG, f"{self.KEY}: close epic", stories_root=stories_root
        )
        assert not result.ok
        assert "title must be the epic key alone" in result.findings[0].reason
        assert f"(`{self.KEY}`)" in result.findings[0].reason

    def test_an_unsynced_epic_marker_is_fatal(self, tmp_path: Path) -> None:
        stories_root = self._tree(
            tmp_path, {"one.md": story(member_section())}, marker_name="epic.md"
        )
        result = evaluate_feature_branch_closure(
            self.EPIC_SLUG, self.KEY, stories_root=stories_root
        )
        assert [finding.reason for finding in result.findings] == [
            "epic has never been synced \u2014 no Jira key to close (the marker is still "
            "epic.md, not <KEY>.md)"
        ]
        assert result.evaluated == ()

    def test_a_non_feature_branch_epic_is_fatal(self, tmp_path: Path) -> None:
        stories_root = self._tree(
            tmp_path, {"one.md": story(member_section())}, feature_branch=False
        )
        result = evaluate_feature_branch_closure(
            self.EPIC_SLUG, self.KEY, stories_root=stories_root
        )
        assert "not feature-branch-shaped" in result.findings[0].reason

    def test_a_head_branch_naming_no_epic_is_fatal(self, tmp_path: Path) -> None:
        stories_root = self._tree(
            tmp_path, {"one.md": story(member_section())}, epic_dir="other-epic"
        )
        result = evaluate_feature_branch_closure(
            self.EPIC_SLUG, self.KEY, stories_root=stories_root
        )
        assert "names an epic that does not exist" in result.findings[0].reason

    def test_a_quoted_waiver_in_the_body_does_not_waive(self, tmp_path: Path) -> None:
        """Only frontmatter waives: story bodies quote example YAML all the time."""
        quoting = story(DEFAULT_SECTION, goal="Document the escape:\n\n```yaml\nwaived: true\n```")
        stories_root = self._tree(tmp_path, {"two.md": quoting})
        result = evaluate_feature_branch_closure(
            self.EPIC_SLUG, self.KEY, stories_root=stories_root
        )
        assert not result.ok
        assert "two.md" in result.format_failure()

    def test_two_epic_markers_are_fatal(self, tmp_path: Path) -> None:
        stories_root = self._tree(tmp_path, {"one.md": story(member_section())})
        (stories_root / self.EPIC_SLUG / "epic.md").write_text(
            '---\ntitle: "An epic"\nfeature_branch: true\n---\n', encoding="utf-8"
        )
        result = evaluate_feature_branch_closure(
            self.EPIC_SLUG, self.KEY, stories_root=stories_root
        )
        assert not result.ok
        assert "two epic markers" in result.findings[0].reason
        assert result.evaluated == ()

    def test_mode_detection(self) -> None:
        assert feature_branch_slug("fb/my-epic", "origin/main", "main") == "my-epic"
        assert feature_branch_slug("fb/my-epic", "main", "main") == "my-epic"
        assert feature_branch_slug("fb/my-epic", "origin/fb/my-epic", "main") is None
        assert feature_branch_slug("METH-122/a-story", "origin/main", "main") is None
        assert feature_branch_slug("", "origin/main", "main") is None
        assert feature_branch_slug("fb/nested/slug", "origin/main", "main") is None
        assert feature_branch_slug("fb/..", "origin/main", "main") is None, "no path escape"
        assert feature_branch_slug("fb/.", "origin/main", "main") is None

    def test_fb_head_into_a_non_default_base_runs_todays_mode(self, tmp_path: Path) -> None:
        """A story PR into the feature branch itself is judged by its changed files."""
        stories_root = self._tree(tmp_path, {"two.md": story(DEFAULT_SECTION)})
        listing = tmp_path / "changed-files.txt"
        listing.write_text(
            f"docs/stories/{self.EPIC_SLUG}/two.md\nsrc/methodology_framework/thing.py\n",
            encoding="utf-8",
        )
        (tmp_path / "src" / "methodology_framework").mkdir(parents=True, exist_ok=True)
        (tmp_path / "src" / "methodology_framework" / "thing.py").write_text(
            "x = 1\n", encoding="utf-8"
        )
        assert stories_root.is_dir()
        code = check_post_exec_notes.main(
            [
                "--repo-root",
                str(tmp_path),
                "--changed-files-from",
                str(listing),
                "--head-ref",
                "fb/my-epic",
                "--base-ref",
                "origin/fb/my-epic",
                "--pr-title",
                "feat: a member story",
            ]
        )
        assert code == 1, "the per-file rule still fires on the member story"

    def test_cli_runs_fb_mode_on_the_integration_pr(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        self._tree(tmp_path, {"one.md": story(member_section())})
        code = check_post_exec_notes.main(
            [
                "--repo-root",
                str(tmp_path),
                "--head-ref",
                f"fb/{self.EPIC_SLUG}",
                "--base-ref",
                "origin/main",
                "--default-branch",
                "main",
                "--pr-title",
                self.KEY,
            ]
        )
        assert code == 0
        assert "feature-branch closure" in capsys.readouterr().out

    def test_cli_fails_the_integration_pr_with_a_wrong_title(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        self._tree(tmp_path, {"one.md": story(member_section())})
        code = check_post_exec_notes.main(
            [
                "--repo-root",
                str(tmp_path),
                "--head-ref",
                f"fb/{self.EPIC_SLUG}",
                "--base-ref",
                "origin/main",
                "--pr-title",
                f"chore: close {self.KEY}",
            ]
        )
        assert code == 1
        captured = capsys.readouterr()
        assert f"feature-branch epic {self.EPIC_SLUG} is not closed" in captured.out
        assert "title must be the epic key alone" in captured.err

    def test_a_non_fb_head_runs_todays_mode(self, tmp_path: Path) -> None:
        self._tree(tmp_path, {"one.md": story(member_section())})
        listing = tmp_path / "changed-files.txt"
        listing.write_text("docs/stories/stories/flat.md\n", encoding="utf-8")
        code = check_post_exec_notes.main(
            [
                "--repo-root",
                str(tmp_path),
                "--changed-files-from",
                str(listing),
                "--head-ref",
                "METH-122/a-story",
                "--base-ref",
                "origin/main",
                "--pr-title",
                "feat: a story",
            ]
        )
        assert code == 0, "a markdown-only filing PR into main is not FB closure"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


class TestCLI:
    def _write(self, root: Path, files: dict[str, str]) -> Path:
        listing = root / "changed-files.txt"
        for rel, content in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        listing.write_text("\n".join(files) + "\n", encoding="utf-8")
        return listing

    def test_exit_zero_for_a_docs_only_filing_pr(self, tmp_path: Path) -> None:
        listing = self._write(tmp_path, {STORY: story(DEFAULT_SECTION)})
        code = check_post_exec_notes.main(
            ["--repo-root", str(tmp_path), "--changed-files-from", str(listing)]
        )
        assert code == 0

    def test_exit_one_for_a_closure_pr_with_a_default_block(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        listing = self._write(
            tmp_path,
            {STORY: story(DEFAULT_SECTION), "src/methodology_framework/thing.py": "x = 1\n"},
        )
        code = check_post_exec_notes.main(
            ["--repo-root", str(tmp_path), "--changed-files-from", str(listing)]
        )
        assert code == 1
        captured = capsys.readouterr()
        assert STORY in captured.err
        assert "::error::" in captured.out

    def test_changed_file_arguments_are_honored(self, tmp_path: Path) -> None:
        self._write(
            tmp_path,
            {
                STORY: story(DEFAULT_SECTION),
                "src/methodology_framework/thing.py": "x = 1\n",
            },
        )
        code = check_post_exec_notes.main(
            [
                "--repo-root",
                str(tmp_path),
                "--changed-file",
                STORY,
                "--changed-file",
                "src/methodology_framework/thing.py",
            ]
        )
        assert code == 1

    def _git_repo(self, root: Path, files: dict[str, str]) -> None:
        """Commit *files* as the base revision of a throwaway repo at *root*."""
        subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
        for rel, content in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
        subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "-c",
                "user.name=t",
                "-c",
                "user.email=t@e",
                "commit",
                "-qm",
                "base",
            ],
            check=True,
        )

    def test_base_ref_makes_a_notes_writeback_fail(self, tmp_path: Path) -> None:
        self._git_repo(tmp_path, {STORY: story(POPULATED_SECTION)})
        listing = self._write(tmp_path, {STORY: story(DEFAULT_SECTION)})
        code = check_post_exec_notes.main(
            [
                "--repo-root",
                str(tmp_path),
                "--changed-files-from",
                str(listing),
                "--base-ref",
                "HEAD",
            ]
        )
        assert code == 1

    def test_the_same_pr_passes_without_base_ref(self, tmp_path: Path) -> None:
        self._git_repo(tmp_path, {STORY: story(POPULATED_SECTION)})
        listing = self._write(tmp_path, {STORY: story(DEFAULT_SECTION)})
        code = check_post_exec_notes.main(
            ["--repo-root", str(tmp_path), "--changed-files-from", str(listing)]
        )
        assert code == 0

    def test_a_story_absent_from_the_base_ref_is_a_filing(self, tmp_path: Path) -> None:
        self._git_repo(tmp_path, {"README.md": "# repo\n"})
        listing = self._write(tmp_path, {STORY: story(DEFAULT_SECTION, jira_key=None)})
        code = check_post_exec_notes.main(
            [
                "--repo-root",
                str(tmp_path),
                "--changed-files-from",
                str(listing),
                "--base-ref",
                "HEAD",
            ]
        )
        assert code == 0

    def _target_corpus(self, root: Path) -> Path:
        """A stories root with flat story T-1 and FB-shaped epic x holding story X-2."""
        stories_root = root / "docs" / "stories"
        epic_dir = stories_root / "x"
        epic_dir.mkdir(parents=True)
        (epic_dir / "X-1.md").write_text(
            '---\ntitle: "Epic x"\njira_key: X-1\nfeature_branch: true\n---\n\n# Epic x\n',
            encoding="utf-8",
        )
        (epic_dir / "member.md").write_text(
            story(POPULATED_SECTION, jira_key="X-2"), encoding="utf-8"
        )
        (stories_root / "stories").mkdir(parents=True)
        (stories_root / "stories" / "flat.md").write_text(
            story(POPULATED_SECTION, jira_key="T-1"), encoding="utf-8"
        )
        listing = root / "changed-files.txt"
        (root / "src").mkdir()
        (root / "src" / "thing.py").write_text("x = 1\n", encoding="utf-8")
        listing.write_text("src/thing.py\n", encoding="utf-8")
        return listing

    def test_flat_story_pr_into_an_fb_branch_fails_the_gate(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        listing = self._target_corpus(tmp_path)
        code = check_post_exec_notes.main(
            [
                "--repo-root",
                str(tmp_path),
                "--changed-files-from",
                str(listing),
                "--pr-title",
                "T-1: anything",
                "--base-ref",
                "origin/fb/x",
                "--head-ref",
                "T-1/work",
                "--default-branch",
                "main",
            ]
        )
        assert code == 1
        assert "does not match the story's target" in capsys.readouterr().err

    def _run_target_cli(self, root: Path, listing: Path, title: str, base: str, head: str) -> int:
        return check_post_exec_notes.main(
            [
                "--repo-root",
                str(root),
                "--changed-files-from",
                str(listing),
                "--pr-title",
                title,
                "--base-ref",
                base,
                "--head-ref",
                head,
                "--default-branch",
                "main",
            ]
        )

    def test_fb_story_pr_into_the_default_branch_fails_the_gate(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        listing = self._target_corpus(tmp_path)
        code = self._run_target_cli(
            tmp_path, listing, "feat: a member (X-2)", "origin/main", "X-2/work"
        )
        assert code == 1
        captured = capsys.readouterr()
        assert "PR base 'main' does not match the story's target 'fb/x'" in captured.err
        assert "docs/stories/x/member.md" in captured.err
        assert "PR base does not match the story's target" in captured.out

    def test_fb_story_pr_into_its_own_fb_passes_the_gate(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        listing = self._target_corpus(tmp_path)
        code = self._run_target_cli(
            tmp_path, listing, "feat: a member (X-2)", "origin/fb/x", "X-2/work"
        )
        assert code == 0
        assert "does not match" not in capsys.readouterr().err

    def test_pr_with_no_story_key_is_not_judged_by_the_target_check(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        listing = self._target_corpus(tmp_path)
        code = self._run_target_cli(
            tmp_path, listing, "chore: tidy the build", "origin/fb/x", "chore/tidy"
        )
        assert code == 0
        captured = capsys.readouterr()
        assert "does not match" not in captured.err
        assert "::error::" not in captured.out

    def test_titled_story_pr_without_base_ref_is_not_judged_by_the_target_check(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        listing = self._target_corpus(tmp_path)
        code = check_post_exec_notes.main(
            [
                "--repo-root",
                str(tmp_path),
                "--changed-files-from",
                str(listing),
                "--pr-title",
                "feat: a member (X-2)",
            ]
        )
        assert code == 0
        assert "does not match" not in capsys.readouterr().err

    def test_a_passing_target_check_reports_the_story_it_checked(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        listing = self._target_corpus(tmp_path)
        code = self._run_target_cli(
            tmp_path, listing, "feat: a member (X-2)", "origin/fb/x", "X-2/work"
        )
        assert code == 0
        assert "no changed story files" not in capsys.readouterr().out

    SYNC_OUTSIDE_FILE = ".github/workflows/ci.yml"

    def _sync_merge_corpus(self, root: Path, head: dict[str, str] | None = None) -> Path:
        """A default -> FB merge: two stories filed on ``main`` after ``fb/x`` was cut.

        ``origin/fb/x`` holds neither story; ``origin/main`` holds both as filed
        (template-default blocks). The working tree is the merge head: the two
        stories (as on ``main`` unless *head* overrides one) beside one changed
        non-markdown file, all listed as changed.
        """
        filed = {
            STORY: story(DEFAULT_SECTION, jira_key="METH-1"),
            OTHER_STORY: story(DEFAULT_SECTION, jira_key="METH-2"),
        }
        self._git_repo(root, {"README.md": "# repo\n"})
        subprocess.run(
            ["git", "-C", str(root), "update-ref", "refs/remotes/origin/fb/x", "HEAD"],
            check=True,
        )
        for rel, content in filed.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
        subprocess.run(
            ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@e"]
            + ["commit", "-qm", "file two stories"],
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(root), "update-ref", "refs/remotes/origin/main", "HEAD"],
            check=True,
        )
        return self._write(root, {**filed, **(head or {}), self.SYNC_OUTSIDE_FILE: "on: push\n"})

    def _run_sync_cli(self, root: Path, listing: Path, base: str = "origin/fb/x") -> int:
        return check_post_exec_notes.main(
            [
                "--repo-root",
                str(root),
                "--changed-files-from",
                str(listing),
                "--base-ref",
                base,
                "--default-branch",
                "main",
                "--head-ref",
                "sync/main-into-fb-x",
            ]
        )

    def test_sync_merge_into_fb_with_default_branch_story_files_passes(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        listing = self._sync_merge_corpus(tmp_path)
        code = self._run_sync_cli(tmp_path, listing)
        captured = capsys.readouterr()
        assert "default template block in an implementation-shaped PR" not in captured.err
        assert "::error::" not in captured.out
        assert code == 0

    def test_fb_pr_story_file_differing_from_default_branch_is_judged(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        edited = story(DEFAULT_SECTION, jira_key="METH-2", goal="Do a different thing.")
        listing = self._sync_merge_corpus(tmp_path, head={OTHER_STORY: edited})
        code = self._run_sync_cli(tmp_path, listing)
        captured = capsys.readouterr()
        assert code == 1
        assert (
            f"{OTHER_STORY} — default template block in an implementation-shaped PR"
            in captured.err
        )
        assert f"{STORY} —" not in captured.err
        assert (
            f"{STORY}: identical to main — default-branch content arriving on the FB, not judged"
        ) in captured.out
        assert f"{OTHER_STORY}: identical" not in captured.out

    def test_default_branch_pr_never_consults_default_branch_content(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        listing = self._sync_merge_corpus(tmp_path)
        calls: list[dict[str, object]] = []
        results: list[GateResult] = []
        real = check_post_exec_notes.evaluate_post_exec_gate

        def spy(*args: object, **kwargs: object) -> GateResult:
            calls.append(kwargs)
            result = real(*args, **kwargs)
            results.append(result)
            return result

        monkeypatch.setattr(check_post_exec_notes, "evaluate_post_exec_gate", spy)
        code = self._run_sync_cli(tmp_path, listing, base="origin/main")
        reason = (
            "default template block in an implementation-shaped PR — 1 changed "
            "non-markdown file(s) outside docs/stories/ (e.g. .github/workflows/ci.yml)"
        )
        assert code == 1
        assert [call.get("read_default_branch_content") for call in calls] == [None]
        assert results == [
            GateResult(
                findings=(GateFinding(OTHER_STORY, reason), GateFinding(STORY, reason)),
                evaluated=(OTHER_STORY, STORY),
                closure_shaped=True,
                outside_paths=(self.SYNC_OUTSIDE_FILE,),
            )
        ]
        assert "identical to" not in capsys.readouterr().out

    def test_missing_changed_file_list_is_an_error(self, tmp_path: Path) -> None:
        code = check_post_exec_notes.main(
            ["--repo-root", str(tmp_path), "--changed-files-from", str(tmp_path / "nope.txt")]
        )
        assert code == 1


# ---------------------------------------------------------------------------
# Portability: reusable workflow, wrapper, adopter caller, inventory
# ---------------------------------------------------------------------------


REUSABLE = REPO_ROOT / ".github" / "workflows" / "post-exec-notes-gate.yml"
WRAPPER_DEST = ".github/workflows/flywheel-story-post-exec-gate.yml"
CONSUMER_DEST = ".github/workflows/story-post-exec-gate.yml"


class TestWorkflowWiring:
    def test_reusable_workflow_only_invokes_the_package_cli(self) -> None:
        content = REUSABLE.read_text(encoding="utf-8")
        assert "workflow_call" in content
        assert "methodology_framework.check_post_exec_notes" in content
        assert '--base-ref "origin/$BASE_REF"' in content
        assert '--head-ref "$HEAD_REF"' in content
        assert '--pr-title "$PR_TITLE"' in content
        assert '--default-branch "$DEFAULT_BRANCH"' in content
        assert "HEAD_REF: ${{ github.head_ref }}" in content
        assert "PR_TITLE: ${{ github.event.pull_request.title }}" in content
        assert "post_exec_gate" not in content, "gate policy must not leak into workflow shell"

    def test_flywheel_ci_calls_the_reusable_workflow(self) -> None:
        content = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        assert "./.github/workflows/post-exec-notes-gate.yml" in content

    def test_wrapper_template_guards_version_and_pins_the_reusable(self) -> None:
        wrapper = (
            REPO_ROOT
            / "src/methodology_framework/templates/github_workflows/wrappers"
            / "flywheel-story-post-exec-gate.yml"
        ).read_text(encoding="utf-8")
        expected_version = (REPO_ROOT / ".flywheel" / "version").read_text().strip()
        assert "./.github/workflows/flywheel-version-guard.yml" in wrapper
        assert (
            "invoice-cloud/Flywheel/.github/workflows/post-exec-notes-gate.yml"
            f"@{expected_version}" in wrapper
        )

    def test_consumer_caller_delegates_to_the_wrapper(self) -> None:
        consumer = (
            REPO_ROOT
            / "src/methodology_framework/templates/github_workflows/consumer"
            / "story-post-exec-gate.yml"
        ).read_text(encoding="utf-8")
        parsed = yaml.safe_load(consumer)
        assert "pull_request" in parsed[True]
        assert parsed["jobs"]["post-exec-gate"]["uses"] == f"./{WRAPPER_DEST}"

    @pytest.mark.parametrize("dest", [WRAPPER_DEST, CONSUMER_DEST])
    def test_new_managed_files_are_in_the_inventory(self, dest: str) -> None:
        assert dest in SKELETON_INVENTORY
        assert dest in [target for _, target in TEMPLATE_MAP]

    def test_destination_classes(self) -> None:
        assert WRAPPER_DEST in WRAPPER_DESTINATIONS
        assert CONSUMER_DEST in CONSUMER_WORKFLOW_DESTINATIONS


# ---------------------------------------------------------------------------
# Scoping block maps every acceptance criterion (METH-160)
# ---------------------------------------------------------------------------

_PACKAGED_TEMPLATE = (
    resources.files("methodology_framework")
    .joinpath("templates", "stories", "_template.md")
    .read_text(encoding="utf-8")
)
_TEMPLATE_AC_BULLETS = (
    "- <testable, concrete bullet — exact paths, commands, JSON shapes, or expected outputs>\n"
    "- <testable, concrete bullet 2>\n"
    "- <...>\n"
)
_TEMPLATE_PLAYBOOK_VERSION_LINE = (
    'playbook_version: ""    # written by the router as <id>@<version>; '
    "read into the sidecar's executed_under.playbook\n"
)
ROUTER_AT_COVERAGE_FLOOR = "meth-router@1.15.0"


def template_story(
    ac_bullets: list[str],
    entries: list[str],
    *,
    populated: bool = True,
    jira_key: str = "METH-1",
    playbook_version: str | None = ROUTER_AT_COVERAGE_FLOOR,
) -> str:
    """A story built from the packaged template, with *ac_bullets* and *entries* filled in.

    The scoping block is stamped *playbook_version* (``None`` drops the key), so a
    fixture is judged by the coverage check unless it opts out of the stamp.
    """
    content = _PACKAGED_TEMPLATE.replace("jira_key: null", f"jira_key: {jira_key}")
    assert _TEMPLATE_PLAYBOOK_VERSION_LINE in content, "packaged template's stamp line drifted"
    content = content.replace(
        _TEMPLATE_PLAYBOOK_VERSION_LINE,
        "" if playbook_version is None else f'playbook_version: "{playbook_version}"\n',
    )
    assert _TEMPLATE_AC_BULLETS in content, "packaged template's AC bullets drifted"
    content = content.replace(
        _TEMPLATE_AC_BULLETS, "".join(f"- {bullet}\n" for bullet in ac_bullets)
    )
    assert "ac_verification_approach: []" in content
    content = content.replace(
        "ac_verification_approach: []",
        "ac_verification_approach:"
        + (
            "".join(f"\n  - {yaml.safe_dump(entry).splitlines()[0]}" for entry in entries)
            if entries
            else " []"
        ),
    )
    if populated:
        head, _, _ = content.rpartition(POST_EXEC_HEADING)
        content = head + POPULATED_SECTION
    return content


THREE_ACS = [
    "The reader returns three bullets for `docs/x.md`.",
    "The gate prints `maps 2 of 3` for a short list.",
    "`python -m pytest tests/ -q` is green.",
]
IMPL_FILE = "src/methodology_framework/thing.py"


SEVEN_ACS = [f"Concrete, checkable bullet number {n}." for n in range(1, 8)]
FIVE_GROUPED_ENTRIES = [
    "AC 1: unit test",
    "AC 2: unit test",
    "AC 3-4: unit tests",
    "AC 5-6: full suite",
    "AC 7: grep",
]


class TestAcVerificationCoverage:
    def test_coverage_check_exempts_stories_scoped_before_router_1_15_0(self) -> None:
        """METH-165 regression: a block scoped under router 1.14.0 predates the rule."""
        content = template_story(
            SEVEN_ACS, FIVE_GROUPED_ENTRIES, playbook_version="meth-router@1.14.0"
        )
        assert 'playbook_version: "meth-router@1.14.0"' in content
        result = run_gate({STORY: content, IMPL_FILE: "x = 1\n"})
        assert result.ok, [finding.reason for finding in result.findings]
        assert result.findings == ()

    def test_coverage_check_applies_at_router_1_15_0(self) -> None:
        content = template_story(
            SEVEN_ACS, FIVE_GROUPED_ENTRIES, playbook_version="meth-router@1.15.0"
        )
        result = run_gate({STORY: content, IMPL_FILE: "x = 1\n"})
        assert [finding.reason for finding in result.findings] == [
            "scoping block maps 5 of 7 acceptance criteria — ac_verification_approach "
            "needs one entry per AC (router step 11)"
        ]

    def test_coverage_check_exempts_missing_playbook_version(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        content = template_story(SEVEN_ACS, FIVE_GROUPED_ENTRIES, playbook_version=None)
        assert "playbook_version" not in content.split(POST_EXEC_HEADING)[0]
        with caplog.at_level(logging.INFO, logger="methodology_framework.post_exec_gate"):
            result = run_gate({STORY: content, IMPL_FILE: "x = 1\n"})
        assert result.ok, result.findings
        assert (
            f"{STORY}: ac coverage exempt — scoped under no playbook_version (floor 1.15.0)"
            in caplog.messages
        )

    @pytest.mark.parametrize(
        ("playbook_version", "exempt"),
        [
            ("meth-router@1.9.0", True),
            ("meth-router@1.14.9", True),
            ("meth-router@1.15.0", False),
            ("acme-router@1.16.0", False),
            ("router@with@ats@2.0.0", False),
            ("meth-router@latest", True),
        ],
    )
    def test_coverage_floor_compares_versions_numerically(
        self, playbook_version: str, exempt: bool, caplog: pytest.LogCaptureFixture
    ) -> None:
        content = template_story(
            SEVEN_ACS, FIVE_GROUPED_ENTRIES, playbook_version=playbook_version
        )
        with caplog.at_level(logging.INFO, logger="methodology_framework.post_exec_gate"):
            result = run_gate({STORY: content, IMPL_FILE: "x = 1\n"})
        assert result.ok is exempt
        exempt_line = (
            f"{STORY}: ac coverage exempt — scoped under {playbook_version} (floor 1.15.0)"
        )
        assert (exempt_line in caplog.messages) is exempt

    def test_closure_with_fewer_entries_than_acs_fails(self) -> None:
        content = template_story(
            THREE_ACS,
            ["AC 1: unit test on the reader", "AC 2: unit test on the gate"],
        )
        result = run_gate({STORY: content, IMPL_FILE: "x = 1\n"})
        assert not result.ok
        assert [finding.reason for finding in result.findings] == [
            "scoping block maps 2 of 3 acceptance criteria — ac_verification_approach "
            "needs one entry per AC (router step 11)"
        ]

    def test_closure_with_one_entry_per_ac_passes(self) -> None:
        content = template_story(
            THREE_ACS,
            ["AC 1: reader test", "AC 2: gate test", "AC 3: full suite"],
        )
        result = run_gate({STORY: content, IMPL_FILE: "x = 1\n"})
        assert result.ok, result.findings

    def test_entry_numbering_covers_ac_n_and_n_dot_forms(self) -> None:
        content = template_story(
            THREE_ACS,
            ["ac-1: reader test", "2. gate test", "3) full suite"],
        )
        assert run_gate({STORY: content, IMPL_FILE: "x = 1\n"}).ok
        # An unquoted ``- AC 2: ...`` entry is a YAML mapping; it still counts.
        unquoted = template_story(THREE_ACS, ["AC 1: a", "PLACEHOLDER", "AC 3: c"]).replace(
            "\n  - PLACEHOLDER", "\n  - AC 2: gate test"
        )
        assert "\n  - AC 2: gate test" in unquoted
        assert run_gate({STORY: unquoted, IMPL_FILE: "x = 1\n"}).ok
        # A number that merely appears later in the entry is not a reference.
        prose = template_story(THREE_ACS, ["AC 1: a", "covers AC 2", "AC 3: c"])
        assert [f.reason for f in run_gate({STORY: prose, IMPL_FILE: "x = 1\n"}).findings] == [
            "AC 2 has no verification entry in the scoping block"
        ]

    def test_unreferenced_ac_number_is_named(self) -> None:
        content = template_story(THREE_ACS, ["AC 1: a", "AC 1: again", "AC 3: c"])
        result = run_gate({STORY: content, IMPL_FILE: "x = 1\n"})
        assert [(f.path, f.reason) for f in result.findings] == [
            (STORY, "AC 2 has no verification entry in the scoping block")
        ]

    def test_filing_shaped_story_is_not_judged(self) -> None:
        content = template_story(THREE_ACS, [], populated=False, jira_key="null")
        assert is_default_post_exec_block(content)
        assert run_gate({STORY: content}).ok

    def test_writeback_pr_is_judged(self) -> None:
        base = template_story(THREE_ACS, ["AC 1: a"], populated=False)
        head = template_story(THREE_ACS, ["AC 1: a"])
        result = run_gate({STORY: head}, base={STORY: base})
        assert result.writeback_keys == ("METH-1",)
        assert [f.reason for f in result.findings] == [
            "scoping block maps 1 of 3 acceptance criteria — ac_verification_approach "
            "needs one entry per AC (router step 11)"
        ]


def test_ac_coverage_skips_a_markdown_only_edit_of_a_closed_story() -> None:
    """A later prose edit of a closed story is neither its closure nor a writeback."""
    closed = template_story(THREE_ACS, ["AC 1: a"])
    edited = closed.replace("is green.", "is green on CI.")
    assert edited != closed
    assert run_gate({STORY: edited}, base={STORY: closed}).ok
    assert run_gate({STORY: edited}).ok


def test_ac_coverage_reports_a_scoping_block_without_the_key() -> None:
    content = template_story(THREE_ACS, []).replace("ac_verification_approach: []\n", "")
    assert "ac_verification_approach" not in content.split("## Post-execution notes")[0]
    result = run_gate({STORY: content, IMPL_FILE: "x = 1\n"})
    assert [f.reason for f in result.findings] == [
        "scoping block maps 0 of 3 acceptance criteria — ac_verification_approach "
        "needs one entry per AC (router step 11)"
    ]


def test_identical_default_branch_paths_are_reported_in_the_result(
    caplog: pytest.LogCaptureFixture,
) -> None:
    head = {
        STORY: story(DEFAULT_SECTION, jira_key="METH-1"),
        OTHER_STORY: story(DEFAULT_SECTION, jira_key="METH-2"),
        "src/methodology_framework/thing.py": "x = 1\n",
    }
    # Differs from its head copy only by CRLF endings and two trailing spaces
    # on a mid-file line.
    crlf = head[STORY].replace("Do a thing.", "Do a thing.  ").replace("\n", "\r\n")
    assert crlf != head[STORY]
    default_branch = {STORY: crlf, OTHER_STORY: head[OTHER_STORY]}
    with caplog.at_level(logging.INFO, logger="methodology_framework.post_exec_gate"):
        result = evaluate_post_exec_gate(
            tuple(head),
            head.get,
            read_base_content=lambda _path: None,
            read_default_branch_content=default_branch.get,
        )
    assert result.ok
    assert result.default_branch_identical == (OTHER_STORY, STORY)
    assert result.evaluated == ()
    for path in (OTHER_STORY, STORY):
        assert (
            f"{path}: identical to the default branch — default-branch content arriving "
            "on the FB, not judged"
        ) in caplog.messages
    assert "2 identical to the default branch, not judged" in result.format_summary()
