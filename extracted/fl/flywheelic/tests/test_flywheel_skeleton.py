"""Tests for Flywheel skeleton inventory and manifest model."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from importlib import resources
from pathlib import Path

import pytest

from methodology_framework import check_workflow_pr_filters as workflow_pr_filters_cli
from methodology_framework.flywheel_skeleton import (
    CONSUMER_WORKFLOW_DESTINATIONS,
    MANIFEST_PATH,
    SEED_ONCE_EXACT_PATHS,
    SKELETON_INVENTORY,
    TEMPLATE_MAP,
    SkeletonManifest,
    build_manifest,
    check_manifest_class_b_exclusion,
    check_skeleton_content,
    check_skeleton_files,
    check_workflow_pr_filters,
    classify_seed_once_path,
)
from methodology_framework.materialize_flywheel_skeleton import materialize

# ---------------------------------------------------------------------------
# Required paths — each must appear in SKELETON_INVENTORY.
# Removing any path from the inventory must cause a test failure.
# ---------------------------------------------------------------------------

REQUIRED_PATHS: tuple[str, ...] = (
    ".flywheel/version",
    ".flywheel/playbook-bindings.yml",
    ".github/workflows/flywheel-build-and-register.yml",
    ".github/workflows/flywheel-classify-docs-only.yml",
    ".github/workflows/flywheel-populate-story-acus.yml",
    ".github/workflows/flywheel-sync.yml",
    ".github/workflows/flywheel-version-guard.yml",
    ".github/workflows/flywheel-materialize.yml",
    ".github/workflows/flywheel-story-post-exec-gate.yml",
    ".github/workflows/flywheel-test-folder-pr-check.yml",
    ".github/workflows/flywheel-test-story-evidence-gate.yml",
    ".github/workflows/story-post-exec-gate.yml",
    ".github/workflows/test-folder-pr-check.yml",
    ".github/workflows/test-story-evidence-gate.yml",
    ".github/workflows/story-pr-test-suite.yml",
    ".github/workflows/flywheel-story-lint.yml",
    ".github/workflows/story-lint.yml",
    ".github/workflows/claude-review.yml",
    ".github/workflows/flywheel-jira-close-on-merge.yml",
    ".github/workflows/jira-close-on-merge.yml",
    ".github/workflows/flywheel-writeback-merge.yml",
    ".github/workflows/writeback-merge.yml",
    ".claude/skills/flywheel-pr-review/SKILL.md",
    ".claude/skills/flywheel-story-author/SKILL.md",
    ".agents/skills/flywheel-story-set-author/SKILL.md",
    ".agents/skills/flywheel-story-set-author/references/bot-instructions.md",
    "methodology/playbooks/router-base.body.md",
    "docs/stories/_template.md",
    "methodology/templates/execution-recipe.template.md",
    ".gitattributes",
)

REPO_ROOT = Path(__file__).resolve().parents[1]

NORMALIZATION_LINES: tuple[str, ...] = (
    "* text=auto",
    "*.sh text eol=lf",
    "*.yml text eol=lf",
    "*.yaml text eol=lf",
    "*.pptx binary",
)


def _packaged_gitattributes() -> str:
    return (
        resources.files("methodology_framework")
        .joinpath("templates/repo/.gitattributes")
        .read_text(encoding="utf-8")
    )


class TestSkeletonInventory:
    """Skeleton inventory path-membership tests."""

    @pytest.mark.parametrize("path", REQUIRED_PATHS)
    def test_required_path_in_inventory(self, path: str) -> None:
        assert path in SKELETON_INVENTORY, (
            f"Required skeleton path missing from SKELETON_INVENTORY: {path}"
        )

    def test_inventory_is_tuple(self) -> None:
        assert isinstance(SKELETON_INVENTORY, tuple)

    def test_inventory_has_no_duplicates(self) -> None:
        assert len(SKELETON_INVENTORY) == len(set(SKELETON_INVENTORY))

    def test_inventory_paths_are_relative(self) -> None:
        for path in SKELETON_INVENTORY:
            assert not path.startswith("/"), f"Path must be relative: {path}"

    def test_manifest_path_is_not_in_inventory(self) -> None:
        assert MANIFEST_PATH not in SKELETON_INVENTORY, (
            "skeleton-manifest.json is a generated output, not a source template"
        )

    def test_stale_caller_removed_from_inventory(self) -> None:
        assert ".github/workflows/populate-story-acus-caller.yml" not in SKELETON_INVENTORY, (
            "the stale populate-story-acus-caller.yml must no longer be in the skeleton"
        )

    def test_inventory_matches_template_map_destinations(self) -> None:
        destinations = [dest for _, dest in TEMPLATE_MAP]
        assert len(destinations) == len(set(destinations))
        assert set(SKELETON_INVENTORY) == set(destinations)

    def test_materialize_caller_is_a_consumer_workflow(self) -> None:
        assert ".github/workflows/flywheel-materialize.yml" in CONSUMER_WORKFLOW_DESTINATIONS, (
            "the caller carries binding tokens, so it must be rendered, not copied verbatim"
        )

    def test_story_lint_caller_is_copied_verbatim(self) -> None:
        assert ".github/workflows/story-lint.yml" in [target for _, target in TEMPLATE_MAP], (
            "the lint caller must be materialized, not merely inventoried"
        )
        assert ".github/workflows/story-lint.yml" not in CONSUMER_WORKFLOW_DESTINATIONS, (
            "the lint caller carries no binding tokens, so it is a plain copy"
        )

    def test_claude_review_is_mapped_and_copied_verbatim(self) -> None:
        assert (".github/workflows/claude-review.yml") in [target for _, target in TEMPLATE_MAP], (
            "the review workflow must be materialized, not merely inventoried"
        )
        assert ".github/workflows/claude-review.yml" not in CONSUMER_WORKFLOW_DESTINATIONS, (
            "the review workflow carries no binding tokens, so it is a plain copy"
        )

    def test_review_skill_is_mapped_and_copied_verbatim(self) -> None:
        skill = ".claude/skills/flywheel-pr-review/SKILL.md"
        assert skill in [target for _, target in TEMPLATE_MAP], (
            "the workflow's prompt names the skill, so the skill must materialize with it"
        )
        assert skill not in CONSUMER_WORKFLOW_DESTINATIONS, (
            "the skill carries no binding tokens, so it is a plain copy"
        )

    def test_check_skeleton_files_reports_a_missing_story_set_author_skill(
        self, tmp_path: Path
    ) -> None:
        skill = ".agents/skills/flywheel-story-set-author/SKILL.md"
        materialize(
            repo_root=tmp_path,
            flywheel_version="v0.4.16",
            flywheel_package_version="0.4.16",
            repo="invoice-cloud/test-repo",
            project_key="TEST",
            playbook_id="test-router",
            req_doc_path="docs/requirements.md",
            story_path_pattern="docs/stories/{phase1,phase2}/",
            config_doc_path=".flywheel/playbook-bindings.yml",
            mode="direct",
        )
        (tmp_path / skill).unlink()
        assert skill in check_skeleton_files(tmp_path)


class TestRootGitattributesTemplate:
    """The packaged root .gitattributes normalizes line endings and nothing else."""

    def test_template_is_mapped_and_copied_verbatim(self) -> None:
        assert ".gitattributes" in [target for _, target in TEMPLATE_MAP], (
            "the root .gitattributes must be materialized, not merely inventoried"
        )
        assert ".gitattributes" not in CONSUMER_WORKFLOW_DESTINATIONS, (
            "the root .gitattributes carries no binding tokens, so it is a plain copy"
        )

    def test_template_carries_every_normalization_line(self) -> None:
        attributes = self._attribute_lines()

        for line in NORMALIZATION_LINES:
            assert line in attributes, f"packaged .gitattributes is missing: {line}"

    def test_template_carries_no_other_attribute(self) -> None:
        extra = [line for line in self._attribute_lines() if line not in NORMALIZATION_LINES]

        assert extra == [], (
            "the root .gitattributes is line-ending normalization only; repo-specific "
            "attributes belong in a subdirectory .gitattributes beside the files they "
            f"govern, not here: {extra}"
        )

    def test_in_repo_root_file_matches_the_template(self) -> None:
        template = (
            REPO_ROOT / "src" / "methodology_framework" / "templates" / "repo" / ".gitattributes"
        )
        root = REPO_ROOT / ".gitattributes"

        assert root.read_bytes() == template.read_bytes(), (
            f"{root.relative_to(REPO_ROOT)} has drifted from "
            f"{template.relative_to(REPO_ROOT)}. The template is upstream, always: edit the "
            "template and re-copy it over the in-repo copy, never the other way round."
        )

    @staticmethod
    def _attribute_lines() -> list[str]:
        return [
            stripped
            for line in _packaged_gitattributes().splitlines()
            if (stripped := line.strip()) and not stripped.startswith("#")
        ]


class TestClassBExclusion:
    """Class B (seed-once) paths are product-owned and never manifest-tracked."""

    CLASS_B_PATHS: tuple[str, ...] = (
        "docs/requirements.md",
        "docs/review-checklist.md",
        "docs/stories/epic0-bootstrap/epic.md",
        "docs/stories/epic0-bootstrap/loop-smoke-runway.md",
    )

    @pytest.mark.parametrize("path", CLASS_B_PATHS)
    def test_class_b_path_not_in_inventory(self, path: str) -> None:
        assert path not in SKELETON_INVENTORY

    def test_seed_templates_not_in_template_map(self) -> None:
        sources = [parts for parts, _ in TEMPLATE_MAP if parts is not None]
        assert not any("seed" in parts for parts in sources), (
            "seed templates must never be materialized as managed skeleton files"
        )

    @pytest.mark.parametrize("path", CLASS_B_PATHS)
    def test_classify_seed_once_path_matches(self, path: str) -> None:
        assert classify_seed_once_path(path) is not None

    @pytest.mark.parametrize(
        "path",
        [
            "docs/stories/_template.md",
            "docs/stories/some-story/some-story.md",
            "docs/design.md",
            ".github/workflows/flywheel-materialize.yml",
            "methodology/epic.md",
        ],
    )
    def test_classify_seed_once_path_ignores_managed_and_product_paths(self, path: str) -> None:
        assert classify_seed_once_path(path) is None

    @pytest.mark.parametrize(
        ("path", "expected"),
        [
            ("./docs/requirements.md", "seed-once requirements document"),
            ("././docs/requirements.md", "seed-once requirements document"),
            ("./docs/review-checklist.md", "seed-once review checklist"),
        ],
    )
    def test_classify_seed_once_path_strips_only_a_leading_dot_slash(
        self, path: str, expected: str
    ) -> None:
        assert classify_seed_once_path(path) == expected

    def test_each_exact_seed_once_path_reports_its_own_reason(self) -> None:
        """One shared reason string mislabels every path but the first."""
        reasons = {path: classify_seed_once_path(path) for path in SEED_ONCE_EXACT_PATHS}
        assert reasons == {
            "docs/requirements.md": "seed-once requirements document",
            "docs/review-checklist.md": "seed-once review checklist",
        }

    def test_classify_seed_once_path_keeps_dotted_segments_intact(self) -> None:
        """``lstrip("./")`` ate the leading dot of dotfile paths, corrupting them."""
        assert classify_seed_once_path(".github/workflows/flywheel-materialize.yml") is None
        assert classify_seed_once_path("./.github/epic.md") is None

    @pytest.mark.parametrize("path", CLASS_B_PATHS)
    def test_manifest_containing_class_b_path_fails(self, tmp_path: Path, path: str) -> None:
        manifest_file = tmp_path / MANIFEST_PATH
        manifest_file.parent.mkdir(parents=True, exist_ok=True)
        manifest_file.write_text(
            json.dumps({"files": [".flywheel/version", path]}),
            encoding="utf-8",
        )

        errors = check_manifest_class_b_exclusion(tmp_path)
        assert len(errors) == 1
        assert path in errors[0]

    def test_clean_manifest_passes(self, tmp_path: Path) -> None:
        manifest_file = tmp_path / MANIFEST_PATH
        manifest_file.parent.mkdir(parents=True, exist_ok=True)
        manifest_file.write_text(
            json.dumps({"files": list(SKELETON_INVENTORY)}),
            encoding="utf-8",
        )
        assert check_manifest_class_b_exclusion(tmp_path) == []

    def test_missing_manifest_is_not_an_error(self, tmp_path: Path) -> None:
        assert check_manifest_class_b_exclusion(tmp_path) == []


class TestManifestPath:
    """Manifest output path tests."""

    def test_manifest_path_value(self) -> None:
        assert MANIFEST_PATH == ".flywheel/skeleton-manifest.json"


class TestSkeletonManifest:
    """Manifest dataclass shape tests."""

    def test_manifest_has_required_fields(self) -> None:
        manifest = SkeletonManifest(
            flywheel_version="v0.5.0",
            flywheel_package_version="0.5.0",
            generated_at="2026-06-30T12:00:00+00:00",
            materializer_version="0.1.0",
            files=("a.txt",),
        )
        assert manifest.flywheel_version == "v0.5.0"
        assert manifest.flywheel_package_version == "0.5.0"
        assert manifest.generated_at == "2026-06-30T12:00:00+00:00"
        assert manifest.materializer_version == "0.1.0"
        assert manifest.files == ("a.txt",)

    def test_manifest_is_frozen(self) -> None:
        manifest = SkeletonManifest(
            flywheel_version="v0.5.0",
            flywheel_package_version="0.5.0",
            generated_at="2026-06-30T12:00:00+00:00",
            materializer_version="0.1.0",
            files=(),
        )
        with pytest.raises(AttributeError):
            manifest.flywheel_version = "v0.6.0"  # type: ignore[misc]

    def test_to_dict_shape(self) -> None:
        manifest = SkeletonManifest(
            flywheel_version="v0.5.0",
            flywheel_package_version="0.5.0",
            generated_at="2026-06-30T12:00:00+00:00",
            materializer_version="0.1.0",
            files=(".flywheel/version", "docs/stories/_template.md"),
        )
        d = manifest.to_dict()
        assert set(d.keys()) == {
            "flywheel_version",
            "flywheel_package_version",
            "generated_at",
            "materializer_version",
            "files",
        }
        assert isinstance(d["files"], list)

    def test_to_dict_files_is_list(self) -> None:
        manifest = SkeletonManifest(
            flywheel_version="v0.5.0",
            flywheel_package_version="0.5.0",
            generated_at="2026-06-30T12:00:00+00:00",
            materializer_version="0.1.0",
            files=("a.txt", "b.txt"),
        )
        d = manifest.to_dict()
        assert d["files"] == ["a.txt", "b.txt"]


class TestBuildManifest:
    """build_manifest() function tests."""

    def test_build_manifest_returns_skeleton_manifest(self) -> None:
        result = build_manifest(
            flywheel_version="v0.5.0",
            flywheel_package_version="0.5.0",
            materializer_version="0.1.0",
            files=SKELETON_INVENTORY,
        )
        assert isinstance(result, SkeletonManifest)

    def test_build_manifest_uses_provided_timestamp(self) -> None:
        ts = datetime(2026, 6, 30, 12, 0, 0, tzinfo=timezone.utc)
        result = build_manifest(
            flywheel_version="v0.5.0",
            flywheel_package_version="0.5.0",
            materializer_version="0.1.0",
            files=SKELETON_INVENTORY,
            generated_at=ts,
        )
        assert result.generated_at == "2026-06-30T12:00:00+00:00"

    def test_build_manifest_defaults_to_utc_now(self) -> None:
        before = datetime.now(timezone.utc)
        result = build_manifest(
            flywheel_version="v0.5.0",
            flywheel_package_version="0.5.0",
            materializer_version="0.1.0",
            files=SKELETON_INVENTORY,
        )
        after = datetime.now(timezone.utc)
        generated = datetime.fromisoformat(result.generated_at)
        assert before <= generated <= after

    def test_build_manifest_preserves_files(self) -> None:
        files = (".flywheel/version", "docs/stories/_template.md")
        result = build_manifest(
            flywheel_version="v0.5.0",
            flywheel_package_version="0.5.0",
            materializer_version="0.1.0",
            files=files,
        )
        assert result.files == files

    def test_build_manifest_to_dict_roundtrip(self) -> None:
        ts = datetime(2026, 6, 30, 12, 0, 0, tzinfo=timezone.utc)
        result = build_manifest(
            flywheel_version="v0.5.0",
            flywheel_package_version="0.5.0",
            materializer_version="0.1.0",
            files=SKELETON_INVENTORY,
            generated_at=ts,
        )
        d = result.to_dict()
        assert d["flywheel_version"] == "v0.5.0"
        assert d["flywheel_package_version"] == "0.5.0"
        assert d["generated_at"] == "2026-06-30T12:00:00+00:00"
        assert d["materializer_version"] == "0.1.0"
        assert isinstance(d["files"], list)
        assert len(d["files"]) == len(SKELETON_INVENTORY)


# ---------------------------------------------------------------------------
# Content validation — check_skeleton_content
# ---------------------------------------------------------------------------


def _write_inventory_file(repo_root: Path, rel_path: str, content: str) -> None:
    """Helper to write content into a skeleton inventory file."""
    full = repo_root / rel_path
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(content, encoding="utf-8")


class TestCheckSkeletonContentPlaceholder:
    """Detection (a): unsubstituted YOUR_[A-Z_]+ placeholders."""

    def test_placeholder_hit(self, tmp_path: Path) -> None:
        _write_inventory_file(
            tmp_path,
            ".github/workflows/sync-stories-to-jira.yml",
            "project_key: YOUR_PROJECT_KEY\n",
        )
        findings = check_skeleton_content(tmp_path)
        assert any("unsubstituted placeholder: YOUR_PROJECT_KEY" in f for f in findings)

    def test_placeholder_boundary_your_alone_does_not_match(self, tmp_path: Path) -> None:
        _write_inventory_file(
            tmp_path,
            ".github/workflows/sync-stories-to-jira.yml",
            "project_key: YOUR_\n",
        )
        findings = check_skeleton_content(tmp_path)
        assert not any("unsubstituted placeholder" in f for f in findings)

    def test_placeholder_boundary_your_project_key_matches(self, tmp_path: Path) -> None:
        _write_inventory_file(
            tmp_path,
            ".github/workflows/sync-stories-to-jira.yml",
            "project_key: YOUR_PROJECT_KEY\n",
        )
        findings = check_skeleton_content(tmp_path)
        assert len([f for f in findings if "unsubstituted placeholder" in f]) == 1


class TestCheckSkeletonContentDeadOrg:
    """Detection (b): dead-org whiteout59/ references in workflows only."""

    def test_dead_org_hit_in_workflow(self, tmp_path: Path) -> None:
        _write_inventory_file(
            tmp_path,
            ".github/workflows/sync-stories-to-jira.yml",
            "uses: whiteout59/methodology-framework/.github/workflows/sync.yml@v0.1.0\n",
        )
        findings = check_skeleton_content(tmp_path)
        assert any("dead-org reference: whiteout59/" in f for f in findings)

    def test_dead_org_non_hit_in_non_workflow_inventory_file(self, tmp_path: Path) -> None:
        _write_inventory_file(
            tmp_path,
            "methodology/playbooks/router-base.body.md",
            "| `{{REPO}}` | GitHub repo. | `whiteout59/centralized-pipeline-ui` |\n",
        )
        findings = check_skeleton_content(tmp_path)
        assert not any("dead-org reference" in f for f in findings)


class TestCheckSkeletonContentInstructionHeader:
    """Detection (c): template instruction header 'Copy this file'."""

    def test_instruction_header_hit(self, tmp_path: Path) -> None:
        _write_inventory_file(
            tmp_path,
            ".github/workflows/sync-stories-to-jira.yml",
            "# Copy this file to your repo\nname: sync\n",
        )
        findings = check_skeleton_content(tmp_path)
        assert any("template instruction header: Copy this file" in f for f in findings)


class TestCheckSkeletonContentClean:
    """A clean tree returns no findings."""

    def test_clean_tree_returns_empty(self, tmp_path: Path) -> None:
        for rel_path in SKELETON_INVENTORY:
            _write_inventory_file(tmp_path, rel_path, "clean content\n")
        findings = check_skeleton_content(tmp_path)
        assert findings == []

    def test_missing_files_are_skipped(self, tmp_path: Path) -> None:
        findings = check_skeleton_content(tmp_path)
        assert findings == []


class TestCheckSkeletonContentFindingFormat:
    """Each finding follows the <path>: <kind>: <text> format."""

    def test_finding_format_placeholder(self, tmp_path: Path) -> None:
        _write_inventory_file(
            tmp_path,
            ".github/workflows/sync-stories-to-jira.yml",
            "project_key: YOUR_PROJECT_KEY\n",
        )
        findings = check_skeleton_content(tmp_path)
        assert findings[0] == (
            ".github/workflows/sync-stories-to-jira.yml: "
            "unsubstituted placeholder: YOUR_PROJECT_KEY"
        )

    def test_finding_format_dead_org(self, tmp_path: Path) -> None:
        _write_inventory_file(
            tmp_path,
            ".github/workflows/populate-story-acus.yml",
            "uses: whiteout59/methodology-framework/.github/workflows/x.yml@v0.1.0\n",
        )
        findings = check_skeleton_content(tmp_path)
        assert any(
            f == ".github/workflows/populate-story-acus.yml: dead-org reference: whiteout59/"
            for f in findings
        )

    def test_finding_format_instruction_header(self, tmp_path: Path) -> None:
        _write_inventory_file(tmp_path, "docs/stories/_template.md", "# Copy this file\n")
        findings = check_skeleton_content(tmp_path)
        assert findings[0] == (
            "docs/stories/_template.md: template instruction header: Copy this file"
        )


def _write_workflow(repo_root: Path, name: str, content: str) -> None:
    full = repo_root / ".github" / "workflows" / name
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(content, encoding="utf-8")


class TestCheckWorkflowPrFilters:
    """Detection (d): pull_request triggers that never fire on a PR into fb/<slug>."""

    def test_branches_main_only_is_finding(self, tmp_path: Path) -> None:
        _write_workflow(tmp_path, "ci.yml", "on:\n  pull_request:\n    branches: [main]\n")
        assert check_workflow_pr_filters(tmp_path) == [
            ".github/workflows/ci.yml: pull_request filtered to ['main'] — its checks never "
            "report on a PR into fb/<slug>; add 'fb/**' or drop the filter (checklist row 2.8)"
        ]

    def test_branches_with_fb_glob_is_clean(self, tmp_path: Path) -> None:
        _write_workflow(
            tmp_path, "ci.yml", "on:\n  pull_request:\n    branches: [main, 'fb/**']\n"
        )
        assert check_workflow_pr_filters(tmp_path) == []

    @pytest.mark.parametrize("pattern", ["fb/*", "**"])
    def test_branches_with_other_accepted_spellings_is_clean(
        self, tmp_path: Path, pattern: str
    ) -> None:
        _write_workflow(tmp_path, "ci.yml", f"on:\n  pull_request:\n    branches: ['{pattern}']\n")
        assert check_workflow_pr_filters(tmp_path) == []

    def test_branches_with_merely_matching_glob_is_finding(self, tmp_path: Path) -> None:
        _write_workflow(tmp_path, "ci.yml", "on:\n  pull_request:\n    branches: ['f*']\n")
        assert len(check_workflow_pr_filters(tmp_path)) == 1

    def test_bare_pull_request_is_clean(self, tmp_path: Path) -> None:
        _write_workflow(tmp_path, "ci.yml", "on:\n  pull_request:\n  push:\n")
        assert check_workflow_pr_filters(tmp_path) == []

    def test_empty_mapping_pull_request_is_clean(self, tmp_path: Path) -> None:
        _write_workflow(tmp_path, "ci.yml", "on:\n  pull_request: {}\n")
        assert check_workflow_pr_filters(tmp_path) == []

    def test_pull_request_types_only_is_clean(self, tmp_path: Path) -> None:
        _write_workflow(tmp_path, "ci.yml", "on:\n  pull_request:\n    types: [opened]\n")
        assert check_workflow_pr_filters(tmp_path) == []

    def test_list_and_string_triggers_are_clean(self, tmp_path: Path) -> None:
        _write_workflow(tmp_path, "a.yml", "on: [push, pull_request]\n")
        _write_workflow(tmp_path, "b.yml", "on: pull_request\n")
        assert check_workflow_pr_filters(tmp_path) == []

    def test_no_pull_request_trigger_is_clean(self, tmp_path: Path) -> None:
        _write_workflow(tmp_path, "ci.yml", "on:\n  push:\n    branches: [main]\n")
        assert check_workflow_pr_filters(tmp_path) == []

    def test_branches_ignore_other_is_clean(self, tmp_path: Path) -> None:
        _write_workflow(tmp_path, "ci.yml", "on:\n  pull_request:\n    branches-ignore: [x]\n")
        assert check_workflow_pr_filters(tmp_path) == []

    def test_branches_ignore_fb_is_excludes_finding(self, tmp_path: Path) -> None:
        _write_workflow(
            tmp_path, "ci.yml", "on:\n  pull_request:\n    branches-ignore: ['fb/**']\n"
        )
        assert check_workflow_pr_filters(tmp_path) == [
            ".github/workflows/ci.yml: pull_request excludes fb/** via branches-ignore — its "
            "checks never report on a PR into fb/<slug> (checklist row 2.8)"
        ]

    def test_branches_star_star_is_clean(self, tmp_path: Path) -> None:
        _write_workflow(tmp_path, "ci.yml", "on:\n  pull_request:\n    branches: ['**']\n")
        assert check_workflow_pr_filters(tmp_path) == []

    def test_scans_every_workflow_not_only_inventory(self, tmp_path: Path) -> None:
        _write_workflow(tmp_path, "zz-adopter.yml", "on:\n  pull_request:\n    branches: [main]\n")
        _write_workflow(tmp_path, "aa-adopter.yml", "on:\n  pull_request:\n    branches: [dev]\n")
        findings = check_workflow_pr_filters(tmp_path)
        assert [f.split(":")[0] for f in findings] == [
            ".github/workflows/aa-adopter.yml",
            ".github/workflows/zz-adopter.yml",
        ]

    def test_unparseable_yaml_is_skipped_and_logged(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        _write_workflow(tmp_path, "broken.yml", "on: [pull_request\n  : : :\n")
        _write_workflow(tmp_path, "ci.yml", "on:\n  pull_request:\n    branches: [main]\n")
        with caplog.at_level("INFO", logger="methodology_framework.flywheel_skeleton"):
            findings = check_workflow_pr_filters(tmp_path)
        assert [f.split(":")[0] for f in findings] == [".github/workflows/ci.yml"]
        broken_records = [r for r in caplog.records if "broken.yml" in r.getMessage()]
        assert len(broken_records) == 1

    def test_missing_workflows_dir_is_clean(self, tmp_path: Path) -> None:
        assert check_workflow_pr_filters(tmp_path) == []

    def test_findings_do_not_reach_failing_content_errors(self, tmp_path: Path) -> None:
        _write_workflow(tmp_path, "ci.yml", "on:\n  pull_request:\n    branches: [main]\n")
        assert check_skeleton_content(tmp_path) == []

    def test_flywheel_repo_itself_is_clean(self) -> None:
        assert check_workflow_pr_filters(REPO_ROOT) == []


class TestCheckWorkflowPrFiltersCli:
    """The non-failing CLI: annotations + step-summary section, exit 0."""

    def test_findings_exit_zero_and_summary_section(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        _write_workflow(tmp_path, "ci.yml", "on:\n  pull_request:\n    branches: [main]\n")
        summary = tmp_path / "summary.md"
        summary.write_text("## Flywheel Skeleton Materialization\n", encoding="utf-8")
        monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))

        assert workflow_pr_filters_cli.main(["--repo-root", str(tmp_path)]) == 0

        err = capsys.readouterr().err
        warnings = [line for line in err.splitlines() if line.startswith("::warning::")]
        assert len(warnings) == 1
        assert ".github/workflows/ci.yml: pull_request filtered to ['main']" in warnings[0]
        text = summary.read_text(encoding="utf-8")
        assert text.startswith("## Flywheel Skeleton Materialization\n")
        assert "### Workflow trigger warnings" in text
        assert "- `.github/workflows/ci.yml: pull_request filtered to ['main']" in text

    def test_clean_repo_prints_nothing_and_writes_none(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        summary = tmp_path / "summary.md"
        monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))

        assert workflow_pr_filters_cli.main(["--repo-root", str(tmp_path)]) == 0

        captured = capsys.readouterr()
        assert captured.out == "" and captured.err == ""
        text = summary.read_text(encoding="utf-8")
        assert "### Workflow trigger warnings" in text
        assert text.rstrip().endswith("none")

    def test_no_summary_env_still_exits_zero(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
        _write_workflow(tmp_path, "ci.yml", "on:\n  pull_request:\n    branches: [main]\n")
        assert workflow_pr_filters_cli.main(["--repo-root", str(tmp_path)]) == 0
