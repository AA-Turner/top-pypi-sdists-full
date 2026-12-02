"""Static tests for the materialize-flywheel-skeleton GitHub Action metadata."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

ACTION_PATH = (
    Path(__file__).resolve().parent.parent
    / ".github"
    / "actions"
    / "materialize-flywheel-skeleton"
    / "action.yml"
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def action_meta() -> dict[str, Any]:
    """Load and parse the action.yml metadata."""
    assert ACTION_PATH.exists(), f"Action file not found: {ACTION_PATH}"
    data: dict[str, Any] = yaml.safe_load(ACTION_PATH.read_text(encoding="utf-8"))
    return data


def _step_named(action_meta: dict[str, Any], name: str) -> dict[str, Any]:
    steps = action_meta.get("runs", {}).get("steps", [])
    step = next((s for s in steps if s.get("name") == name), None)
    assert isinstance(step, dict), f"Step not found: {name}"
    return step


# ---------------------------------------------------------------------------
# Action file existence
# ---------------------------------------------------------------------------


class TestActionFileExists:
    def test_action_yml_exists(self) -> None:
        assert ACTION_PATH.exists()

    def test_action_yml_is_file(self) -> None:
        assert ACTION_PATH.is_file()


# ---------------------------------------------------------------------------
# Top-level metadata
# ---------------------------------------------------------------------------


class TestTopLevelMetadata:
    def test_has_name(self, action_meta: dict[str, Any]) -> None:
        assert "name" in action_meta
        assert isinstance(action_meta["name"], str)
        assert len(action_meta["name"]) > 0

    def test_has_description(self, action_meta: dict[str, Any]) -> None:
        assert "description" in action_meta
        assert isinstance(action_meta["description"], str)

    def test_uses_composite(self, action_meta: dict[str, Any]) -> None:
        runs = action_meta.get("runs", {})
        assert isinstance(runs, dict)
        assert runs.get("using") == "composite"


# ---------------------------------------------------------------------------
# Required inputs
# ---------------------------------------------------------------------------

REQUIRED_INPUTS: tuple[str, ...] = (
    "repo-root",
    "flywheel-version",
    "flywheel-package-version",
    "repo",
    "project-key",
    "playbook-id",
    "req-doc-path",
    "story-path-pattern",
    "config-doc-path",
    "commit-mode",
    "branch-name",
    "pr-title",
    "pr-body",
    "token",
)


class TestInputs:
    def test_inputs_section_exists(self, action_meta: dict[str, Any]) -> None:
        assert "inputs" in action_meta
        assert isinstance(action_meta["inputs"], dict)

    @pytest.mark.parametrize("input_name", REQUIRED_INPUTS)
    def test_input_defined(self, action_meta: dict[str, Any], input_name: str) -> None:
        inputs = action_meta.get("inputs", {})
        assert input_name in inputs, f"Missing input: {input_name}"

    @pytest.mark.parametrize("input_name", REQUIRED_INPUTS)
    def test_input_has_description(self, action_meta: dict[str, Any], input_name: str) -> None:
        inputs = action_meta.get("inputs", {})
        input_def = inputs.get(input_name, {})
        assert "description" in input_def, f"Input '{input_name}' missing description"
        assert len(str(input_def["description"])) > 0

    def test_flywheel_version_required(self, action_meta: dict[str, Any]) -> None:
        inputs = action_meta.get("inputs", {})
        assert inputs["flywheel-version"].get("required") is True

    def test_flywheel_package_version_required(self, action_meta: dict[str, Any]) -> None:
        inputs = action_meta.get("inputs", {})
        assert inputs["flywheel-package-version"].get("required") is True

    def test_repo_required(self, action_meta: dict[str, Any]) -> None:
        inputs = action_meta.get("inputs", {})
        assert inputs["repo"].get("required") is True

    def test_project_key_required(self, action_meta: dict[str, Any]) -> None:
        inputs = action_meta.get("inputs", {})
        assert inputs["project-key"].get("required") is True

    def test_playbook_id_required(self, action_meta: dict[str, Any]) -> None:
        inputs = action_meta.get("inputs", {})
        assert inputs["playbook-id"].get("required") is True

    def test_req_doc_path_required(self, action_meta: dict[str, Any]) -> None:
        inputs = action_meta.get("inputs", {})
        assert inputs["req-doc-path"].get("required") is True

    def test_story_path_pattern_required(self, action_meta: dict[str, Any]) -> None:
        inputs = action_meta.get("inputs", {})
        assert inputs["story-path-pattern"].get("required") is True

    def test_config_doc_path_required(self, action_meta: dict[str, Any]) -> None:
        inputs = action_meta.get("inputs", {})
        assert inputs["config-doc-path"].get("required") is True

    def test_allow_rollback_defaults_false_and_is_optional(
        self, action_meta: dict[str, Any]
    ) -> None:
        allow_rollback = action_meta["inputs"]["allow-rollback"]
        assert allow_rollback.get("required") is False
        assert allow_rollback.get("default") == "false"
        assert ".flywheel/version" in allow_rollback.get("description", "")


# ---------------------------------------------------------------------------
# Commit-mode input
# ---------------------------------------------------------------------------


class TestCommitMode:
    def test_commit_mode_default_is_pull_request(self, action_meta: dict[str, Any]) -> None:
        inputs = action_meta.get("inputs", {})
        commit_mode = inputs.get("commit-mode", {})
        assert commit_mode.get("default") == "pull-request"

    def test_commit_mode_not_required(self, action_meta: dict[str, Any]) -> None:
        inputs = action_meta.get("inputs", {})
        commit_mode = inputs.get("commit-mode", {})
        assert commit_mode.get("required") is not True


# ---------------------------------------------------------------------------
# Token input (cross-repo credential support)
# ---------------------------------------------------------------------------


class TestTokenInput:
    def test_token_input_exists(self, action_meta: dict[str, Any]) -> None:
        inputs = action_meta.get("inputs", {})
        assert "token" in inputs

    def test_token_has_default(self, action_meta: dict[str, Any]) -> None:
        inputs = action_meta.get("inputs", {})
        token = inputs.get("token", {})
        assert "default" in token

    def test_token_not_required(self, action_meta: dict[str, Any]) -> None:
        inputs = action_meta.get("inputs", {})
        token = inputs.get("token", {})
        assert token.get("required") is not True


# ---------------------------------------------------------------------------
# Composite steps structure
# ---------------------------------------------------------------------------


class TestSteps:
    def test_has_steps(self, action_meta: dict[str, Any]) -> None:
        runs = action_meta.get("runs", {})
        assert isinstance(runs, dict)
        steps = runs.get("steps", [])
        assert isinstance(steps, list)
        assert len(steps) > 0

    def test_install_step_present(self, action_meta: dict[str, Any]) -> None:
        """At least one step installs FlywheelIC."""
        steps = action_meta.get("runs", {}).get("steps", [])
        install_steps = [
            s
            for s in steps
            if "FlywheelIC" in str(s.get("run", "")) or "pip install" in str(s.get("run", ""))
        ]
        assert len(install_steps) > 0, "No step installs FlywheelIC"

    def test_materializer_cli_step_present(self, action_meta: dict[str, Any]) -> None:
        """At least one step runs the materializer CLI."""
        steps = action_meta.get("runs", {}).get("steps", [])
        mat_steps = [s for s in steps if "materialize_flywheel_skeleton" in str(s.get("run", ""))]
        assert len(mat_steps) > 0, "No step runs materialize_flywheel_skeleton"

    def test_materializer_cli_conditionally_passes_allow_rollback(
        self, action_meta: dict[str, Any]
    ) -> None:
        steps = action_meta.get("runs", {}).get("steps", [])
        mat_step = next(
            s for s in steps if "materialize_flywheel_skeleton" in str(s.get("run", ""))
        )
        run = str(mat_step["run"])
        assert "${{ inputs.allow-rollback }}" in run
        assert '[ "${{ inputs.allow-rollback }}" = "true" ]' in run
        assert "--allow-rollback" in run

    def test_checker_cli_step_present(self, action_meta: dict[str, Any]) -> None:
        """At least one step runs the skeleton checker CLI."""
        steps = action_meta.get("runs", {}).get("steps", [])
        check_steps = [s for s in steps if "check_flywheel_skeleton" in str(s.get("run", ""))]
        assert len(check_steps) > 0, "No step runs check_flywheel_skeleton"

    def test_summary_step_present(self, action_meta: dict[str, Any]) -> None:
        """At least one step writes to GITHUB_STEP_SUMMARY."""
        steps = action_meta.get("runs", {}).get("steps", [])
        summary_steps = [s for s in steps if "GITHUB_STEP_SUMMARY" in str(s.get("run", ""))]
        assert len(summary_steps) > 0, "No step writes to GITHUB_STEP_SUMMARY"

    def test_pr_step_present(self, action_meta: dict[str, Any]) -> None:
        """At least one step handles PR creation."""
        steps = action_meta.get("runs", {}).get("steps", [])
        pr_steps = [
            s
            for s in steps
            if "pr create" in str(s.get("run", "")).lower()
            or "pull-request" in str(s.get("if", "")).lower()
            or "pull-request" in str(s.get("name", "")).lower()
        ]
        assert len(pr_steps) > 0, "No step handles PR creation"

    def test_direct_commit_step_present(self, action_meta: dict[str, Any]) -> None:
        """At least one step handles direct commit mode."""
        steps = action_meta.get("runs", {}).get("steps", [])
        direct_steps = [
            s
            for s in steps
            if "direct" in str(s.get("run", "")).lower()
            or "direct" in str(s.get("if", "")).lower()
            or "direct" in str(s.get("name", "")).lower()
        ]
        assert len(direct_steps) > 0, "No step handles direct commit mode"

    def test_write_access_check_present(self, action_meta: dict[str, Any]) -> None:
        """At least one step checks write access."""
        steps = action_meta.get("runs", {}).get("steps", [])
        access_steps = [
            s
            for s in steps
            if "write access" in str(s.get("name", "")).lower()
            or "write access" in str(s.get("run", "")).lower()
        ]
        assert len(access_steps) > 0, "No step verifies write access"

    def test_renormalize_check_step_present(self, action_meta: dict[str, Any]) -> None:
        """Stamping the root .gitattributes must never rewrite a committed blob."""
        step = _step_named(action_meta, "Check renormalization")
        run = str(step.get("run", ""))
        assert "git add --renormalize ." in run
        assert "git write-tree" in run
        assert "git diff-tree -r --name-only" in run
        assert "skeleton-manifest.json" not in run, (
            "the check diffs index trees; it must not filter against the manifest"
        )
        assert "renormalize: no-op — index unchanged by renormalization" in run
        assert (
            "these blobs are stored with CRLF; renormalize them in a separate, explicit "
            "commit before materializing — a skeleton bump must not rewrite history it "
            "does not own"
        ) in run
        assert "::error::" in run

    def test_renormalize_check_precedes_persistence(self, action_meta: dict[str, Any]) -> None:
        """A refused renormalization must fail before any commit or PR is made."""
        names = [s.get("name") for s in action_meta.get("runs", {}).get("steps", [])]
        renormalize = names.index("Check renormalization")

        later_steps = (
            "Detect changed files",
            "Commit changes (direct mode)",
            "Create or update PR",
        )
        for later in later_steps:
            assert renormalize < names.index(later), (
                f"'Check renormalization' must run before '{later}'"
            )

    def test_pr_body_default_states_gitattributes_ownership(
        self, action_meta: dict[str, Any]
    ) -> None:
        default = str(action_meta["inputs"]["pr-body"]["default"])
        assert "skeleton-owned" in default
        assert "normalization only" in default
        assert "subdirectory `.gitattributes`" in default

    def test_all_steps_have_shell(self, action_meta: dict[str, Any]) -> None:
        """All run steps in a composite action must declare shell."""
        steps = action_meta.get("runs", {}).get("steps", [])
        for step in steps:
            if "run" in step:
                assert "shell" in step, (
                    f"Step '{step.get('name', '<unnamed>')}' has 'run' but no 'shell'"
                )

    def test_change_detection_step_present(self, action_meta: dict[str, Any]) -> None:
        """At least one step detects changed files."""
        steps = action_meta.get("runs", {}).get("steps", [])
        detect_steps = [
            s
            for s in steps
            if "changed" in str(s.get("name", "")).lower()
            or "git diff" in str(s.get("run", ""))
            or "git status --porcelain" in str(s.get("run", ""))
        ]
        assert len(detect_steps) > 0, "No step detects changed files"

    def test_change_detection_uses_git_status_porcelain(self, action_meta: dict[str, Any]) -> None:
        """Untracked materialized files must count as changes."""
        step = _step_named(action_meta, "Detect changed files")
        run = str(step.get("run", ""))
        assert "git status --porcelain" in run
        assert "git status --short" in run

    def test_change_detection_does_not_rely_only_on_git_diff(
        self, action_meta: dict[str, Any]
    ) -> None:
        """Diff-only checks ignore untracked files in brand-new repos."""
        step = _step_named(action_meta, "Detect changed files")
        run = str(step.get("run", ""))
        assert "git status --porcelain" in run
        assert "git diff --quiet" not in run
        assert "git diff --cached --quiet" not in run

    def test_pr_mode_still_commits_with_git_add_all(self, action_meta: dict[str, Any]) -> None:
        step = _step_named(action_meta, "Create or update PR")
        run = str(step.get("run", ""))
        assert "git add -A" in run

    def test_no_op_reporting_step_present(self, action_meta: dict[str, Any]) -> None:
        """At least one step reports when there are no changes."""
        steps = action_meta.get("runs", {}).get("steps", [])
        noop_steps = [
            s
            for s in steps
            if "no-op" in str(s.get("name", "")).lower()
            or "no changes" in str(s.get("run", "")).lower()
            or "already up to date" in str(s.get("run", "")).lower()
        ]
        assert len(noop_steps) > 0, "No step reports the no-op case"

    def test_commit_mode_validation_step_present(self, action_meta: dict[str, Any]) -> None:
        """At least one step validates the commit-mode input."""
        steps = action_meta.get("runs", {}).get("steps", [])
        validate_steps = [
            s
            for s in steps
            if "commit-mode" in str(s.get("run", ""))
            and ("error" in str(s.get("run", "")).lower() or "exit 1" in str(s.get("run", "")))
        ]
        assert len(validate_steps) > 0, "No step validates commit-mode input"


# ---------------------------------------------------------------------------
# branch-name validation (METH-53 / F4)
# ---------------------------------------------------------------------------

BRANCH_VALIDATION_STEP = "Validate branch-name input"


def _branch_validation_script(action_meta: dict[str, Any]) -> str:
    return str(_step_named(action_meta, BRANCH_VALIDATION_STEP)["run"])


def _run_branch_validation(
    script: str, repo_root: Path, branch: str
) -> subprocess.CompletedProcess[str]:
    # Mirror the shell GitHub Actions uses for composite `run` steps.
    return subprocess.run(
        ["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", script],
        capture_output=True,
        text=True,
        env={**os.environ, "BRANCH": branch, "REPO_ROOT": str(repo_root)},
    )


@pytest.fixture()
def git_repo(tmp_path: Path) -> Path:
    """A git repo whose default branch (via origin/HEAD) is 'trunk'."""
    subprocess.run(["git", "init", "-q", "-b", "trunk", str(tmp_path)], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(tmp_path),
            "symbolic-ref",
            "refs/remotes/origin/HEAD",
            "refs/remotes/origin/trunk",
        ],
        check=True,
    )
    return tmp_path


class TestBranchNameValidationMetadata:
    def test_validation_step_present(self, action_meta: dict[str, Any]) -> None:
        step = _step_named(action_meta, BRANCH_VALIDATION_STEP)
        assert step.get("shell") == "bash"
        assert step.get("env", {}).get("BRANCH") == "${{ inputs.branch-name }}"

    def test_validation_step_runs_only_in_pr_mode(self, action_meta: dict[str, Any]) -> None:
        step = _step_named(action_meta, BRANCH_VALIDATION_STEP)
        assert "pull-request" in str(step.get("if", ""))

    def test_validation_precedes_checkout_and_force_push(
        self, action_meta: dict[str, Any]
    ) -> None:
        names = [s.get("name") for s in action_meta.get("runs", {}).get("steps", [])]
        assert names.index(BRANCH_VALIDATION_STEP) < names.index("Create or update PR")

    def test_validation_discovers_default_branch(self, action_meta: dict[str, Any]) -> None:
        run = _branch_validation_script(action_meta)
        assert "refs/remotes/origin/HEAD" in run
        assert "HEAD branch: " in run


class TestBranchNameValidationBehavior:
    @pytest.mark.parametrize(
        "branch",
        [
            "",
            "   ",
            "main",
            "master",
            "trunk",
            "bad branch",
            "feature;rm -rf /",
            "feat~1",
            "feat^2",
        ],
    )
    def test_rejected_branches(
        self, action_meta: dict[str, Any], git_repo: Path, branch: str
    ) -> None:
        result = _run_branch_validation(_branch_validation_script(action_meta), git_repo, branch)
        assert result.returncode != 0, result.stdout
        assert "::error::" in result.stdout
        if branch.strip():
            assert branch in result.stdout

    @pytest.mark.parametrize(
        "branch",
        ["flywheel/materialize-skeleton", "chore/skeleton.v2", "METH-53/branch_1"],
    )
    def test_accepted_branches(
        self, action_meta: dict[str, Any], git_repo: Path, branch: str
    ) -> None:
        result = _run_branch_validation(_branch_validation_script(action_meta), git_repo, branch)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "validated" in result.stdout


# ---------------------------------------------------------------------------
# Renormalize check behavior (METH-132)
# ---------------------------------------------------------------------------

RENORMALIZE_STEP = "Check renormalization"
MANIFEST = ".flywheel/skeleton-manifest.json"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def _write(repo: Path, rel: str, text: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def _commit(repo: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        _write(repo, rel, text)
        # Backdate so the index entries are never racily clean: a racy entry is
        # re-hashed through the *current* attributes by the next `git add`.
        os.utime(repo / rel, (1_000_000_000, 1_000_000_000))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "seed")


@pytest.fixture()
def renorm_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    _git(repo, "config", "user.name", "Test")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "core.autocrlf", "false")
    return repo


def _run_renormalize_check(
    action_meta: dict[str, Any], repo: Path
) -> subprocess.CompletedProcess[str]:
    script = repo.parent / "check-renormalization.sh"
    script.write_text(str(_step_named(action_meta, RENORMALIZE_STEP)["run"]), encoding="utf-8")
    # Mirror the shell GitHub Actions uses for composite `run` steps.
    return subprocess.run(
        ["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", str(script)],
        capture_output=True,
        text=True,
        cwd=repo,
        env={**os.environ, "REPO_ROOT": "."},
    )


@pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("git") is None,
    reason="the renormalize check is a bash script driving git; both must be on PATH",
)
class TestRenormalizeCheckBehavior:
    def test_manifest_rewrite_is_a_no_op(
        self, action_meta: dict[str, Any], renorm_repo: Path
    ) -> None:
        _commit(
            renorm_repo,
            {
                MANIFEST: '{"version": "v0.21.0", "files": [".gitattributes"]}\n',
                "README.md": "# readme\n",
            },
        )
        _write(renorm_repo, MANIFEST, '{"version": "v0.21.1", "files": [".gitattributes"]}\n')
        _write(renorm_repo, ".gitattributes", "* text=auto\n")
        _write(renorm_repo, "docs/new-skeleton-file.md", "new\n")

        result = _run_renormalize_check(action_meta, renorm_repo)

        assert result.returncode == 0, result.stdout + result.stderr
        assert "renormalize: no-op" in result.stdout

    def test_crlf_blob_is_refused(self, action_meta: dict[str, Any], renorm_repo: Path) -> None:
        _commit(renorm_repo, {"notes.txt": "one\r\ntwo\r\n"})
        _write(renorm_repo, ".gitattributes", "* text=auto\n")

        result = _run_renormalize_check(action_meta, renorm_repo)
        output = result.stdout + result.stderr

        assert result.returncode == 1, output
        assert "::error::" in output
        assert "notes.txt" in output
        assert "renormalize: no-op" not in output

    def test_crlf_blob_refused_without_naming_rewritten_manifest(
        self, action_meta: dict[str, Any], renorm_repo: Path
    ) -> None:
        _commit(
            renorm_repo,
            {
                MANIFEST: '{"version": "v0.21.0", "files": [".gitattributes"]}\n',
                "notes.txt": "one\r\ntwo\r\n",
            },
        )
        _write(renorm_repo, MANIFEST, '{"version": "v0.21.1", "files": [".gitattributes"]}\n')
        _write(renorm_repo, ".gitattributes", "* text=auto\n")

        result = _run_renormalize_check(action_meta, renorm_repo)
        output = result.stdout + result.stderr

        assert result.returncode == 1, output
        assert "notes.txt" in output
        assert MANIFEST not in output


# ---------------------------------------------------------------------------
# Create or update PR: the lease ref is fetched before the push (METH-179)
# ---------------------------------------------------------------------------

CREATE_PR_STEP = "Create or update PR"
PR_BRANCH = "flywheel/materialize-skeleton"
_GUARDED_FETCH_RE = re.compile(r"^if FETCH_ERR=\$\(git fetch .*?^fi\n", re.MULTILINE | re.DOTALL)


def _create_pr_script(action_meta: dict[str, Any], repo_root: Path) -> str:
    run = str(_step_named(action_meta, CREATE_PR_STEP)["run"])
    for name, value in {
        "repo-root": str(repo_root),
        "branch-name": PR_BRANCH,
        "pr-title": "chore: materialize",
        "pr-body": "body",
    }.items():
        run = run.replace("${{ inputs.%s }}" % name, value)
    assert "${{" not in run, run
    return run


def _remote_tip(origin: Path, branch: str) -> str | None:
    result = subprocess.run(
        ["git", "--git-dir", str(origin), "rev-parse", "--verify", "-q", f"refs/heads/{branch}"],
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def _origin_refs(origin: Path) -> str:
    return subprocess.run(
        ["git", "--git-dir", str(origin), "show-ref"], capture_output=True, text=True
    ).stdout


@pytest.fixture()
def push_env(tmp_path: Path) -> dict[str, Path]:
    """A bare origin on `main`, a seed checkout and a shallow single-branch clone."""
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    seed = tmp_path / "seed"
    subprocess.run(["git", "clone", "-q", str(origin), str(seed)], check=True)
    _git(seed, "config", "user.name", "Test")
    _git(seed, "config", "user.email", "test@example.com")
    _git(seed, "checkout", "-q", "-b", "main")
    _commit(seed, {"README.md": "seed\n"})
    _git(seed, "push", "-q", "origin", "main")
    clone = tmp_path / "clone"
    subprocess.run(
        [
            "git",
            "clone",
            "-q",
            "--depth",
            "1",
            "--single-branch",
            "--branch",
            "main",
            origin.as_uri(),
            str(clone),
        ],
        check=True,
    )
    _write(clone, ".flywheel/version", "v9.9.9\n")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_text(f'#!/bin/sh\necho "$@" >> "{tmp_path / "gh.log"}"\nexit 0\n', encoding="utf-8")
    gh.chmod(0o755)
    return {
        "origin": origin,
        "seed": seed,
        "clone": clone,
        "bin": bin_dir,
        "gh_log": tmp_path / "gh.log",
    }


def _run_create_pr(script: str, env: dict[str, Path]) -> subprocess.CompletedProcess[str]:
    # Mirror the shell GitHub Actions uses for composite `run` steps.
    return subprocess.run(
        ["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", script],
        capture_output=True,
        text=True,
        env={
            **os.environ,
            "PATH": f"{env['bin']}{os.pathsep}{os.environ['PATH']}",
            "GIT_TERMINAL_PROMPT": "0",
        },
    )


@pytest.mark.skipif(
    shutil.which("bash") is None or shutil.which("git") is None,
    reason="the step is a bash script driving git; both must be on PATH",
)
class TestCreateOrUpdatePrPushBehavior:
    def test_existing_remote_branch_is_fetched_then_updated(
        self, action_meta: dict[str, Any], push_env: dict[str, Path]
    ) -> None:
        seed = push_env["seed"]
        _git(seed, "checkout", "-q", "-b", PR_BRANCH)
        _commit(seed, {"previous.txt": "a previous materialize run\n"})
        _git(seed, "push", "-q", "origin", PR_BRANCH)

        result = _run_create_pr(_create_pr_script(action_meta, push_env["clone"]), push_env)

        assert result.returncode == 0, result.stdout + result.stderr
        clone_head = subprocess.run(
            ["git", "-C", str(push_env["clone"]), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        assert _remote_tip(push_env["origin"], PR_BRANCH) == clone_head

    def test_without_the_fetch_the_lease_falsely_rejects(
        self, action_meta: dict[str, Any], push_env: dict[str, Path]
    ) -> None:
        """Negative control: the false rejection the fetch removes."""
        seed = push_env["seed"]
        _git(seed, "checkout", "-q", "-b", PR_BRANCH)
        _commit(seed, {"previous.txt": "a previous materialize run\n"})
        _git(seed, "push", "-q", "origin", PR_BRANCH)
        previous_tip = _remote_tip(push_env["origin"], PR_BRANCH)
        script = _create_pr_script(action_meta, push_env["clone"])
        script, removed = _GUARDED_FETCH_RE.subn("", script)
        assert removed == 1

        result = _run_create_pr(script, push_env)

        assert result.returncode != 0
        assert "stale info" in result.stderr
        assert _remote_tip(push_env["origin"], PR_BRANCH) == previous_tip

    def test_absent_remote_branch_is_tolerated_and_created(
        self, action_meta: dict[str, Any], push_env: dict[str, Path]
    ) -> None:
        assert _remote_tip(push_env["origin"], PR_BRANCH) is None

        result = _run_create_pr(_create_pr_script(action_meta, push_env["clone"]), push_env)

        assert result.returncode == 0, result.stdout + result.stderr
        assert "::error::" not in result.stdout
        assert _remote_tip(push_env["origin"], PR_BRANCH) is not None
        assert push_env["gh_log"].exists()

    def test_other_fetch_failure_fails_loudly_without_pushing(
        self, action_meta: dict[str, Any], push_env: dict[str, Path], tmp_path: Path
    ) -> None:
        clone = push_env["clone"]
        _git(clone, "remote", "set-url", "origin", str(tmp_path / "no-such-origin.git"))
        refs_before = _origin_refs(push_env["origin"])

        result = _run_create_pr(_create_pr_script(action_meta, clone), push_env)

        assert result.returncode != 0
        assert "::error::Could not fetch origin/" in result.stdout
        assert "does not appear to be a git repository" in result.stdout
        assert "git push" not in result.stdout + result.stderr
        assert not push_env["gh_log"].exists()
        _git(clone, "remote", "set-url", "origin", str(push_env["origin"]))
        refs_after = _origin_refs(push_env["origin"])
        assert refs_after == refs_before
        assert _remote_tip(push_env["origin"], PR_BRANCH) is None


# ---------------------------------------------------------------------------
# Workflow trigger warnings in the summary (METH-167)
# ---------------------------------------------------------------------------

SUMMARY_STEPS_BOTH_BRANCHES = ("Report no-op", "Write summary")


class TestSummaryStepWorkflowPrFilters:
    @pytest.mark.parametrize("step_name", SUMMARY_STEPS_BOTH_BRANCHES)
    def test_summary_step_invokes_check_workflow_pr_filters(
        self, action_meta: dict[str, Any], step_name: str
    ) -> None:
        run = str(_step_named(action_meta, step_name)["run"])
        assert "python -m methodology_framework.check_workflow_pr_filters" in run
        assert '--repo-root "${{ inputs.repo-root }}"' in run

    @pytest.mark.parametrize("step_name", SUMMARY_STEPS_BOTH_BRANCHES)
    def test_check_workflow_pr_filters_runs_after_existing_summary_lines(
        self, action_meta: dict[str, Any], step_name: str
    ) -> None:
        run = str(_step_named(action_meta, step_name)["run"])
        last_summary_line = run.rindex('>> "$GITHUB_STEP_SUMMARY"')
        assert run.index("check_workflow_pr_filters") > last_summary_line

    def test_summary_steps_cover_both_branches(self, action_meta: dict[str, Any]) -> None:
        conditions = {
            name: str(_step_named(action_meta, name).get("if", ""))
            for name in SUMMARY_STEPS_BOTH_BRANCHES
        }
        assert "steps.changes.outputs.changed == 'false'" in conditions["Report no-op"]
        assert "steps.changes.outputs.changed == 'true'" in conditions["Write summary"]

    @pytest.mark.parametrize("step_name", SUMMARY_STEPS_BOTH_BRANCHES)
    def test_check_workflow_pr_filters_cannot_fail_the_step(
        self, action_meta: dict[str, Any], step_name: str
    ) -> None:
        run = str(_step_named(action_meta, step_name)["run"])
        call = next(line for line in run.splitlines() if "check_workflow_pr_filters" in line)
        assert "|| true" in call


# ---------------------------------------------------------------------------
# Required check set adequacy warning in both branches (METH-194)
# ---------------------------------------------------------------------------

ADEQUACY_MODULE = "methodology_framework.check_required_check_adequacy"


def _steps_invoking(action_meta: dict[str, Any], module: str) -> list[dict[str, Any]]:
    steps = action_meta.get("runs", {}).get("steps", [])
    return [s for s in steps if module in str(s.get("run", ""))]


def _invocation_line(step: dict[str, Any], module: str) -> str:
    return next(line.strip() for line in str(step["run"]).splitlines() if module in line)


class TestRequiredCheckAdequacyStep:
    def test_module_runs_in_the_no_op_and_changed_branches(
        self, action_meta: dict[str, Any]
    ) -> None:
        steps = _steps_invoking(action_meta, ADEQUACY_MODULE)
        conditions = sorted(str(step.get("if", "")) for step in steps)
        assert conditions == [
            "steps.changes.outputs.changed == 'false'",
            "steps.changes.outputs.changed == 'true'",
        ]

    def test_module_runs_wherever_the_pr_filter_check_runs(
        self, action_meta: dict[str, Any]
    ) -> None:
        filter_steps = _steps_invoking(action_meta, "check_workflow_pr_filters")
        adequacy_steps = _steps_invoking(action_meta, ADEQUACY_MODULE)
        assert [s["name"] for s in adequacy_steps] == [s["name"] for s in filter_steps]

    def test_invocation_reads_github_repository_and_cannot_fail_the_step(
        self, action_meta: dict[str, Any]
    ) -> None:
        for step in _steps_invoking(action_meta, ADEQUACY_MODULE):
            assert _invocation_line(step, ADEQUACY_MODULE) == (
                f'python -m {ADEQUACY_MODULE} --repo "$GITHUB_REPOSITORY" || true'
            )

    def test_step_token_is_the_action_token_input(self, action_meta: dict[str, Any]) -> None:
        for step in _steps_invoking(action_meta, ADEQUACY_MODULE):
            assert step.get("env", {}).get("GH_TOKEN") == "${{ inputs.token }}"

    @pytest.mark.skipif(shutil.which("bash") is None, reason="the step line is bash")
    def test_failing_module_leaves_the_step_green(
        self, action_meta: dict[str, Any], tmp_path: Path
    ) -> None:
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        fake_python = bin_dir / "python"
        fake_python.write_text('#!/bin/sh\necho "ran $*"\nexit 3\n', encoding="utf-8")
        fake_python.chmod(0o755)
        for step in _steps_invoking(action_meta, ADEQUACY_MODULE):
            line = _invocation_line(step, ADEQUACY_MODULE)
            # Mirror the shell GitHub Actions uses for composite `run` steps.
            result = subprocess.run(
                ["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", line],
                capture_output=True,
                text=True,
                env={
                    **os.environ,
                    "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                    "GITHUB_REPOSITORY": "acme/widget",
                },
            )
            assert result.returncode == 0, result.stderr
            assert f"ran -m {ADEQUACY_MODULE} --repo acme/widget" in result.stdout
