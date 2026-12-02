"""Tests for the fail-closed docs-only classifier (METH-79).

The contract has exactly one dangerous direction: a false "docs-only" skips real
tests silently. Every ambiguous or broken input must therefore classify as code,
and only a non-empty diff whose every path matches a caller-supplied glob may
classify as docs.
"""

from __future__ import annotations

import io
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

from methodology_framework.classify_docs_only import (
    classify_is_code,
    main,
    normalize_path,
    parse_docs_globs,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = REPO_ROOT / ".github" / "workflows"
CLASSIFIER_WORKFLOW = WORKFLOWS_DIR / "classify-docs-only.yml"
CI_WORKFLOW = WORKFLOWS_DIR / "ci.yml"
WRAPPER_TEMPLATE = (
    REPO_ROOT
    / "src"
    / "methodology_framework"
    / "templates"
    / "github_workflows"
    / "wrappers"
    / "flywheel-classify-docs-only.yml"
)

# Flywheel's own globs, as wired in ci.yml. Deliberately narrow.
FLYWHEEL_GLOBS: tuple[str, ...] = (
    "docs/stories/**",
    "docs/retrospectives/**",
    "docs/session-handoff*.md",
    "methodology/followups.md",
)


def _load(path: Path) -> dict[Any, Any]:
    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(workflow, dict)
    return workflow


class TestClassifyIsCode:
    """Classification semantics lifted from control-tower's `changes` job."""

    def test_all_docs_files_are_not_code(self) -> None:
        changed = [
            "docs/stories/stories/some-story.md",
            "docs/retrospectives/phase-9-retro.md",
            "docs/session-handoff-2026-08-18.md",
            "methodology/followups.md",
        ]
        assert classify_is_code(changed, FLYWHEEL_GLOBS) is False

    def test_mixed_diff_is_code(self) -> None:
        changed = ["docs/stories/stories/some-story.md", "src/methodology_framework/jira_sync.py"]
        assert classify_is_code(changed, FLYWHEEL_GLOBS) is True

    def test_empty_diff_is_code(self) -> None:
        assert classify_is_code([], FLYWHEEL_GLOBS) is True

    def test_blank_only_diff_is_code(self) -> None:
        assert classify_is_code(["", "   "], FLYWHEEL_GLOBS) is True

    def test_empty_glob_set_is_code(self) -> None:
        """An absent/empty docs-globs input must never classify anything as docs."""
        assert classify_is_code(["docs/stories/stories/some-story.md"], ()) is True

    @pytest.mark.parametrize(
        "path",
        [
            "README.md",
            "docs/flywheel-skeleton-materializer.md",
            "methodology/templates/story.md",
            "CLAUDE.md",
        ],
    )
    def test_markdown_that_tests_read_is_code(self, path: str) -> None:
        """Flywheel's excluded markdown (doc-literal / template tie tests) is code."""
        assert classify_is_code([path], FLYWHEEL_GLOBS) is True

    def test_leading_dot_slash_is_stripped_prefix_wise(self) -> None:
        assert classify_is_code(["./docs/stories/stories/a.md"], FLYWHEEL_GLOBS) is False

    @pytest.mark.parametrize(
        "path",
        [
            "docs/stories/../../src/methodology_framework/jira_sync.py",
            "docs/stories/../src/x.py",
            "/docs/stories/a.md",
        ],
    )
    def test_traversal_and_absolute_paths_are_code(self, path: str) -> None:
        """A path that cannot be judged against repo-relative globs is code."""
        assert classify_is_code([path], FLYWHEEL_GLOBS) is True


class TestGlobEdgeCases:
    """Dotted paths and separator semantics — the L8 `lstrip` lesson's code shape."""

    @pytest.mark.parametrize(
        "path",
        [".github/workflows/ci.yml", ".flywheel/version", ".gitattributes"],
    )
    def test_dotted_paths_are_not_eaten_by_normalization(self, path: str) -> None:
        assert normalize_path(path) == path
        assert classify_is_code([path], ("docs/**", "*.md")) is True

    def test_dotted_directory_glob_matches_only_under_that_directory(self) -> None:
        assert classify_is_code([".github/docs/a.md"], (".github/docs/**",)) is False
        assert classify_is_code(["github/docs/a.md"], (".github/docs/**",)) is True

    def test_single_star_does_not_cross_separators(self) -> None:
        assert classify_is_code(["docs/a.md"], ("docs/*",)) is False
        assert classify_is_code(["docs/stories/a.md"], ("docs/*",)) is True

    def test_double_star_crosses_separators(self) -> None:
        assert classify_is_code(["docs/stories/nested/a.md"], ("docs/**",)) is False

    def test_dot_in_glob_is_literal_not_a_wildcard(self) -> None:
        globs = ("methodology/followups.md",)
        assert classify_is_code(["methodology/followupsXmd"], globs) is True

    def test_double_star_middle_segment_matches_zero_segments(self) -> None:
        assert classify_is_code(["docs/a.md"], ("docs/**/*.md",)) is False
        assert classify_is_code(["docs/x/y/a.md"], ("docs/**/*.md",)) is False


class TestParseDocsGlobs:
    """The workflow input accepts newline- or comma-separated globs."""

    def test_newline_separated(self) -> None:
        assert parse_docs_globs("docs/**\nmethodology/followups.md\n") == (
            "docs/**",
            "methodology/followups.md",
        )

    def test_comma_separated(self) -> None:
        assert parse_docs_globs("docs/**, methodology/followups.md") == (
            "docs/**",
            "methodology/followups.md",
        )

    def test_blank_input_yields_no_globs(self) -> None:
        assert parse_docs_globs("\n  \n,,") == ()


class TestCli:
    """CLI contract: prints `code=<bool>`, exits 0, fails closed on any error."""

    def _run(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        stdin: str,
        *argv: str,
    ) -> str:
        monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
        assert main(list(argv)) == 0
        return capsys.readouterr().out.strip()

    def test_docs_only_diff_prints_false(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        out = self._run(
            monkeypatch,
            capsys,
            "docs/stories/stories/a.md\nmethodology/followups.md\n",
            "--docs-globs",
            "\n".join(FLYWHEEL_GLOBS),
        )
        assert out == "code=false"

    def test_mixed_diff_prints_true(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        out = self._run(
            monkeypatch,
            capsys,
            "docs/stories/stories/a.md\nsrc/methodology_framework/jira_sync.py\n",
            "--docs-globs",
            "\n".join(FLYWHEEL_GLOBS),
        )
        assert out == "code=true"

    def test_unreadable_stdin_fails_closed(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        class Exploding(io.StringIO):
            def read(self, *args: object, **kwargs: object) -> str:
                raise OSError("stdin went away")

        monkeypatch.setattr(sys, "stdin", Exploding())
        assert main(["--docs-globs", "docs/**"]) == 0
        captured = capsys.readouterr()
        assert captured.out.strip() == "code=true"
        assert "treating diff as code" in captured.err

    def test_empty_stdin_fails_closed(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        out = self._run(monkeypatch, capsys, "", "--docs-globs", "docs/**")
        assert out == "code=true"

    def test_omitted_globs_fail_closed(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        out = self._run(monkeypatch, capsys, "docs/stories/stories/a.md\n")
        assert out == "code=true"


class TestReusableWorkflowContract:
    """Structural contract of the reusable classifier workflow."""

    def setup_method(self) -> None:
        self.wf = _load(CLASSIFIER_WORKFLOW)
        self.job = self.wf["jobs"]["classify-docs-only"]

    def test_workflow_call_with_docs_globs_input(self) -> None:
        call = self.wf[True]["workflow_call"]
        docs_globs = call["inputs"]["docs-globs"]
        assert docs_globs["type"] == "string"
        assert docs_globs["required"] is False
        assert docs_globs["default"] == "", "an empty docs-globs input must classify as code"

    def test_code_output_is_exported_from_the_classify_job(self) -> None:
        call = self.wf[True]["workflow_call"]
        assert call["outputs"]["code"]["value"] == "${{ jobs.classify-docs-only.outputs.code }}"
        assert self.job["outputs"]["code"] == "${{ steps.filter.outputs.code }}"

    def test_no_paths_filters_or_skip_ci(self) -> None:
        assert "paths" not in self.wf[True]
        assert "paths-ignore" not in self.wf[True]
        for step in self.job["steps"]:
            assert "skip ci" not in str(step.get("run", "")), (
                "[skip ci] leaves required checks unreported; gating on the output is the fix"
            )

    def test_classification_step_seeds_code_true_before_any_early_exit(self) -> None:
        run = next(s for s in self.job["steps"] if s.get("id") == "filter")["run"]
        seed_index = run.index('echo "code=true" >> "$GITHUB_OUTPUT"')
        assert seed_index < run.index("$EVENT_NAME"), (
            "the fail-closed default must be written before any branch can exit"
        )

    @pytest.mark.parametrize(
        "guard",
        [
            '[ "$EVENT_NAME" != "pull_request" ]',
            '[ -z "$BASE_SHA" ] || [ -z "$HEAD_SHA" ]',
            "! git diff --name-only",
            "[ ! -s changed-files.txt ]",
            "Classifier failed",
        ],
    )
    def test_every_fail_closed_guard_is_present(self, guard: str) -> None:
        run = next(s for s in self.job["steps"] if s.get("id") == "filter")["run"]
        assert guard in run, f"missing fail-closed guard: {guard}"

    def test_policy_lives_in_the_package_cli(self) -> None:
        run = next(s for s in self.job["steps"] if s.get("id") == "filter")["run"]
        assert "python -m methodology_framework.classify_docs_only" in run


class TestManagedWrapperContract:
    """Wrapper contract beyond the producer-derived pin tests (METH-75)."""

    def setup_method(self) -> None:
        self.wf = _load(WRAPPER_TEMPLATE)

    def test_docs_globs_passthrough(self) -> None:
        assert self.wf[True]["workflow_call"]["inputs"]["docs-globs"]["default"] == ""
        assert self.wf["jobs"]["classify-docs-only"]["with"]["docs-globs"] == (
            "${{ inputs.docs-globs }}"
        )

    def test_code_output_is_re_exported_through_workflow_call_outputs(self) -> None:
        outputs = self.wf[True]["workflow_call"]["outputs"]
        assert outputs["code"]["value"] == "${{ jobs.classify-docs-only.outputs.code }}"

    def test_calls_the_pinned_reusable_after_the_version_guard(self) -> None:
        job = self.wf["jobs"]["classify-docs-only"]
        assert job["needs"] == "version-guard"
        assert job["uses"].startswith(
            "invoice-cloud/Flywheel/.github/workflows/classify-docs-only.yml@v"
        )


class TestFlywheelDogfood:
    """Flywheel's own ci.yml wires the classifier with narrow globs."""

    def setup_method(self) -> None:
        self.wf = _load(CI_WORKFLOW)
        self.jobs = self.wf["jobs"]

    def test_changes_job_calls_the_local_reusable_with_the_narrow_globs(self) -> None:
        job = self.jobs["changes"]
        assert job["uses"] == "./.github/workflows/classify-docs-only.yml"
        assert job["with"]["install_from_local"] is True
        globs = parse_docs_globs(job["with"]["docs-globs"])
        assert globs == FLYWHEEL_GLOBS

    @pytest.mark.parametrize("job_name", ["lint-typecheck-test", "workflow-lint"])
    def test_heavy_lanes_are_gated_on_the_classifier(self, job_name: str) -> None:
        job = self.jobs[job_name]
        assert job["needs"] == ["changes"]
        assert job["if"] == "needs.changes.outputs.code == 'true'"

    def test_post_exec_gate_is_not_gated(self) -> None:
        job = self.jobs["story-post-exec-gate"]
        assert "needs" not in job, "docs-only PRs are exactly what this gate evaluates"
        assert job["if"] == "github.event_name == 'pull_request'"

    def test_triggers_carry_no_path_filters(self) -> None:
        triggers = self.wf[True]
        for event in triggers.values():
            assert "paths" not in event
            assert "paths-ignore" not in event

    def test_excluded_markdown_is_classified_as_code_by_the_wired_globs(self) -> None:
        globs = parse_docs_globs(self.jobs["changes"]["with"]["docs-globs"])
        for path in ("README.md", "docs/flywheel-skeleton-materializer.md"):
            assert classify_is_code([path], globs) is True
