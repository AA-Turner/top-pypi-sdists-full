"""Tests for Flywheel skeleton materializer CLI."""

from __future__ import annotations

import argparse
import json
import logging
import zipfile
from pathlib import Path

import frontmatter
import pytest
import yaml

from methodology_framework.build_playbook import (
    extract_bindings,
    extract_test_story_config,
    extract_version,
    find_unreplaced,
    substitute,
)
from methodology_framework.flywheel_skeleton import (
    MANIFEST_PATH,
    SKELETON_INVENTORY,
    STORY_PR_SUITE_PATH,
    TEMPLATE_MAP,
    WRAPPER_DESTINATIONS,
    classify_seed_once_path,
)
from methodology_framework.flywheel_workflow_refs import (
    check_workflow_refs,
)
from methodology_framework.materialize_flywheel_skeleton import (
    MATERIALIZER_VERSION,
    _read_template,
    _read_template_bytes,
    _safe_skeleton_path,
    _validate_package_version,
    build_parser,
    ensure_claude_md_import,
    main,
    materialize,
    render_seed,
)
from methodology_framework.router_skill import skill_paths

# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

SAMPLE_ARGS = {
    "flywheel_version": "v0.4.16",
    "flywheel_package_version": "0.4.16",
    "repo": "invoice-cloud/test-repo",
    "project_key": "TEST",
    "playbook_id": "test-router",
    "req_doc_path": "docs/requirements.md",
    "story_path_pattern": "docs/stories/{phase1,phase2}/",
    "config_doc_path": ".flywheel/playbook-bindings.yml",
    "mode": "direct",
}
ROUTER_SKILL_PATHS = skill_paths(SAMPLE_ARGS["repo"])


@pytest.fixture()
def materialized_repo(tmp_path: Path) -> Path:
    """Materialize a full skeleton into a temp directory and return the path."""
    materialize(repo_root=tmp_path, **SAMPLE_ARGS)
    return tmp_path


FLEET_AGENT_IDENTITIES = ["devin-ai-integration\\[bot\\]", "flywheel-loop\\[bot\\]"]
BINDINGS_REL = ".flywheel/playbook-bindings.yml"


def test_suite_lane_pin_is_added_and_removed_on_rematerialization(
    materialized_repo: Path,
) -> None:
    path = materialized_repo / STORY_PR_SUITE_PATH
    bindings = materialized_repo / BINDINGS_REL
    defaults = yaml.safe_load(bindings.read_text(encoding="utf-8"))
    assert "TEST_STORY_MODE" not in defaults
    assert "runway" not in yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"]

    pin = "example/runway/.github/workflows/standin_runway_suite_lane.yml@v1.2.3"
    run_mode = {**defaults, "TEST_STORY_MODE": "run", "TEST_FOLDER": "tests/scenarios"}
    bindings.write_text(yaml.safe_dump({**run_mode, "RUNWAY_SUITE_LANE": pin}), encoding="utf-8")
    materialize(repo_root=materialized_repo, **SAMPLE_ARGS)
    rendered = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert rendered["jobs"]["runway"]["uses"] == pin
    assert (
        STORY_PR_SUITE_PATH
        in json.loads((materialized_repo / MANIFEST_PATH).read_text(encoding="utf-8"))["files"]
    )

    bindings.write_text(yaml.safe_dump(run_mode), encoding="utf-8")
    materialize(repo_root=materialized_repo, **SAMPLE_ARGS)
    rendered = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert set(rendered["jobs"]) == {"select", "result"}
    assert yaml.safe_load(bindings.read_text(encoding="utf-8")) == run_mode


def test_materialize_rejects_nonliteral_lane_before_writing(tmp_path: Path) -> None:
    bindings = tmp_path / BINDINGS_REL
    bindings.parent.mkdir()
    pin = "example/runway/.github/workflows/suite.yml@${{foo}}"
    bindings.write_text(yaml.safe_dump({"RUNWAY_SUITE_LANE": pin}), encoding="utf-8")
    with pytest.raises(ValueError, match="RUNWAY_SUITE_LANE must be a literal"):
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)
    assert not (tmp_path / ".github").exists()


def _tree_bytes(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file()
    }


# ---------------------------------------------------------------------------
# Version validation
# ---------------------------------------------------------------------------


class TestValidatePackageVersion:
    def test_valid_version(self) -> None:
        assert _validate_package_version("0.4.16") == "0.4.16"

    def test_strips_whitespace(self) -> None:
        assert _validate_package_version("  0.4.16  ") == "0.4.16"

    def test_rejects_v_prefix(self) -> None:
        with pytest.raises(ValueError, match="Invalid Flywheel package version"):
            _validate_package_version("v0.4.16")

    def test_rejects_nonsemver(self) -> None:
        with pytest.raises(ValueError, match="Invalid Flywheel package version"):
            _validate_package_version("abc")


class TestVersionRegressionGuard:
    def test_regression_refuses_before_writing_any_file(self, tmp_path: Path) -> None:
        materialize(
            repo_root=tmp_path,
            **{**SAMPLE_ARGS, "flywheel_version": "v0.19.1", "flywheel_package_version": "0.19.1"},
        )
        before = _tree_bytes(tmp_path)

        with pytest.raises(ValueError) as exc_info:
            materialize(
                repo_root=tmp_path,
                **{
                    **SAMPLE_ARGS,
                    "flywheel_version": "v0.19.0",
                    "flywheel_package_version": "0.19.0",
                },
            )

        message = str(exc_info.value)
        assert "v0.19.1" in message
        assert "v0.19.0" in message
        assert "--allow-rollback" in message
        assert _tree_bytes(tmp_path) == before

    def test_rollback_flag_allows_lower_target_and_rewrites_pin(self, tmp_path: Path) -> None:
        materialize(
            repo_root=tmp_path,
            **{**SAMPLE_ARGS, "flywheel_version": "v0.19.1", "flywheel_package_version": "0.19.1"},
        )

        materialize(
            repo_root=tmp_path,
            **{
                **SAMPLE_ARGS,
                "flywheel_version": "v0.19.0",
                "flywheel_package_version": "0.19.0",
                "allow_rollback": True,
            },
        )

        assert (tmp_path / ".flywheel" / "version").read_text() == "v0.19.0\n"

    def test_regression_guard_allows_higher_target(self, tmp_path: Path) -> None:
        materialize(
            repo_root=tmp_path,
            **{**SAMPLE_ARGS, "flywheel_version": "v0.19.0", "flywheel_package_version": "0.19.0"},
        )
        materialize(
            repo_root=tmp_path,
            **{**SAMPLE_ARGS, "flywheel_version": "v0.19.1", "flywheel_package_version": "0.19.1"},
        )
        assert (tmp_path / ".flywheel" / "version").read_text() == "v0.19.1\n"

    def test_regression_guard_allows_equal_target(self, tmp_path: Path) -> None:
        materialize(
            repo_root=tmp_path,
            **{**SAMPLE_ARGS, "flywheel_version": "v0.19.0", "flywheel_package_version": "0.19.0"},
        )
        materialize(
            repo_root=tmp_path,
            **{**SAMPLE_ARGS, "flywheel_version": "v0.19.0", "flywheel_package_version": "0.19.0"},
        )
        assert (tmp_path / ".flywheel" / "version").read_text() == "v0.19.0\n"

    def test_regression_guard_allows_missing_pin(self, tmp_path: Path) -> None:
        materialize(
            repo_root=tmp_path,
            **{**SAMPLE_ARGS, "flywheel_version": "v0.19.0", "flywheel_package_version": "0.19.0"},
        )
        assert (tmp_path / ".flywheel" / "version").read_text() == "v0.19.0\n"

    @pytest.mark.parametrize("pin", ["", "   ", "garbage", "v1.2", "main"])
    def test_regression_guard_refuses_unparseable_pin(self, tmp_path: Path, pin: str) -> None:
        version_path = tmp_path / ".flywheel" / "version"
        version_path.parent.mkdir(parents=True)
        version_path.write_text(pin, encoding="utf-8")

        with pytest.raises(ValueError) as exc_info:
            materialize(
                repo_root=tmp_path,
                **{
                    **SAMPLE_ARGS,
                    "flywheel_version": "v0.19.0",
                    "flywheel_package_version": "0.19.0",
                },
            )

        message = str(exc_info.value)
        assert ".flywheel/version" in message
        assert repr(pin) in message
        assert "--allow-rollback" in message

    def test_rollback_flag_allows_unparseable_pin(self, tmp_path: Path) -> None:
        version_path = tmp_path / ".flywheel" / "version"
        version_path.parent.mkdir(parents=True)
        version_path.write_text("garbage", encoding="utf-8")

        materialize(
            repo_root=tmp_path,
            **{
                **SAMPLE_ARGS,
                "flywheel_version": "v0.19.0",
                "flywheel_package_version": "0.19.0",
                "allow_rollback": True,
            },
        )

        assert version_path.read_text() == "v0.19.0\n"

    def test_parser_rollback_flag_defaults_false_and_is_store_true(self) -> None:
        parser = build_parser()
        args = parser.parse_args(
            ["--repo", "owner/repo", "--project-key", "PROJ", "--playbook-id", "router"]
        )
        assert args.allow_rollback is False

        flagged = parser.parse_args(
            [
                "--repo",
                "owner/repo",
                "--project-key",
                "PROJ",
                "--playbook-id",
                "router",
                "--allow-rollback",
            ]
        )
        assert flagged.allow_rollback is True
        action = next(
            action for action in parser._actions if "--allow-rollback" in action.option_strings
        )
        assert isinstance(action, argparse._StoreTrueAction)
        assert ".flywheel/version" in parser.format_help()

    @pytest.mark.parametrize("enabled", [False, True])
    def test_main_passes_rollback_flag_to_materialize(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, enabled: bool
    ) -> None:
        import methodology_framework.materialize_flywheel_skeleton as module

        captured: list[bool] = []

        def spy_materialize(**kwargs: object) -> list[str]:
            captured.append(bool(kwargs["allow_rollback"]))
            return []

        monkeypatch.setattr(module, "materialize", spy_materialize)
        args = [
            "--repo-root",
            str(tmp_path),
            "--flywheel-version",
            "v0.19.0",
            "--flywheel-package-version",
            "0.19.0",
            "--repo",
            "invoice-cloud/test-repo",
            "--project-key",
            "TEST",
            "--playbook-id",
            "test-router",
            "--req-doc-path",
            "docs/requirements.md",
            "--story-path-pattern",
            "docs/stories/{phase1,phase2}/",
            "--config-doc-path",
            ".flywheel/playbook-bindings.yml",
            "--mode",
            "direct",
        ]
        if enabled:
            args.append("--allow-rollback")

        assert main(args) == 0
        assert captured == [enabled]

    def test_rollback_flag_rejected_for_render_seed(self, tmp_path: Path) -> None:
        with pytest.raises(SystemExit) as exc_info:
            main(
                [
                    "--render-seed",
                    "requirements",
                    "--seed-out",
                    str(tmp_path / "requirements.md"),
                    "--allow-rollback",
                    "--repo",
                    "invoice-cloud/test-repo",
                    "--project-key",
                    "TEST",
                    "--playbook-id",
                    "test-router",
                ]
            )
        assert exc_info.value.code == 2


# ---------------------------------------------------------------------------
# Full materialization
# ---------------------------------------------------------------------------


class TestMaterialize:
    def test_all_inventory_paths_exist(self, materialized_repo: Path) -> None:
        for path in SKELETON_INVENTORY:
            assert (materialized_repo / path).exists(), f"Missing: {path}"

    def test_manifest_exists(self, materialized_repo: Path) -> None:
        assert (materialized_repo / MANIFEST_PATH).exists()

    def test_manifest_shape(self, materialized_repo: Path) -> None:
        manifest = json.loads((materialized_repo / MANIFEST_PATH).read_text())
        assert manifest["flywheel_version"] == "v0.4.16"
        assert manifest["flywheel_package_version"] == "0.4.16"
        assert manifest["materializer_version"] == MATERIALIZER_VERSION
        assert "generated_at" in manifest
        assert isinstance(manifest["files"], list)
        assert len(manifest["files"]) == len(SKELETON_INVENTORY) + len(ROUTER_SKILL_PATHS)

    def test_version_file_content(self, materialized_repo: Path) -> None:
        content = (materialized_repo / ".flywheel" / "version").read_text()
        assert content.strip() == "v0.4.16"

    def test_playbook_bindings_content(self, materialized_repo: Path) -> None:
        content = (materialized_repo / ".flywheel" / "playbook-bindings.yml").read_text()
        parsed = yaml.safe_load(content)
        bindings = parsed["playbook_bindings"]
        assert bindings["PROJECT_KEY"] == "TEST"
        assert bindings["REPO"] == "invoice-cloud/test-repo"
        assert bindings["PLAYBOOK_ID"] == "test-router"
        assert bindings["REQ_DOC_PATH"] == "docs/requirements.md"
        assert bindings["STORY_PATH_PATTERN"] == "docs/stories/{phase1,phase2}/"
        assert bindings["CONFIG_DOC_PATH"] == ".flywheel/playbook-bindings.yml"
        assert parsed["AGENT_COMMIT_IDENTITIES"] == FLEET_AGENT_IDENTITIES

    @pytest.mark.parametrize("dest", [d for d in WRAPPER_DESTINATIONS if "version-guard" not in d])
    def test_wrapper_refs_stamped(self, materialized_repo: Path, dest: str) -> None:
        content = (materialized_repo / dest).read_text()
        assert "v0.4.16" in content or "0.4.16" in content, f"Version not stamped in {dest}"

    def test_templates_sourced_from_package(self, materialized_repo: Path) -> None:
        for source_parts, dest_rel in TEMPLATE_MAP:
            if source_parts is None:
                continue
            dest_path = materialized_repo / dest_rel
            assert dest_path.exists(), f"Template not materialized: {dest_rel}"
            assert dest_path.stat().st_size > 0, f"Empty template: {dest_rel}"


# ---------------------------------------------------------------------------
# Root .gitattributes ownership
# ---------------------------------------------------------------------------


class TestRouterSkill:
    def test_materialize_writes_both_files(self, materialized_repo: Path) -> None:
        assert ROUTER_SKILL_PATHS == (
            ".agents/skills/flywheel-router-test-repo/SKILL.md",
            ".agents/skills/flywheel-router-test-repo/references/CHANGELOG.md",
        )
        for rel in ROUTER_SKILL_PATHS:
            assert (materialized_repo / rel).is_file(), f"Missing: {rel}"

    def test_both_files_are_listed_in_the_manifest(self, materialized_repo: Path) -> None:
        manifest = json.loads((materialized_repo / MANIFEST_PATH).read_text())
        for rel in ROUTER_SKILL_PATHS:
            assert rel in manifest["files"]

    def test_skill_is_rendered_with_the_bindings(self, materialized_repo: Path) -> None:
        skill = (materialized_repo / ROUTER_SKILL_PATHS[0]).read_text(encoding="utf-8")
        version = extract_version(_read_template(("playbooks", "router-base.body.md")))
        assert skill.startswith("---\nname: flywheel-router-test-repo\n")
        assert f"Playbook: test-router@{version}" in skill
        assert "{{" not in skill

    def test_renamed_repo_leaves_only_the_new_folder(
        self, materialized_repo: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        capsys.readouterr()
        renamed = {**SAMPLE_ARGS, "repo": "invoice-cloud/renamed"}
        materialize(repo_root=materialized_repo, **renamed)
        out = capsys.readouterr().out
        skills_dir = materialized_repo / ".agents" / "skills"
        skill_files = sorted(p.relative_to(skills_dir).as_posix() for p in skills_dir.rglob("*"))
        assert skill_files == [
            "flywheel-router-renamed",
            "flywheel-router-renamed/SKILL.md",
            "flywheel-router-renamed/references",
            "flywheel-router-renamed/references/CHANGELOG.md",
            "flywheel-story-set-author",
            "flywheel-story-set-author/SKILL.md",
            "flywheel-story-set-author/references",
            "flywheel-story-set-author/references/bot-instructions.md",
        ]
        for rel in ROUTER_SKILL_PATHS:
            assert not (materialized_repo / rel).exists()
            assert f"Removed orphaned skeleton file: {rel}" in out
        manifest = json.loads((materialized_repo / MANIFEST_PATH).read_text())
        assert set(skill_paths("invoice-cloud/renamed")) <= set(manifest["files"])
        assert not set(ROUTER_SKILL_PATHS) & set(manifest["files"])


class TestRootGitattributes:
    """The root .gitattributes is Class A, and unmanaged content is never clobbered."""

    TEMPLATE_SOURCE = ("templates", "repo", ".gitattributes")

    def test_fresh_repo_gets_the_template_and_manifest_entry(
        self, materialized_repo: Path
    ) -> None:
        written = (materialized_repo / ".gitattributes").read_text(encoding="utf-8")
        assert written == _read_template(self.TEMPLATE_SOURCE)

        manifest = json.loads((materialized_repo / MANIFEST_PATH).read_text(encoding="utf-8"))
        assert ".gitattributes" in manifest["files"]

    def test_identical_pre_existing_file_is_accepted(self, tmp_path: Path) -> None:
        (tmp_path / ".gitattributes").write_text(
            _read_template(self.TEMPLATE_SOURCE), encoding="utf-8"
        )

        written = materialize(repo_root=tmp_path, **SAMPLE_ARGS)

        assert ".gitattributes" in written

    def test_unmanaged_differing_file_is_refused_without_writing(self, tmp_path: Path) -> None:
        (tmp_path / ".gitattributes").write_text("*.golden linguist-generated\n", encoding="utf-8")
        before = _tree_bytes(tmp_path)

        with pytest.raises(ValueError) as exc_info:
            materialize(repo_root=tmp_path, **SAMPLE_ARGS)

        message = str(exc_info.value)
        assert ".gitattributes" in message
        assert "skeleton-owned" in message
        assert "subdirectory .gitattributes" in message
        assert _tree_bytes(tmp_path) == before, "a refusal must leave the tree unwritten"

    def test_differing_file_tracked_by_the_prior_manifest_is_overwritten(
        self, materialized_repo: Path
    ) -> None:
        root_file = materialized_repo / ".gitattributes"
        root_file.write_text("*.golden linguist-generated\n", encoding="utf-8")

        materialize(repo_root=materialized_repo, **SAMPLE_ARGS)

        assert root_file.read_text(encoding="utf-8") == _read_template(self.TEMPLATE_SOURCE)


# ---------------------------------------------------------------------------
# Consumer-workflow binding substitution
# ---------------------------------------------------------------------------


class TestFreshMaterializationFileCount:
    STALE_CALLER = ".github/workflows/populate-story-acus-caller.yml"

    def test_writes_every_inventory_file(self, materialized_repo: Path) -> None:
        assert SKELETON_INVENTORY
        for path in SKELETON_INVENTORY:
            assert (materialized_repo / path).exists(), f"Missing: {path}"

    def test_stale_caller_not_written(self, materialized_repo: Path) -> None:
        assert not (materialized_repo / self.STALE_CALLER).exists()

    def test_writes_the_jira_closer_pair(self, materialized_repo: Path) -> None:
        manifest = json.loads((materialized_repo / MANIFEST_PATH).read_text())
        for path in (
            ".github/workflows/flywheel-jira-close-on-merge.yml",
            ".github/workflows/jira-close-on-merge.yml",
        ):
            assert (materialized_repo / path).exists(), f"Missing: {path}"
            assert path in manifest["files"]
        caller = (materialized_repo / ".github/workflows/jira-close-on-merge.yml").read_text()
        assert "{{PROJECT_KEY}}" not in caller
        assert f"project_key: {SAMPLE_ARGS['project_key']}" in caller

    def test_writes_the_writeback_merge_pair(self, materialized_repo: Path) -> None:
        manifest = json.loads((materialized_repo / MANIFEST_PATH).read_text())
        for path in (
            ".github/workflows/flywheel-writeback-merge.yml",
            ".github/workflows/writeback-merge.yml",
        ):
            assert (materialized_repo / path).exists(), f"Missing: {path}"
            assert path in manifest["files"]

    def test_onboarding_deck_is_written_byte_for_byte(self, materialized_repo: Path) -> None:
        deck = materialized_repo / "docs/flywheel/Flywheel_Onboarding.pptx"
        source = _read_template_bytes(("templates", "docs", "Flywheel_Onboarding.pptx"))

        assert deck.read_bytes() == source
        with zipfile.ZipFile(deck) as archive:
            assert archive.testzip() is None
        manifest = json.loads((materialized_repo / MANIFEST_PATH).read_text())
        assert "docs/flywheel/Flywheel_Onboarding.pptx" in manifest["files"]

    def test_claude_review_is_written_verbatim(self, materialized_repo: Path) -> None:
        written = (materialized_repo / ".github/workflows/claude-review.yml").read_text(
            encoding="utf-8"
        )
        source = _read_template(("templates", "github_workflows", "consumer", "claude-review.yml"))
        assert written == source, (
            "drift in a plain-copy template shows up in every adopter's next materialize diff"
        )

    def test_review_skill_is_written_verbatim(self, materialized_repo: Path) -> None:
        skill = materialized_repo / ".claude" / "skills" / "flywheel-pr-review" / "SKILL.md"
        source = _read_template(("templates", "claude_skills", "flywheel-pr-review", "SKILL.md"))
        assert skill.read_text(encoding="utf-8") == source, (
            "the workflow's /flywheel-pr-review prompt only resolves if the skill lands verbatim"
        )

    def test_review_skill_is_manifest_tracked(self, materialized_repo: Path) -> None:
        manifest = json.loads((materialized_repo / MANIFEST_PATH).read_text())
        assert ".claude/skills/flywheel-pr-review/SKILL.md" in manifest["files"], (
            "the skill is Class A: framework-owned and refreshed on every upgrade"
        )

    def test_story_author_skill_is_written_verbatim(self, materialized_repo: Path) -> None:
        skill = materialized_repo / ".claude" / "skills" / "flywheel-story-author" / "SKILL.md"
        source = _read_template(
            ("templates", "claude_skills", "flywheel-story-author", "SKILL.md")
        )
        assert skill.read_text(encoding="utf-8") == source, (
            "a session only self-triggers on the skill's description if it lands verbatim"
        )

    def test_story_author_skill_is_manifest_tracked(self, materialized_repo: Path) -> None:
        manifest = json.loads((materialized_repo / MANIFEST_PATH).read_text())
        assert ".claude/skills/flywheel-story-author/SKILL.md" in manifest["files"], (
            "the skill is Class A: framework-owned and refreshed on every upgrade"
        )

    STORY_SET_AUTHOR_FILES = (
        (
            ("templates", "agents_skills", "flywheel-story-set-author", "SKILL.md"),
            ".agents/skills/flywheel-story-set-author/SKILL.md",
        ),
        (
            (
                "templates",
                "agents_skills",
                "flywheel-story-set-author",
                "references",
                "bot-instructions.md",
            ),
            ".agents/skills/flywheel-story-set-author/references/bot-instructions.md",
        ),
    )

    def test_story_set_author_skill_is_written_verbatim(self, materialized_repo: Path) -> None:
        for source_parts, rel_path in self.STORY_SET_AUTHOR_FILES:
            written = (materialized_repo / rel_path).read_bytes()
            source = _read_template_bytes(source_parts).replace(b"\r\n", b"\n")
            assert written == source, rel_path

    def test_story_set_author_skill_is_manifest_tracked(self, materialized_repo: Path) -> None:
        manifest = json.loads((materialized_repo / MANIFEST_PATH).read_text())
        for _, rel_path in self.STORY_SET_AUTHOR_FILES:
            assert rel_path in manifest["files"], (
                "the skill is Class A: framework-owned and refreshed on every upgrade"
            )

    def test_review_checklist_is_never_materialized(self, materialized_repo: Path) -> None:
        assert not (materialized_repo / "docs" / "review-checklist.md").exists(), (
            "the checklist is Class B: seeded once, then adopter-owned"
        )
        manifest = json.loads((materialized_repo / MANIFEST_PATH).read_text())
        assert "docs/review-checklist.md" not in manifest["files"]

    def test_adopter_edited_checklist_survives_materialize(self, materialized_repo: Path) -> None:
        checklist = materialized_repo / "docs" / "review-checklist.md"
        checklist.parent.mkdir(parents=True, exist_ok=True)
        checklist.write_text("- adopter rule\n", encoding="utf-8")
        materialize(repo_root=materialized_repo, **SAMPLE_ARGS)
        assert checklist.read_text() == "- adopter rule\n"

    def test_manifest_files_matches_the_inventory(self, materialized_repo: Path) -> None:
        manifest = json.loads((materialized_repo / MANIFEST_PATH).read_text())
        assert len(manifest["files"]) == len(SKELETON_INVENTORY) + len(ROUTER_SKILL_PATHS)
        assert self.STALE_CALLER not in manifest["files"]


class TestOrphanDeletion:
    STALE_CALLER = ".github/workflows/populate-story-acus-caller.yml"

    def _make_v051_style_tree(self, tmp_path: Path) -> Path:
        """Materialize a fresh skeleton, then inject a v0.5.1-style stale caller.

        Simulates an adopter materialized before the caller was dropped: the stale
        file exists on disk AND is listed in the manifest's ``files``.
        """
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)
        caller = tmp_path / self.STALE_CALLER
        caller.parent.mkdir(parents=True, exist_ok=True)
        caller.write_text(
            "uses: whiteout59/methodology-framework/.github/workflows/"
            "populate-story-acus.yml@v0.1.0\n",
            encoding="utf-8",
        )
        manifest_file = tmp_path / MANIFEST_PATH
        data = json.loads(manifest_file.read_text(encoding="utf-8"))
        data["files"] = sorted([*data["files"], self.STALE_CALLER])
        manifest_file.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return tmp_path

    def test_orphan_deleted_on_rematerialization(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repo = self._make_v051_style_tree(tmp_path)
        assert (repo / self.STALE_CALLER).exists()

        capsys.readouterr()  # drop output from the fixture materialization
        materialize(repo_root=repo, **SAMPLE_ARGS)

        assert not (repo / self.STALE_CALLER).exists(), "orphan should be deleted"
        out = capsys.readouterr().out
        assert f"Removed orphaned skeleton file: {self.STALE_CALLER}" in out

    def test_new_manifest_excludes_orphan(self, tmp_path: Path) -> None:
        repo = self._make_v051_style_tree(tmp_path)
        materialize(repo_root=repo, **SAMPLE_ARGS)
        manifest = json.loads((repo / MANIFEST_PATH).read_text())
        assert self.STALE_CALLER not in manifest["files"]
        assert len(manifest["files"]) == len(SKELETON_INVENTORY) + len(ROUTER_SKILL_PATHS)

    def test_cli_prints_removal_line(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repo = self._make_v051_style_tree(tmp_path)
        capsys.readouterr()
        rc = main(
            [
                "--repo-root",
                str(repo),
                "--flywheel-version",
                "v0.4.16",
                "--flywheel-package-version",
                "0.4.16",
                "--repo",
                "invoice-cloud/test-repo",
                "--project-key",
                "TEST",
                "--playbook-id",
                "test-router",
                "--req-doc-path",
                "docs/requirements.md",
                "--story-path-pattern",
                "docs/stories/{phase1,phase2}/",
                "--config-doc-path",
                ".flywheel/playbook-bindings.yml",
                "--mode",
                "direct",
            ]
        )
        assert rc == 0
        assert f"Removed orphaned skeleton file: {self.STALE_CALLER}" in capsys.readouterr().out

    # --- Safety bounds ---

    def test_file_not_in_manifest_is_never_deleted(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)
        # A workflow-dir file Flywheel never authored (absent from the manifest).
        stranger = tmp_path / ".github" / "workflows" / "adopter-custom.yml"
        stranger.write_text("name: adopter custom\n", encoding="utf-8")

        capsys.readouterr()
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)

        assert stranger.exists(), "files not in the prior manifest must never be deleted"
        assert "Removed orphaned skeleton file" not in capsys.readouterr().out

    def test_no_deletion_when_prior_manifest_missing(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        # Pre-existing non-Flywheel file, but no prior manifest at all.
        stranger = tmp_path / ".github" / "workflows" / "adopter-custom.yml"
        stranger.parent.mkdir(parents=True, exist_ok=True)
        stranger.write_text("name: adopter custom\n", encoding="utf-8")
        assert not (tmp_path / MANIFEST_PATH).exists()

        materialize(repo_root=tmp_path, **SAMPLE_ARGS)

        assert stranger.exists()
        out = capsys.readouterr().out
        assert "Removed orphaned skeleton file" not in out
        assert "WARNING" not in out

    def test_invalid_manifest_skips_deletion_with_warning(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)
        caller = tmp_path / self.STALE_CALLER
        caller.write_text("stale\n", encoding="utf-8")
        manifest_file = tmp_path / MANIFEST_PATH
        manifest_file.write_text("{not valid json", encoding="utf-8")

        capsys.readouterr()
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)

        assert caller.exists(), "no deletion when the prior manifest is unreadable"
        out = capsys.readouterr().out
        assert "WARNING" in out
        assert MANIFEST_PATH in out
        assert "Removed orphaned skeleton file" not in out


class TestManifestPathSafety:
    """A corrupt manifest must never widen the deletion reach outside the root."""

    def _seed_prior_manifest_entry(self, repo: Path, entry: str) -> None:
        materialize(repo_root=repo, **SAMPLE_ARGS)
        manifest_file = repo / MANIFEST_PATH
        data = json.loads(manifest_file.read_text(encoding="utf-8"))
        data["files"] = [*data["files"], entry]
        manifest_file.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def test_absolute_entry_refuses_deletion(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        victim = tmp_path / "victim.txt"
        victim.write_text("do not delete\n", encoding="utf-8")
        self._seed_prior_manifest_entry(repo, str(victim))

        with pytest.raises(ValueError, match="absolute path"):
            materialize(repo_root=repo, **SAMPLE_ARGS)

        assert victim.exists(), "absolute manifest entries must never be deleted"

    def test_traversal_entry_refuses_deletion(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        victim = tmp_path / "victim.txt"
        victim.write_text("do not delete\n", encoding="utf-8")
        self._seed_prior_manifest_entry(repo, "../victim.txt")

        with pytest.raises(ValueError, match=r"'\.\.' segment"):
            materialize(repo_root=repo, **SAMPLE_ARGS)

        assert victim.exists(), "'..' manifest entries must never be deleted"

    def test_symlink_escaping_root_refuses_deletion(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        victim = tmp_path / "victim.txt"
        victim.write_text("do not delete\n", encoding="utf-8")
        escape = repo / "escape.txt"
        escape.symlink_to(victim)
        self._seed_prior_manifest_entry(repo, "escape.txt")

        with pytest.raises(ValueError, match="outside repo root"):
            materialize(repo_root=repo, **SAMPLE_ARGS)

        assert victim.exists(), "entries resolving outside the root must never be deleted"

    def test_empty_entry_refuses_deletion(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        self._seed_prior_manifest_entry(repo, "  ")

        with pytest.raises(ValueError, match="empty path"):
            materialize(repo_root=repo, **SAMPLE_ARGS)

    def test_cli_fails_loud_naming_the_offending_entry(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        self._seed_prior_manifest_entry(repo, "/etc/passwd")

        capsys.readouterr()
        rc = main(
            [
                "--repo-root",
                str(repo),
                "--flywheel-version",
                "v0.4.16",
                "--flywheel-package-version",
                "0.4.16",
                "--repo",
                "invoice-cloud/test-repo",
                "--project-key",
                "TEST",
                "--playbook-id",
                "test-router",
                "--req-doc-path",
                "docs/requirements.md",
                "--story-path-pattern",
                "docs/stories/{phase1,phase2}/",
                "--config-doc-path",
                ".flywheel/playbook-bindings.yml",
                "--mode",
                "direct",
            ]
        )
        assert rc == 1
        assert "/etc/passwd" in capsys.readouterr().err

    def test_legitimate_orphan_still_deletes(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        orphan_rel = ".github/workflows/populate-story-acus-caller.yml"
        orphan = tmp_path / orphan_rel
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)
        orphan.write_text("stale\n", encoding="utf-8")
        self._seed_prior_manifest_entry(tmp_path, orphan_rel)

        capsys.readouterr()
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)

        assert not orphan.exists()
        assert f"Removed orphaned skeleton file: {orphan_rel}" in capsys.readouterr().out

    @pytest.mark.parametrize(
        "entry",
        [".flywheel/version", "docs/stories/_template.md", "nested/dir/file.txt"],
    )
    def test_safe_relative_entries_accepted(self, tmp_path: Path, entry: str) -> None:
        assert _safe_skeleton_path(tmp_path, entry) == tmp_path / entry

    @pytest.mark.parametrize(
        "entry",
        ["/etc/passwd", "../outside.txt", "a/../../outside.txt", "", "   "],
    )
    def test_unsafe_entries_rejected(self, tmp_path: Path, entry: str) -> None:
        with pytest.raises(ValueError):
            _safe_skeleton_path(tmp_path, entry)


class TestConsumerWorkflowSubstitution:
    def test_project_key_substituted_with_non_default_key(self, tmp_path: Path) -> None:
        args = {**SAMPLE_ARGS, "project_key": "CTWR"}
        materialize(repo_root=tmp_path, **args)
        sync = (tmp_path / ".github/workflows/sync-stories-to-jira.yml").read_text()
        assert "project_key: CTWR" in sync
        assert "{{PROJECT_KEY}}" not in sync

    def test_no_your_placeholder_in_any_written_file(self, materialized_repo: Path) -> None:
        for path in materialized_repo.rglob("*"):
            if path.is_file() and path.suffix != ".pptx":
                assert "YOUR_" not in path.read_text(encoding="utf-8"), f"YOUR_ in {path}"

    def test_no_copy_this_file_in_any_written_file(self, materialized_repo: Path) -> None:
        for path in materialized_repo.rglob("*"):
            if path.is_file() and path.suffix != ".pptx":
                assert "Copy this file" not in path.read_text(encoding="utf-8"), (
                    f"'Copy this file' in {path}"
                )

    def test_gha_expression_preserved(self, materialized_repo: Path) -> None:
        sync = (materialized_repo / ".github/workflows/sync-stories-to-jira.yml").read_text()
        assert (
            "${{ github.event_name == 'workflow_dispatch' && inputs.mode "
            "|| (github.event_name == 'schedule' && 'all') || 'since-ref' }}" in sync
        )

    def test_fail_loud_on_unbound_token(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import methodology_framework.materialize_flywheel_skeleton as mod

        real_read_template = mod._read_template
        sync_source = (
            "templates",
            "github_workflows",
            "consumer",
            "sync-stories-to-jira.yml",
        )

        def fake_read_template(resource_parts: tuple[str, ...]) -> str:
            content = real_read_template(resource_parts)
            if resource_parts == sync_source:
                content += "\n# {{BOGUS_TOKEN}}\n"
            return content

        monkeypatch.setattr(mod, "_read_template", fake_read_template)

        with pytest.raises(ValueError, match="BOGUS_TOKEN"):
            materialize(repo_root=tmp_path, **SAMPLE_ARGS)

    def test_cli_exits_1_on_unbound_token(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        import methodology_framework.materialize_flywheel_skeleton as mod

        real_read_template = mod._read_template

        def fake_read_template(resource_parts: tuple[str, ...]) -> str:
            content = real_read_template(resource_parts)
            if resource_parts[-1] == "sync-stories-to-jira.yml":
                content += "\n# {{BOGUS_TOKEN}}\n"
            return content

        monkeypatch.setattr(mod, "_read_template", fake_read_template)

        rc = main(
            [
                "--repo-root",
                str(tmp_path),
                "--flywheel-version",
                "v0.4.16",
                "--flywheel-package-version",
                "0.4.16",
                "--repo",
                "invoice-cloud/test-repo",
                "--project-key",
                "TEST",
                "--playbook-id",
                "test-router",
                "--req-doc-path",
                "docs/requirements.md",
                "--story-path-pattern",
                "docs/stories/{phase1,phase2}/",
                "--config-doc-path",
                ".flywheel/playbook-bindings.yml",
                "--mode",
                "direct",
            ]
        )
        assert rc == 1
        assert "BOGUS_TOKEN" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# Idempotency
# ---------------------------------------------------------------------------


class TestClaudeMdImport:
    IMPORT = "@.flywheel/session-contract.md"

    def test_inserts_after_h1(self, tmp_path: Path) -> None:
        (tmp_path / "CLAUDE.md").write_text("# Title\nBody line\n", newline="")
        assert ensure_claude_md_import(tmp_path) is True
        assert (tmp_path / "CLAUDE.md").read_bytes() == (
            b"# Title\n\n@.flywheel/session-contract.md\n\nBody line\n"
        )

    def test_collapses_existing_blank_after_h1(self, tmp_path: Path) -> None:
        (tmp_path / "CLAUDE.md").write_text("# Title\n\nBody line\n", newline="")
        assert ensure_claude_md_import(tmp_path) is True
        assert (tmp_path / "CLAUDE.md").read_bytes() == (
            b"# Title\n\n@.flywheel/session-contract.md\n\nBody line\n"
        )

    def test_byte_identical_noop_when_present(self, tmp_path: Path) -> None:
        original = b"# Title\n\n@.flywheel/session-contract.md\n\nBody\n"
        (tmp_path / "CLAUDE.md").write_bytes(original)
        assert ensure_claude_md_import(tmp_path) is False
        assert (tmp_path / "CLAUDE.md").read_bytes() == original

    def test_noop_when_present_with_surrounding_whitespace(self, tmp_path: Path) -> None:
        original = b"# Title\nBody\n   @.flywheel/session-contract.md  \t\n"
        (tmp_path / "CLAUDE.md").write_bytes(original)
        assert ensure_claude_md_import(tmp_path) is False
        assert (tmp_path / "CLAUDE.md").read_bytes() == original

    def test_inserts_first_when_no_h1(self, tmp_path: Path) -> None:
        (tmp_path / "CLAUDE.md").write_bytes(b"Some notes\n## Section\n")
        assert ensure_claude_md_import(tmp_path) is True
        assert (tmp_path / "CLAUDE.md").read_bytes() == (
            b"@.flywheel/session-contract.md\n\nSome notes\n## Section\n"
        )

    def test_preserves_crlf(self, tmp_path: Path) -> None:
        (tmp_path / "CLAUDE.md").write_bytes(b"# Title\r\nBody\r\n")
        assert ensure_claude_md_import(tmp_path) is True
        assert (tmp_path / "CLAUDE.md").read_bytes() == (
            b"# Title\r\n\r\n@.flywheel/session-contract.md\r\n\r\nBody\r\n"
        )

    def test_creates_minimal_file_when_absent_and_not_in_manifest(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        written = materialize(repo_root=tmp_path, **SAMPLE_ARGS)
        assert (tmp_path / "CLAUDE.md").read_bytes() == (
            b"# Agent context for test-repo\n\n@.flywheel/session-contract.md\n"
        )
        assert "Inserted @.flywheel/session-contract.md into CLAUDE.md" in capsys.readouterr().out
        manifest = json.loads((tmp_path / MANIFEST_PATH).read_text())
        assert "CLAUDE.md" not in manifest["files"]
        assert "CLAUDE.md" not in written
        assert "CLAUDE.md" not in SKELETON_INVENTORY
        assert all(dest != "CLAUDE.md" for _, dest in TEMPLATE_MAP)

    def test_materialize_silent_when_present(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        original = b"# Repo\n\n@.flywheel/session-contract.md\n"
        (tmp_path / "CLAUDE.md").write_bytes(original)
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)
        assert "Inserted" not in capsys.readouterr().out
        assert (tmp_path / "CLAUDE.md").read_bytes() == original

    def test_stale_manifest_never_causes_second_insertion(self, tmp_path: Path) -> None:
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)
        after_first = (tmp_path / "CLAUDE.md").read_bytes()
        manifest_path = tmp_path / MANIFEST_PATH
        manifest = json.loads(manifest_path.read_text())
        manifest["materializer_version"] = "0.3.0"
        manifest_path.write_text(json.dumps(manifest))
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)
        assert (tmp_path / "CLAUDE.md").read_bytes() == after_first
        assert after_first.count(self.IMPORT.encode()) == 1


class TestIdempotency:
    def test_idempotent_second_run(self, materialized_repo: Path) -> None:
        first_files: dict[str, bytes] = {}
        for path in SKELETON_INVENTORY:
            first_files[path] = (materialized_repo / path).read_bytes()
        first_claude_md = (materialized_repo / "CLAUDE.md").read_bytes()

        materialize(repo_root=materialized_repo, **SAMPLE_ARGS)

        assert (materialized_repo / "CLAUDE.md").read_bytes() == first_claude_md

        for path in SKELETON_INVENTORY:
            second = (materialized_repo / path).read_bytes()
            assert second == first_files[path], f"Content changed on re-run: {path}"

    def test_manifest_stable_except_timestamp(self, materialized_repo: Path) -> None:
        first = json.loads((materialized_repo / MANIFEST_PATH).read_text())
        materialize(repo_root=materialized_repo, **SAMPLE_ARGS)
        second = json.loads((materialized_repo / MANIFEST_PATH).read_text())
        assert first["flywheel_version"] == second["flywheel_version"]
        assert first["flywheel_package_version"] == second["flywheel_package_version"]
        assert first["materializer_version"] == second["materializer_version"]
        assert first["files"] == second["files"]


# ---------------------------------------------------------------------------
# Bindings file: merge, not rewrite
# ---------------------------------------------------------------------------

ADOPTER_BINDINGS = """\
playbook_bindings:
  PROJECT_KEY: "OLD"
  REPO: "invoice-cloud/test-repo"
REQ_REGISTRY:
  - {path: docs/requirements.md, mode: section, prefix: REQ-OLD}
ACU_BUDGET_DEFAULT: 18
AGENT_COMMIT_IDENTITIES: ["my-bot\\\\[bot\\\\]"]
"""


class TestBindingsMerge:
    def _write_bindings(self, root: Path, text: str) -> Path:
        path = root / BINDINGS_REL
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def _bindings(self, root: Path) -> dict[str, object]:
        parsed = yaml.safe_load((root / BINDINGS_REL).read_text(encoding="utf-8"))
        assert isinstance(parsed, dict)
        return parsed

    def test_fresh_materialize_renders_six_keys_and_default_identities(
        self, materialized_repo: Path
    ) -> None:
        parsed = self._bindings(materialized_repo)
        assert list(parsed) == ["playbook_bindings", "AGENT_COMMIT_IDENTITIES"]
        assert set(parsed["playbook_bindings"]) == {  # type: ignore[arg-type]
            "PROJECT_KEY",
            "REPO",
            "PLAYBOOK_ID",
            "REQ_DOC_PATH",
            "STORY_PATH_PATTERN",
            "CONFIG_DOC_PATH",
        }
        assert parsed["AGENT_COMMIT_IDENTITIES"] == FLEET_AGENT_IDENTITIES

    def test_fresh_render_header_says_top_level_keys_survive(
        self, materialized_repo: Path
    ) -> None:
        text = (materialized_repo / BINDINGS_REL).read_text(encoding="utf-8")
        assert text.startswith("# ")
        assert (
            "keys outside `playbook_bindings` are yours and survive every materialize; "
            "comments do not" in text.splitlines()[0]
        )

    def test_adopter_keys_survive_a_project_key_change(self, tmp_path: Path) -> None:
        self._write_bindings(tmp_path, ADOPTER_BINDINGS)
        materialize(repo_root=tmp_path, **{**SAMPLE_ARGS, "project_key": "NEW"})
        parsed = self._bindings(tmp_path)
        assert parsed["playbook_bindings"]["PROJECT_KEY"] == "NEW"  # type: ignore[index]
        assert parsed["REQ_REGISTRY"] == [
            {"path": "docs/requirements.md", "mode": "section", "prefix": "REQ-OLD"}
        ]
        assert parsed["ACU_BUDGET_DEFAULT"] == 18
        assert parsed["AGENT_COMMIT_IDENTITIES"] == ["my-bot\\[bot\\]"]

    @pytest.mark.parametrize("mode", [None, "off", "rules", "run"])
    def test_test_story_keys_survive_rematerialization(
        self, materialized_repo: Path, mode: str | None
    ) -> None:
        values = {
            "TEST_FOLDER": "specs/features",
            "RUNWAY_SUITE_LANE": "owner/repo/.github/workflows/test-suite.yml@v1.2.3",
        }
        if mode is not None:
            values["TEST_STORY_MODE"] = mode
        before = self._bindings(materialized_repo)
        assert {"TEST_STORY_MODE", "TEST_FOLDER", "RUNWAY_SUITE_LANE"}.isdisjoint(before)
        self._write_bindings(materialized_repo, yaml.safe_dump({**before, **values}))

        materialize(repo_root=materialized_repo, allow_rollback=False, **SAMPLE_ARGS)

        after = self._bindings(materialized_repo)
        assert after == {**before, **values}
        config = (materialized_repo / BINDINGS_REL).read_text(encoding="utf-8")
        settings = extract_test_story_config(config)
        assert settings.mode == (mode or "off")

    def test_playbook_bindings_block_is_replaced_whole(self, tmp_path: Path) -> None:
        self._write_bindings(
            tmp_path,
            "playbook_bindings:\n  PROJECT_KEY: OLD\n  STALE_TOKEN: gone\nREQ_REGISTRY: []\n",
        )
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)
        block = self._bindings(tmp_path)["playbook_bindings"]
        assert "STALE_TOKEN" not in block  # type: ignore[operator]
        assert block["PROJECT_KEY"] == "TEST"  # type: ignore[index]

    def test_empty_identities_list_stays_empty(self, tmp_path: Path) -> None:
        self._write_bindings(
            tmp_path, "playbook_bindings:\n  PROJECT_KEY: OLD\nAGENT_COMMIT_IDENTITIES: []\n"
        )
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)
        assert self._bindings(tmp_path)["AGENT_COMMIT_IDENTITIES"] == []

    @pytest.mark.parametrize(
        "corrupt",
        ["playbook_bindings: [unclosed\n", "- just\n- a list\n", "plain scalar\n"],
        ids=["unparseable", "list", "scalar"],
    )
    def test_corrupt_file_is_replaced_with_fresh_render_and_warns(
        self, tmp_path: Path, corrupt: str, caplog: pytest.LogCaptureFixture
    ) -> None:
        fresh_root = tmp_path / "fresh"
        materialize(repo_root=fresh_root, **SAMPLE_ARGS)
        corrupt_root = tmp_path / "corrupt"
        path = self._write_bindings(corrupt_root, corrupt)
        with caplog.at_level(logging.WARNING):
            materialize(repo_root=corrupt_root, **SAMPLE_ARGS)
        assert (corrupt_root / BINDINGS_REL).read_bytes() == (
            fresh_root / BINDINGS_REL
        ).read_bytes()
        warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
        assert any(str(path) in r.getMessage() for r in warnings)

    def test_empty_file_is_replaced_with_fresh_render(self, tmp_path: Path) -> None:
        fresh_root = tmp_path / "fresh"
        materialize(repo_root=fresh_root, **SAMPLE_ARGS)
        empty_root = tmp_path / "empty"
        self._write_bindings(empty_root, "")
        materialize(repo_root=empty_root, **SAMPLE_ARGS)
        assert (empty_root / BINDINGS_REL).read_bytes() == (fresh_root / BINDINGS_REL).read_bytes()

    def test_carried_key_order_is_preserved(self, tmp_path: Path) -> None:
        self._write_bindings(
            tmp_path,
            "ZETA: 1\nplaybook_bindings:\n  PROJECT_KEY: OLD\nALPHA: 2\nMIDDLE: 3\n",
        )
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)
        assert list(self._bindings(tmp_path)) == [
            "ZETA",
            "playbook_bindings",
            "ALPHA",
            "MIDDLE",
            "AGENT_COMMIT_IDENTITIES",
        ]

    def test_second_materialize_over_merged_file_is_byte_identical(self, tmp_path: Path) -> None:
        self._write_bindings(tmp_path, ADOPTER_BINDINGS)
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)
        first = (tmp_path / BINDINGS_REL).read_bytes()
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)
        assert (tmp_path / BINDINGS_REL).read_bytes() == first

    def test_hand_edit_between_runs_is_present_in_next_output(
        self, materialized_repo: Path
    ) -> None:
        path = materialized_repo / BINDINGS_REL
        parsed = self._bindings(materialized_repo)
        parsed["ACU_USD_RATE"] = 2.25
        parsed["AGENT_COMMIT_IDENTITIES"] = ["other\\[bot\\]"]
        path.write_text(yaml.safe_dump(parsed, sort_keys=False), encoding="utf-8")
        materialize(repo_root=materialized_repo, **SAMPLE_ARGS)
        after = self._bindings(materialized_repo)
        assert after["ACU_USD_RATE"] == 2.25
        assert after["AGENT_COMMIT_IDENTITIES"] == ["other\\[bot\\]"]

    def test_refused_downgrade_leaves_bindings_untouched(self, tmp_path: Path) -> None:
        materialize(
            repo_root=tmp_path,
            **{**SAMPLE_ARGS, "flywheel_version": "v0.4.17", "flywheel_package_version": "0.4.17"},
        )
        path = self._write_bindings(tmp_path, ADOPTER_BINDINGS)
        with pytest.raises(ValueError, match="Refusing to materialize"):
            materialize(repo_root=tmp_path, **SAMPLE_ARGS)
        assert path.read_text(encoding="utf-8") == ADOPTER_BINDINGS


# ---------------------------------------------------------------------------
# Validation: check_flywheel_workflow_refs
# ---------------------------------------------------------------------------


class TestFlywheelWorkflowRefsValidation:
    @pytest.mark.parametrize(
        "wrapper",
        [
            ".github/workflows/flywheel-build-and-register.yml",
            ".github/workflows/flywheel-populate-story-acus.yml",
            ".github/workflows/flywheel-sync.yml",
        ],
    )
    def test_check_workflow_refs_passes(self, materialized_repo: Path, wrapper: str) -> None:
        result = check_workflow_refs(materialized_repo, wrapper_file=Path(wrapper))
        assert not result.mismatches, f"Workflow ref mismatch in {wrapper}: {result.mismatches}"
        assert not result.version_input_mismatches


# ---------------------------------------------------------------------------
# Validation: build_playbook --check
# ---------------------------------------------------------------------------


class TestBuildPlaybookValidation:
    def test_build_playbook_check_passes(self, materialized_repo: Path) -> None:
        body_path = materialized_repo / "methodology" / "playbooks" / "router-base.body.md"
        bindings_path = materialized_repo / ".flywheel" / "playbook-bindings.yml"

        body = body_path.read_text()
        config = bindings_path.read_text()
        bindings = extract_bindings(config)
        assert bindings, "No bindings extracted"

        version = extract_version(body)
        if version:
            bindings["VERSION"] = version

        result = substitute(body, bindings)
        unreplaced = find_unreplaced(result)
        assert not unreplaced, f"Unreplaced tokens: {unreplaced}"


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------


class TestCLI:
    def test_help_exits_zero(self) -> None:
        with pytest.raises(SystemExit) as exc_info:
            main(["--help"])
        assert exc_info.value.code == 0

    def test_full_invocation(self, tmp_path: Path) -> None:
        rc = main(
            [
                "--repo-root",
                str(tmp_path),
                "--flywheel-version",
                "v0.4.16",
                "--flywheel-package-version",
                "0.4.16",
                "--repo",
                "invoice-cloud/test-repo",
                "--project-key",
                "TEST",
                "--playbook-id",
                "test-router",
                "--req-doc-path",
                "docs/requirements.md",
                "--story-path-pattern",
                "docs/stories/{phase1,phase2}/",
                "--config-doc-path",
                ".flywheel/playbook-bindings.yml",
                "--mode",
                "direct",
            ]
        )
        assert rc == 0

        for path in SKELETON_INVENTORY:
            assert (tmp_path / path).exists(), f"Missing after CLI: {path}"

    def test_invalid_version_returns_error(self, tmp_path: Path) -> None:
        rc = main(
            [
                "--repo-root",
                str(tmp_path),
                "--flywheel-version",
                "bad",
                "--flywheel-package-version",
                "0.4.16",
                "--repo",
                "invoice-cloud/test-repo",
                "--project-key",
                "TEST",
                "--playbook-id",
                "test-router",
                "--req-doc-path",
                "docs/requirements.md",
                "--story-path-pattern",
                "docs/stories/{phase1,phase2}/",
                "--config-doc-path",
                ".flywheel/playbook-bindings.yml",
                "--mode",
                "direct",
            ]
        )
        assert rc == 1

    def test_invalid_package_version_returns_error(self, tmp_path: Path) -> None:
        rc = main(
            [
                "--repo-root",
                str(tmp_path),
                "--flywheel-version",
                "v0.4.16",
                "--flywheel-package-version",
                "bad",
                "--repo",
                "invoice-cloud/test-repo",
                "--project-key",
                "TEST",
                "--playbook-id",
                "test-router",
                "--req-doc-path",
                "docs/requirements.md",
                "--story-path-pattern",
                "docs/stories/{phase1,phase2}/",
                "--config-doc-path",
                ".flywheel/playbook-bindings.yml",
                "--mode",
                "direct",
            ]
        )
        assert rc == 1


# ---------------------------------------------------------------------------
# Materialize caller (Class A upgrade entry point)
# ---------------------------------------------------------------------------

MATERIALIZE_CALLER = ".github/workflows/flywheel-materialize.yml"


class TestMaterializeCaller:
    def test_caller_is_written(self, materialized_repo: Path) -> None:
        assert (materialized_repo / MATERIALIZE_CALLER).exists()

    def test_caller_is_manifest_tracked(self, materialized_repo: Path) -> None:
        manifest = json.loads((materialized_repo / MANIFEST_PATH).read_text())
        assert MATERIALIZE_CALLER in manifest["files"]

    def test_caller_tokens_are_substituted(self, materialized_repo: Path) -> None:
        content = (materialized_repo / MATERIALIZE_CALLER).read_text()
        assert find_unreplaced(content) == []
        assert "project-key: TEST" in content
        assert "playbook-id: test-router" in content

    def test_caller_parses_as_yaml(self, materialized_repo: Path) -> None:
        parsed = yaml.safe_load((materialized_repo / MATERIALIZE_CALLER).read_text())
        assert "materialize" in parsed["jobs"]

    def test_caller_refreshed_at_new_version(self, materialized_repo: Path) -> None:
        (materialized_repo / MATERIALIZE_CALLER).write_text(
            "name: hand-edited\n", encoding="utf-8"
        )
        bumped = {**SAMPLE_ARGS, "flywheel_version": "v0.9.0", "flywheel_package_version": "0.9.0"}
        materialize(repo_root=materialized_repo, **bumped)

        content = (materialized_repo / MATERIALIZE_CALLER).read_text()
        assert "hand-edited" not in content, "the tool maintains its own entry point"
        assert "actions/create-github-app-token" in content
        manifest = json.loads((materialized_repo / MANIFEST_PATH).read_text())
        assert manifest["flywheel_version"] == "v0.9.0"
        assert MATERIALIZE_CALLER in manifest["files"]

    def test_pre_existing_unmanifested_caller_is_adopted(self, tmp_path: Path) -> None:
        # An adopter with a hand-written caller at the managed path converges on the
        # first materialize run: the file is overwritten and joins the manifest.
        caller = tmp_path / MATERIALIZE_CALLER
        caller.parent.mkdir(parents=True, exist_ok=True)
        caller.write_text("name: hand-written caller\n", encoding="utf-8")

        materialize(repo_root=tmp_path, **SAMPLE_ARGS)

        assert "hand-written" not in caller.read_text()
        manifest = json.loads((tmp_path / MANIFEST_PATH).read_text())
        assert MATERIALIZE_CALLER in manifest["files"]


# ---------------------------------------------------------------------------
# Seed rendering (Class B: seed-once, then product-owned)
# ---------------------------------------------------------------------------

SEED_ARGS = {
    "repo": "invoice-cloud/test-repo",
    "project_key": "TEST",
    "playbook_id": "test-router",
}


class TestRenderSeed:
    @pytest.mark.parametrize(
        "template", ["requirements", "loop-smoke", "epic", "review-checklist"]
    )
    def test_renders_without_unreplaced_tokens(self, tmp_path: Path, template: str) -> None:
        out = tmp_path / f"{template}.md"
        content = render_seed(template=template, out_path=out, **SEED_ARGS)
        assert out.read_text() == content
        assert find_unreplaced(content) == []
        assert "{{" not in content

    @pytest.mark.parametrize("template", ["loop-smoke", "epic"])
    def test_story_frontmatter_parses(self, tmp_path: Path, template: str) -> None:
        out = tmp_path / f"{template}.md"
        render_seed(template=template, out_path=out, **SEED_ARGS)
        parsed = frontmatter.loads(out.read_text())
        assert parsed["title"], "seeded story artifacts must carry a title"
        if template == "loop-smoke":
            assert parsed["type"] == "task"
            assert parsed["jira_key"] is None
            assert "test-repo" in parsed["labels"], "the repo-name routing label must be seeded"
        else:
            # METH-71 — an epic's state is its position, never a frontmatter field.
            assert "status" not in parsed.metadata
            assert parsed["jira_key"] is None

    def test_requirements_seed_documents_the_req_id_scheme(self, tmp_path: Path) -> None:
        out = tmp_path / "requirements.md"
        content = render_seed(template="requirements", out_path=out, **SEED_ARGS)
        assert "REQ-TEST-N.M" in content
        assert content.startswith("# test-repo — Requirements")

    def test_derives_repo_name(self, tmp_path: Path) -> None:
        out = tmp_path / "loop-smoke.md"
        content = render_seed(template="loop-smoke", out_path=out, **SEED_ARGS)
        assert "invoice-cloud/test-repo" in content
        assert "Loop smoke — verify TEST agent loop end-to-end (test-repo)" in content

    def test_creates_parent_directories(self, tmp_path: Path) -> None:
        out = tmp_path / "docs" / "stories" / "epic0-bootstrap" / "epic.md"
        render_seed(template="epic", out_path=out, **SEED_ARGS)
        assert out.exists()

    def test_never_writes_a_manifest(self, tmp_path: Path) -> None:
        render_seed(
            template="requirements", out_path=tmp_path / "docs" / "requirements.md", **SEED_ARGS
        )
        assert not (tmp_path / MANIFEST_PATH).exists()

    def test_seed_paths_stay_out_of_the_manifest(self, tmp_path: Path) -> None:
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)
        render_seed(
            template="requirements", out_path=tmp_path / "docs" / "requirements.md", **SEED_ARGS
        )
        render_seed(
            template="loop-smoke",
            out_path=tmp_path / "docs" / "stories" / "epic0" / "loop-smoke-test-repo.md",
            **SEED_ARGS,
        )
        materialize(repo_root=tmp_path, **SAMPLE_ARGS)

        manifest = json.loads((tmp_path / MANIFEST_PATH).read_text())
        assert not any(classify_seed_once_path(f) for f in manifest["files"])
        assert (tmp_path / "docs" / "requirements.md").exists(), "seeds are never orphan-eligible"

    def test_review_checklist_seed_is_a_one_bullet_starting_point(self, tmp_path: Path) -> None:
        out = tmp_path / "docs" / "review-checklist.md"
        content = render_seed(template="review-checklist", out_path=out, **SEED_ARGS)
        assert content.startswith("# Review checklist")
        assert "/flywheel-pr-review" in content
        assert not (tmp_path / MANIFEST_PATH).exists()

    def test_review_checklist_seed_refuses_to_overwrite(self, tmp_path: Path) -> None:
        out = tmp_path / "docs" / "review-checklist.md"
        out.parent.mkdir(parents=True)
        out.write_text("- adopter rule\n", encoding="utf-8")
        with pytest.raises(ValueError, match="Refusing to overwrite"):
            render_seed(template="review-checklist", out_path=out, **SEED_ARGS)
        assert out.read_text() == "- adopter rule\n"

    def test_unknown_template_raises(self, tmp_path: Path) -> None:
        with pytest.raises(ValueError, match="Unknown seed template"):
            render_seed(template="nope", out_path=tmp_path / "x.md", **SEED_ARGS)

    def test_refuses_to_overwrite_existing_destination(self, tmp_path: Path) -> None:
        out = tmp_path / "docs" / "requirements.md"
        out.parent.mkdir(parents=True)
        out.write_text("product-owned content\n", encoding="utf-8")
        with pytest.raises(ValueError, match="Refusing to overwrite"):
            render_seed(template="requirements", out_path=out, **SEED_ARGS)
        assert out.read_text() == "product-owned content\n"


class TestRenderSeedCLI:
    BASE_ARGS = [
        "--repo",
        "invoice-cloud/test-repo",
        "--project-key",
        "TEST",
        "--playbook-id",
        "test-router",
    ]

    def test_cli_renders_seed(self, tmp_path: Path) -> None:
        out = tmp_path / "docs" / "requirements.md"
        rc = main(["--render-seed", "requirements", "--seed-out", str(out), *self.BASE_ARGS])
        assert rc == 0
        assert out.exists()
        assert not (tmp_path / MANIFEST_PATH).exists()

    def test_cli_reports_render_failure(self, tmp_path: Path) -> None:
        out = tmp_path / "docs" / "requirements.md"
        out.parent.mkdir(parents=True)
        out.write_text("product-owned\n", encoding="utf-8")
        rc = main(["--render-seed", "requirements", "--seed-out", str(out), *self.BASE_ARGS])
        assert rc == 1

    def test_cli_requires_seed_out(self, tmp_path: Path) -> None:
        with pytest.raises(SystemExit):
            main(["--render-seed", "requirements", *self.BASE_ARGS])

    def test_cli_rejects_seed_out_without_render_seed(self, tmp_path: Path) -> None:
        with pytest.raises(SystemExit):
            main(["--seed-out", str(tmp_path / "x.md"), *self.BASE_ARGS])

    def test_cli_rejects_combining_seed_and_repo_root(self, tmp_path: Path) -> None:
        with pytest.raises(SystemExit):
            main(
                [
                    "--render-seed",
                    "requirements",
                    "--seed-out",
                    str(tmp_path / "x.md"),
                    "--repo-root",
                    str(tmp_path),
                    *self.BASE_ARGS,
                ]
            )

    def test_materialize_mode_still_requires_its_args(self, tmp_path: Path) -> None:
        with pytest.raises(SystemExit):
            main(["--repo-root", str(tmp_path), *self.BASE_ARGS])
