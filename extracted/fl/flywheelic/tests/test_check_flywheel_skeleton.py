"""Tests for Flywheel skeleton validation CLI."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
import yaml

from methodology_framework.check_flywheel_skeleton import (
    main,
    validate_skeleton,
)
from methodology_framework.flywheel_skeleton import (
    BINARY_DESTINATIONS,
    CONSUMER_WORKFLOW_DESTINATIONS,
    MANIFEST_PATH,
    SKELETON_INVENTORY,
    STORY_PR_SUITE_PATH,
    TEMPLATE_DESTINATIONS,
    check_manifest_shape,
    check_skeleton_content,
    check_skeleton_files,
)
from methodology_framework.flywheel_workflow_refs import find_flywheel_refs
from methodology_framework.materialize_flywheel_skeleton import (
    materialize,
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


@pytest.fixture()
def materialized_repo(tmp_path: Path) -> Path:
    """Materialize a full skeleton into a temp directory and return the path."""
    materialize(repo_root=tmp_path, **SAMPLE_ARGS)
    return tmp_path


# ---------------------------------------------------------------------------
# Success path
# ---------------------------------------------------------------------------


class TestSuccessPath:
    def test_validate_skeleton_passes(self, materialized_repo: Path) -> None:
        result = validate_skeleton(materialized_repo)
        assert result.ok, result.format_errors()

    def test_cli_returns_zero(self, materialized_repo: Path) -> None:
        rc = main(["--repo-root", str(materialized_repo)])
        assert rc == 0

    def test_no_missing_files(self, materialized_repo: Path) -> None:
        missing = check_skeleton_files(materialized_repo)
        assert missing == []

    def test_manifest_shape_valid(self, materialized_repo: Path) -> None:
        errors = check_manifest_shape(materialized_repo)
        assert errors == []


class TestBinaryDestinations:
    DECK = "docs/flywheel/Flywheel_Onboarding.pptx"

    def test_deck_is_a_binary_inventory_entry(self) -> None:
        assert BINARY_DESTINATIONS == (self.DECK,)
        assert self.DECK in SKELETON_INVENTORY

    def test_deck_is_never_read_as_text(
        self, materialized_repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        (materialized_repo / self.DECK).write_bytes(b"\xff\xfeYOUR_TOKEN Copy this file")
        original = Path.read_text

        def guarded_read_text(self: Path, *args: object, **kwargs: object) -> str:
            assert self.suffix != ".pptx", f"binary template read as text: {self}"
            return original(self, *args, **kwargs)  # type: ignore[arg-type]

        monkeypatch.setattr(Path, "read_text", guarded_read_text)

        assert check_skeleton_content(materialized_repo) == []
        assert validate_skeleton(materialized_repo).ok

    def test_missing_deck_is_reported(self, materialized_repo: Path) -> None:
        (materialized_repo / self.DECK).unlink()
        assert self.DECK in check_skeleton_files(materialized_repo)


# ---------------------------------------------------------------------------
# Missing skeleton files
# ---------------------------------------------------------------------------


class TestMissingFiles:
    @pytest.mark.parametrize("path", list(SKELETON_INVENTORY))
    def test_missing_inventory_file_detected(self, materialized_repo: Path, path: str) -> None:
        (materialized_repo / path).unlink()
        missing = check_skeleton_files(materialized_repo)
        assert path in missing

    @pytest.mark.parametrize("path", skill_paths(SAMPLE_ARGS["repo"]))
    def test_missing_router_skill_file_detected(self, materialized_repo: Path, path: str) -> None:
        assert path.startswith(".agents/skills/flywheel-router-test-repo/")
        assert path not in SKELETON_INVENTORY
        (materialized_repo / path).unlink()
        result = validate_skeleton(materialized_repo)
        assert path in result.missing_files
        assert not result.ok

    def test_router_skill_path_follows_repo_binding(self, materialized_repo: Path) -> None:
        bindings = materialized_repo / ".flywheel" / "playbook-bindings.yml"
        text = bindings.read_text(encoding="utf-8")
        bindings.write_text(
            text.replace("invoice-cloud/test-repo", "invoice-cloud/other"), encoding="utf-8"
        )
        result = validate_skeleton(materialized_repo)
        assert ".agents/skills/flywheel-router-other/SKILL.md" in result.missing_files

    def test_invalid_repo_binding_is_a_playbook_error(self, materialized_repo: Path) -> None:
        bindings = materialized_repo / ".flywheel" / "playbook-bindings.yml"
        text = bindings.read_text(encoding="utf-8")
        bindings.write_text(text.replace("invoice-cloud/test-repo", "org/___"), encoding="utf-8")
        result = validate_skeleton(materialized_repo)
        assert any("org/___" in error for error in result.playbook_errors)

    def test_cli_fails_on_missing_file(self, materialized_repo: Path) -> None:
        (materialized_repo / ".flywheel" / "version").unlink()
        rc = main(["--repo-root", str(materialized_repo)])
        assert rc == 1


# ---------------------------------------------------------------------------
# Consumer workflow checks
# ---------------------------------------------------------------------------


class TestConsumerWorkflows:
    @pytest.mark.parametrize("path", list(CONSUMER_WORKFLOW_DESTINATIONS))
    def test_missing_consumer_workflow_fails(self, materialized_repo: Path, path: str) -> None:
        (materialized_repo / path).unlink()
        result = validate_skeleton(materialized_repo)
        assert not result.ok
        assert path in result.missing_files

    @pytest.mark.parametrize("configured", [False, True])
    def test_suite_workflow_validates_both_renders_and_detects_drift(
        self, materialized_repo: Path, configured: bool
    ) -> None:
        bindings = materialized_repo / ".flywheel/playbook-bindings.yml"
        settings = yaml.safe_load(bindings.read_text(encoding="utf-8"))
        settings.update(TEST_STORY_MODE="run", TEST_FOLDER="tests/scenarios")
        if configured:
            settings["RUNWAY_SUITE_LANE"] = "example/runway/.github/workflows/suite.yml@v1"
        bindings.write_text(yaml.safe_dump(settings), encoding="utf-8")
        materialize(repo_root=materialized_repo, **SAMPLE_ARGS)
        result = validate_skeleton(materialized_repo)
        assert result.ok, result.format_errors()

        workflow = materialized_repo / STORY_PR_SUITE_PATH
        rendered = yaml.safe_load(workflow.read_text(encoding="utf-8"))
        if configured:
            rendered["jobs"]["runway"]["uses"] += "-stale"
        else:
            rendered["jobs"]["result"]["name"] = "Unexpected check name"
        workflow.write_text(yaml.safe_dump(rendered), encoding="utf-8")
        result = validate_skeleton(materialized_repo)
        assert result.content_errors == [
            f"{STORY_PR_SUITE_PATH}: differs from the managed render; rematerialize it"
        ]


# ---------------------------------------------------------------------------
# Template checks
# ---------------------------------------------------------------------------


class TestTemplates:
    @pytest.mark.parametrize("path", list(TEMPLATE_DESTINATIONS))
    def test_missing_template_fails(self, materialized_repo: Path, path: str) -> None:
        (materialized_repo / path).unlink()
        result = validate_skeleton(materialized_repo)
        assert not result.ok
        assert path in result.missing_files


# ---------------------------------------------------------------------------
# Manifest shape validation
# ---------------------------------------------------------------------------


class TestManifestShape:
    def test_missing_manifest_detected(self, materialized_repo: Path) -> None:
        (materialized_repo / MANIFEST_PATH).unlink()
        errors = check_manifest_shape(materialized_repo)
        assert any("missing" in e for e in errors)

    def test_corrupt_json_detected(self, materialized_repo: Path) -> None:
        (materialized_repo / MANIFEST_PATH).write_text("{bad json", encoding="utf-8")
        errors = check_manifest_shape(materialized_repo)
        assert any("not valid JSON" in e for e in errors)

    def test_missing_required_key_detected(self, materialized_repo: Path) -> None:
        manifest_file = materialized_repo / MANIFEST_PATH
        data = json.loads(manifest_file.read_text(encoding="utf-8"))
        del data["flywheel_version"]
        manifest_file.write_text(json.dumps(data), encoding="utf-8")
        errors = check_manifest_shape(materialized_repo)
        assert any("flywheel_version" in e for e in errors)

    def test_files_not_list_detected(self, materialized_repo: Path) -> None:
        manifest_file = materialized_repo / MANIFEST_PATH
        data = json.loads(manifest_file.read_text(encoding="utf-8"))
        data["files"] = "not-a-list"
        manifest_file.write_text(json.dumps(data), encoding="utf-8")
        errors = check_manifest_shape(materialized_repo)
        assert any("'files' must be a list" in e for e in errors)


# ---------------------------------------------------------------------------
# Wrapper version alignment
# ---------------------------------------------------------------------------


class TestWrapperAlignment:
    def test_version_drift_detected(self, materialized_repo: Path) -> None:
        version_file = materialized_repo / ".flywheel" / "version"
        version_file.write_text("v99.99.99\n", encoding="utf-8")
        result = validate_skeleton(materialized_repo)
        assert not result.ok
        assert result.workflow_ref_errors

    def test_jira_closer_wrapper_drift_detected(self, materialized_repo: Path) -> None:
        wrapper = ".github/workflows/flywheel-jira-close-on-merge.yml"
        path = materialized_repo / wrapper
        text, count = re.subn(
            r"(invoice-cloud/Flywheel/\.github/workflows/jira-close-on-merge\.yml@)\S+",
            lambda match: f"{match.group(1)}v0.0.1",
            path.read_text(encoding="utf-8"),
        )
        assert count == 1
        path.write_text(text, encoding="utf-8")
        result = validate_skeleton(materialized_repo)
        assert not result.ok
        assert any(wrapper in error and "v0.0.1" in error for error in result.workflow_ref_errors)

    def test_writeback_merge_wrapper_drift_detected(self, materialized_repo: Path) -> None:
        wrapper = ".github/workflows/flywheel-writeback-merge.yml"
        path = materialized_repo / wrapper
        text, count = re.subn(
            r"(invoice-cloud/Flywheel/\.github/workflows/writeback-merge\.yml@)\S+",
            lambda match: f"{match.group(1)}v0.0.1",
            path.read_text(encoding="utf-8"),
        )
        assert count == 1
        path.write_text(text, encoding="utf-8")
        result = validate_skeleton(materialized_repo)
        assert not result.ok
        assert any(wrapper in error and "v0.0.1" in error for error in result.workflow_ref_errors)


class TestConsumerMaterializeActionPinAlignment:
    """The consumer materialize caller's action pin is checked against .flywheel/version."""

    MATERIALIZE = next(
        dest
        for dest in CONSUMER_WORKFLOW_DESTINATIONS
        if dest == ".github/workflows/flywheel-materialize.yml"
    )

    def _pin(self, repo: Path, ref: str) -> None:
        path = repo / self.MATERIALIZE
        text, count = re.subn(
            r"(invoice-cloud/Flywheel/\.github/actions/materialize-flywheel-skeleton@)\S+",
            lambda match: f"{match.group(1)}{ref}",
            path.read_text(encoding="utf-8"),
        )
        assert count == 1
        path.write_text(text, encoding="utf-8")

    def test_stale_materialize_action_pin_fails(self, materialized_repo: Path) -> None:
        self._pin(materialized_repo, "v0.0.1")
        result = validate_skeleton(materialized_repo)
        assert not result.ok
        assert any(
            self.MATERIALIZE in error and "v0.0.1" in error for error in result.workflow_ref_errors
        )

    def test_aligned_materialize_action_pin_passes(self, materialized_repo: Path) -> None:
        self._pin(materialized_repo, SAMPLE_ARGS["flywheel_version"])
        result = validate_skeleton(materialized_repo)
        assert result.workflow_ref_errors == [], result.format_errors()


class TestNoUpstreamRefExemption:
    """The no-upstream-ref exemption names exactly one wrapper (F9)."""

    GUARD = ".github/workflows/flywheel-version-guard.yml"
    SYNC = ".github/workflows/flywheel-sync.yml"

    def test_guard_wrapper_without_upstream_ref_passes(self, materialized_repo: Path) -> None:
        guard_text = (materialized_repo / self.GUARD).read_text(encoding="utf-8")
        assert find_flywheel_refs(guard_text, Path(self.GUARD)) == ()
        result = validate_skeleton(materialized_repo)
        assert result.workflow_ref_errors == []

    def test_refless_non_guard_wrapper_fails(self, materialized_repo: Path) -> None:
        (materialized_repo / self.SYNC).write_text(
            "name: synthetic refless wrapper\non: workflow_dispatch\njobs:\n"
            "  noop:\n    runs-on: ubuntu-latest\n    steps:\n      - run: 'true'\n",
            encoding="utf-8",
        )
        result = validate_skeleton(materialized_repo)
        assert not result.ok
        assert any(self.SYNC in e for e in result.workflow_ref_errors)

    def test_refless_non_guard_wrapper_fails_cli(self, materialized_repo: Path) -> None:
        (materialized_repo / self.SYNC).write_text(
            "name: synthetic refless wrapper\non: workflow_dispatch\n",
            encoding="utf-8",
        )
        assert main(["--repo-root", str(materialized_repo)]) == 1


class TestManifestPathSafety:
    """The checker mirrors the materializer's deletion-path constraints (F3)."""

    def _write_files_entry(self, repo: Path, entry: str) -> None:
        manifest_file = repo / MANIFEST_PATH
        data = json.loads(manifest_file.read_text(encoding="utf-8"))
        data["files"] = [*data["files"], entry]
        manifest_file.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def test_clean_manifest_has_no_path_errors(self, materialized_repo: Path) -> None:
        result = validate_skeleton(materialized_repo)
        assert result.manifest_errors == []

    @pytest.mark.parametrize(
        ("entry", "expected"),
        [
            ("/etc/passwd", "absolute path"),
            ("../outside.txt", "'..' segment"),
            ("   ", "empty path"),
        ],
    )
    def test_unsafe_entry_reported(
        self, materialized_repo: Path, entry: str, expected: str
    ) -> None:
        self._write_files_entry(materialized_repo, entry)
        result = validate_skeleton(materialized_repo)
        assert not result.ok
        assert any(expected in e for e in result.manifest_errors)

    def test_outside_root_symlink_entry_reported(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        materialize(repo_root=repo, **SAMPLE_ARGS)
        victim = tmp_path / "victim.txt"
        victim.write_text("outside\n", encoding="utf-8")
        (repo / "escape.txt").symlink_to(victim)
        self._write_files_entry(repo, "escape.txt")

        result = validate_skeleton(repo)
        assert any("outside repo root" in e for e in result.manifest_errors)

    def test_non_string_entry_reported(self, materialized_repo: Path) -> None:
        manifest_file = materialized_repo / MANIFEST_PATH
        data = json.loads(manifest_file.read_text(encoding="utf-8"))
        data["files"] = [*data["files"], 17]
        manifest_file.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        result = validate_skeleton(materialized_repo)
        assert any("not a string" in e for e in result.manifest_errors)

    def test_unsafe_entry_fails_cli(self, materialized_repo: Path) -> None:
        self._write_files_entry(materialized_repo, "/etc/passwd")
        assert main(["--repo-root", str(materialized_repo)]) == 1


# ---------------------------------------------------------------------------
# Playbook binding health
# ---------------------------------------------------------------------------


class TestPlaybookBindings:
    def test_missing_bindings_file_detected(self, materialized_repo: Path) -> None:
        (materialized_repo / ".flywheel" / "playbook-bindings.yml").unlink()
        result = validate_skeleton(materialized_repo)
        assert not result.ok

    def test_valid_bindings_pass(self, materialized_repo: Path) -> None:
        result = validate_skeleton(materialized_repo)
        assert not result.playbook_errors


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------


class TestCLI:
    def test_help_exits_zero(self) -> None:
        with pytest.raises(SystemExit) as exc_info:
            main(["--help"])
        assert exc_info.value.code == 0

    def test_nonexistent_dir_returns_error(self, tmp_path: Path) -> None:
        rc = main(["--repo-root", str(tmp_path / "does-not-exist")])
        assert rc == 1

    def test_full_validation_pass(self, materialized_repo: Path) -> None:
        rc = main(["--repo-root", str(materialized_repo)])
        assert rc == 0

    def test_full_validation_fail(self, materialized_repo: Path) -> None:
        (materialized_repo / ".flywheel" / "version").unlink()
        rc = main(["--repo-root", str(materialized_repo)])
        assert rc == 1


# ---------------------------------------------------------------------------
# Content validation (v0.5.1-style defects)
# ---------------------------------------------------------------------------


@pytest.fixture()
def v051_style_repo(materialized_repo: Path) -> Path:
    """Extend a valid materialized repo with v0.5.1-era content defects.

    Adds:
    - ``project_key: YOUR_PROJECT_KEY`` and a ``Copy this file`` header
      in ``sync-stories-to-jira.yml``.
    - A ``whiteout59/`` dead-org reference in a fabricated
      ``populate-story-acus-caller.yml`` (simulating the stale caller that
      existed in v0.5.1 inventories).

    The base ``materialized_repo`` is already valid per the current checker
    (post-fix materializer), so we only inject the defects here.
    """
    wf_dir = materialized_repo / ".github" / "workflows"

    sync_file = wf_dir / "sync-stories-to-jira.yml"
    original = sync_file.read_text(encoding="utf-8")
    sync_file.write_text(
        "# Copy this file to your repo's .github/workflows/ directory\n"
        + original
        + "\n  project_key: YOUR_PROJECT_KEY\n",
        encoding="utf-8",
    )

    acus_file = wf_dir / "populate-story-acus.yml"
    acus_original = acus_file.read_text(encoding="utf-8")
    acus_file.write_text(
        acus_original + "\n    uses: whiteout59/methodology-framework/"
        ".github/workflows/populate-story-acus.yml@v0.1.0\n",
        encoding="utf-8",
    )

    return materialized_repo


class TestContentValidationV051:
    """v0.5.1-style failing fixture — all three content defects detected."""

    def test_cli_returns_one(
        self,
        v051_style_repo: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        rc = main(["--repo-root", str(v051_style_repo)])
        assert rc == 1
        captured = capsys.readouterr()
        assert "unsubstituted placeholder" in captured.err
        assert "dead-org reference" in captured.err
        assert "template instruction header" in captured.err

    def test_all_three_finding_kinds_present(self, v051_style_repo: Path) -> None:
        result = validate_skeleton(v051_style_repo)
        errors = result.content_errors
        assert any("unsubstituted placeholder: YOUR_PROJECT_KEY" in e for e in errors)
        assert any("dead-org reference: whiteout59/" in e for e in errors)
        assert any("template instruction header: Copy this file" in e for e in errors)

    def test_finding_paths_correct(self, v051_style_repo: Path) -> None:
        result = validate_skeleton(v051_style_repo)
        errors = result.content_errors
        assert any(
            e.startswith(".github/workflows/sync-stories-to-jira.yml:")
            and "unsubstituted placeholder" in e
            for e in errors
        )
        assert any(
            e.startswith(".github/workflows/populate-story-acus.yml:")
            and "dead-org reference" in e
            for e in errors
        )
        assert any(
            e.startswith(".github/workflows/sync-stories-to-jira.yml:")
            and "template instruction header" in e
            for e in errors
        )


class TestContentValidationFixedSkeleton:
    """A fresh materialization from the current (post-fix) materializer passes."""

    def test_fixed_materialization_passes(self, materialized_repo: Path) -> None:
        rc = main(["--repo-root", str(materialized_repo)])
        assert rc == 0

    def test_no_content_errors(self, materialized_repo: Path) -> None:
        result = validate_skeleton(materialized_repo)
        assert result.content_errors == []


class TestContentValidationRouterBaseRegression:
    """router-base.body.md containing whiteout59/ must NOT trigger dead-org."""

    def test_router_base_with_whiteout59_passes(self, materialized_repo: Path) -> None:
        router_base = materialized_repo / "methodology" / "playbooks" / "router-base.body.md"
        original = router_base.read_text(encoding="utf-8")
        router_base.write_text(
            original + "\n| `{{REPO}}` | GitHub repo. | `whiteout59/centralized-pipeline-ui` |\n",
            encoding="utf-8",
        )
        result = validate_skeleton(materialized_repo)
        assert not any("dead-org reference" in e for e in result.content_errors)


# ---------------------------------------------------------------------------
# Class B (seed-once) manifest exclusion
# ---------------------------------------------------------------------------


class TestClassBManifestExclusion:
    @pytest.mark.parametrize(
        "class_b_path",
        [
            "docs/requirements.md",
            "docs/stories/epic0-bootstrap/epic.md",
            "docs/stories/epic0-bootstrap/loop-smoke-test-repo.md",
        ],
    )
    def test_class_b_path_in_manifest_fails(
        self,
        materialized_repo: Path,
        capsys: pytest.CaptureFixture[str],
        class_b_path: str,
    ) -> None:
        manifest_file = materialized_repo / MANIFEST_PATH
        data = json.loads(manifest_file.read_text(encoding="utf-8"))
        data["files"] = sorted([*data["files"], class_b_path])
        manifest_file.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

        result = validate_skeleton(materialized_repo)
        assert not result.ok
        assert any(class_b_path in err for err in result.manifest_errors), result.format_errors()

        rc = main(["--repo-root", str(materialized_repo)])
        assert rc == 1
        assert class_b_path in capsys.readouterr().err

    def test_seeded_files_on_disk_do_not_fail_the_check(self, materialized_repo: Path) -> None:
        # Class B content is legitimate in an adopter repo — only a manifest entry is not.
        (materialized_repo / "docs").mkdir(exist_ok=True)
        (materialized_repo / "docs" / "requirements.md").write_text("# Reqs\n", encoding="utf-8")
        assert validate_skeleton(materialized_repo).ok
