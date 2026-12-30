"""Structural validation tests for reusable GitHub Actions workflows.

Parses both reusable workflow YAMLs and asserts structural correctness:
on.workflow_call present, required inputs declared, required secrets declared,
jobs structure valid. Structural only, except the populate workflow's
`Create pull request` step, whose script runs against a local bare repository.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import stat
import subprocess
from pathlib import Path
from typing import Any, cast

import yaml

from methodology_framework.build_playbook import substitute
from methodology_framework.flywheel_workflow_refs import load_packaged_release_policy

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = REPO_ROOT / ".github" / "workflows"
TEMPLATE_ROOT = REPO_ROOT / "src" / "methodology_framework" / "templates"
WRAPPER_TEMPLATE_ROOT = TEMPLATE_ROOT / "github_workflows" / "wrappers"
CONSUMER_TEMPLATE_ROOT = TEMPLATE_ROOT / "github_workflows" / "consumer"

# The literal runner-selection expression every Flywheel job's runs-on must
# carry (METH-110, superseding METH-47's single-var form). `vars` resolves from
# the CALLER repo in a reusable workflow; the capability variable wins when set,
# the legacy variable is still honored, and the `||` chain degrades to
# ubuntu-latest when both are unset, so the GitHub-hosted default behavior is
# byte-for-byte unchanged. Tests assert the literal string so a reformat
# (whitespace, quoting, precedence reorder) is caught.
RUNS_ON_EXPRESSION = "${{ vars.RUNNER_DEFAULT || vars.FLYWHEEL_RUNS_ON || 'ubuntu-latest' }}"

# The adopter contract smoke's pinned legs exercise the oldest supported
# contract, so their ref is the release policy's floor rather than a literal
# (METH-54). test_contract_smoke_pin_policy_tie.py is the enforcing assertion;
# these names let the structural tests below follow the floor as it moves.
PINNED_CONTRACT_REF = load_packaged_release_policy().minimum_supported
_PINNED_JOB_SUFFIX = PINNED_CONTRACT_REF.replace(".", "-")
PINNED_SYNC_JOB = f"sync-{_PINNED_JOB_SUFFIX}"
PINNED_POPULATE_JOB = f"populate-acus-{_PINNED_JOB_SUFFIX}"
PINNED_BUILD_REGISTER_JOB = f"build-register-{_PINNED_JOB_SUFFIX}"

# The workflow files carrying the capability-keyed chain: the six reusable
# workflows, the adopter-local version-guard wrapper template, and the two
# consumer templates (METH-110). Every file edited to the chain form is
# cohort-asserted — an edited-but-unasserted runs-on line is unverified.
RUNNER_SELECTION_FILES = (
    WORKFLOWS_DIR / "classify-docs-only.yml",
    WORKFLOWS_DIR / "sync.yml",
    WORKFLOWS_DIR / "build-and-register.yml",
    WORKFLOWS_DIR / "populate-story-acus.yml",
    WORKFLOWS_DIR / "post-exec-notes-gate.yml",
    WORKFLOWS_DIR / "test-folder-pr-check.yml",
    WORKFLOWS_DIR / "story-lint.yml",
    WORKFLOWS_DIR / "retro-draft.yml",
    WRAPPER_TEMPLATE_ROOT / "flywheel-version-guard.yml",
    CONSUMER_TEMPLATE_ROOT / "flywheel-materialize.yml",
    CONSUMER_TEMPLATE_ROOT / "claude-review.yml",
)

# Consumer templates carry `{{TOKEN}}` binding placeholders that PyYAML cannot
# parse, so they are rendered with throwaway bindings before structural
# assertions (the same approach as tests/test_flywheel_skeleton_templates.py).
RENDER_BINDINGS = {
    "PROJECT_KEY": "PROJ",
    "REPO": "my-org/my-repo",
    "PLAYBOOK_ID": "proj-router",
    "REQ_DOC_PATH": "docs/requirements.md",
    "STORY_PATH_PATTERN": "docs/stories/**/*.md",
    "CONFIG_DOC_PATH": ".flywheel/playbook-bindings.yml",
}


def _rendered_text(path: Path) -> str:
    return substitute(path.read_text(encoding="utf-8"), RENDER_BINDINGS)


# The three sync/register/populate wrapper templates that MUST stay unchanged by
# METH-47 (they only call the reusables; release stamping is the release
# process's business, not this story's).
UNCHANGED_WRAPPER_TEMPLATES = (
    "flywheel-sync.yml",
    "flywheel-build-and-register.yml",
    "flywheel-populate-story-acus.yml",
)

# Matches a `gh` CLI invocation at a command position within a step's `run`
# text: at line start, after whitespace, or after a `$(` command substitution.
# Deliberately not anchored to specific subcommands so any new `gh ...` call is
# caught. Tighten this regex (rather than whitelisting) if it ever flags a false
# positive such as a word ending in `gh` at a command position.
GH_INVOCATION_RE = re.compile(r"(^|\s|\$\()gh\s")

# Registry of (workflow filename, step name) pairs known to invoke the gh CLI
# *indirectly* — through a subprocess of an installed CLI rather than a literal
# `gh ...` command in the step's `run` text. The direct-scan guard below cannot
# see these calls (they live inside methodology_framework.writeback), so they
# are enumerated explicitly and asserted to declare GH_TOKEN. This is the exact
# blind spot the GH_TOKEN defect (METH-37) lived in: sync.yml's "Run story sync"
# step spawns `writeback.py`, which shells out to `gh pr list` / `gh pr create`.
STEPS_WITH_INDIRECT_GH = {("sync.yml", "Run story sync")}

# The token expressions that satisfy the gh-auth contract: plain GITHUB_TOKEN, or
# the loop app's installation token with GITHUB_TOKEN as the unconfigured fallback.
GH_TOKEN_EXPRESSIONS = frozenset(
    {"${{ github.token }}", "${{ steps.app-token.outputs.token || github.token }}"}
)
REUSABLES_WITH_PYPI_INSTALL = (
    ("sync.yml", "sync"),
    ("populate-story-acus.yml", "populate-acus"),
    ("build-and-register.yml", "build-and-register"),
    ("post-exec-notes-gate.yml", "post-exec-gate"),
    ("test-folder-pr-check.yml", "test-folder-pr-check"),
    ("test-story-evidence-gate.yml", "test-story-evidence-gate"),
    ("classify-docs-only.yml", "classify-docs-only"),
    ("story-lint.yml", "story-lint"),
    ("jira-close-on-merge.yml", "close"),
    ("writeback-merge.yml", "merge"),
)
REUSABLE_WORKFLOW_NAMES = {workflow_name for workflow_name, _ in REUSABLES_WITH_PYPI_INSTALL}


def _load_workflow(name: str) -> dict[Any, Any]:
    path = WORKFLOWS_DIR / name
    assert path.exists(), f"Workflow file not found: {path}"
    with open(path) as f:
        workflow = yaml.safe_load(f)
    assert isinstance(workflow, dict)
    return workflow


def _install_step(workflow: dict[Any, Any], job_name: str) -> dict[str, Any]:
    steps = cast(list[dict[str, Any]], workflow["jobs"][job_name]["steps"])
    return next(s for s in steps if s.get("name") == "Install FlywheelIC")


def _iter_workflow_steps() -> list[tuple[str, str, dict[str, Any]]]:
    """Yield (workflow_filename, job_name, step) for every step in every workflow YAML."""
    out: list[tuple[str, str, dict[str, Any]]] = []
    for path in sorted(WORKFLOWS_DIR.glob("*.yml")):
        workflow = _load_workflow(path.name)
        jobs = cast(dict[str, Any], workflow.get("jobs") or {})
        for job_name, job in jobs.items():
            for step in cast(list[dict[str, Any]], job.get("steps") or []):
                out.append((path.name, job_name, step))
    return out


def _step_env(step: dict[str, Any]) -> dict[str, Any]:
    return cast(dict[str, Any], step.get("env") or {})


def test_direct_gh_steps_declare_gh_token() -> None:
    """Every step whose `run` text invokes the gh CLI must export GH_TOKEN in its env.

    Direct-scan guard (part 1 of the METH-37 gh-without-token contract). A gh
    subprocess in GitHub Actions has no auth unless GH_TOKEN (or GITHUB_TOKEN)
    is present in the environment — git's persist-credentials header does not
    reach it. Regressions here fail every PR-mode adopter run at PR-create time.
    """
    offenders: list[str] = []
    for workflow_name, job_name, step in _iter_workflow_steps():
        run_text = step.get("run")
        if not isinstance(run_text, str) or not GH_INVOCATION_RE.search(run_text):
            continue
        if "GH_TOKEN" not in _step_env(step):
            offenders.append(f"{workflow_name}:{job_name}:{step.get('name', '<unnamed>')}")
    assert not offenders, (
        "Steps invoke the gh CLI in their run text without declaring GH_TOKEN in env: "
        + ", ".join(offenders)
    )


def test_indirect_gh_steps_declare_gh_token() -> None:
    """Steps that invoke gh indirectly (via an installed CLI subprocess) must export GH_TOKEN.

    Registry guard (part 2 of the METH-37 contract). Part 1's text scan cannot
    see `gh` calls buried inside methodology_framework.writeback, so those steps
    are enumerated in STEPS_WITH_INDIRECT_GH and asserted here.
    """
    for workflow_name, step_name in STEPS_WITH_INDIRECT_GH:
        workflow = _load_workflow(workflow_name)
        steps = [
            step
            for job in cast(dict[str, Any], workflow.get("jobs") or {}).values()
            for step in cast(list[dict[str, Any]], job.get("steps") or [])
        ]
        matches = [s for s in steps if s.get("name") == step_name]
        assert matches, f"{workflow_name}: step '{step_name}' not found"
        for step in matches:
            env = _step_env(step)
            assert env.get("GH_TOKEN") in GH_TOKEN_EXPRESSIONS, (
                f"{workflow_name}:{step_name} invokes gh indirectly but does not export "
                f"GH_TOKEN as one of {GH_TOKEN_EXPRESSIONS}"
            )


def test_all_reusable_workflows_are_classified() -> None:
    discovered = {
        path.name
        for path in WORKFLOWS_DIR.glob("*.yml")
        if "workflow_call" in _load_workflow(path.name).get(True, {})
    }
    assert discovered == REUSABLE_WORKFLOW_NAMES


def test_reusable_workflows_expose_flywheel_version() -> None:
    """Reusable workflows default flywheel_version to empty so callers must pass it explicitly."""
    for workflow_name, _job_name in REUSABLES_WITH_PYPI_INSTALL:
        workflow = _load_workflow(workflow_name)
        inputs = workflow[True]["workflow_call"]["inputs"]
        assert inputs["flywheel_version"]["required"] is False
        assert inputs["flywheel_version"]["default"] == ""


def test_reusable_workflows_pin_flywheelic_install_by_default() -> None:
    for workflow_name, job_name in REUSABLES_WITH_PYPI_INSTALL:
        workflow = _load_workflow(workflow_name)
        inputs = workflow[True]["workflow_call"]["inputs"]
        step = _install_step(workflow, job_name)
        run = step["run"]
        for name in ("install_from_local", "flywheel_version"):
            env_name = name.upper()
            expression = f"${{{{ inputs.{name} }}}}"
            if _step_env(step).get(env_name) == expression:
                run = run.replace(f"${env_name}", expression)
        assert inputs["flywheel_version"]["default"] == ""
        assert 'if [ "${{ inputs.install_from_local }}" = "true" ]' in run
        assert "Framework-internal use" in run
        assert "Adopter/release use" in run
        assert "pip install -e ." in run
        assert "FlywheelIC==${{ inputs.flywheel_version }}" in run
        assert 'pip install "FlywheelIC"' not in run
        assert "pip install FlywheelIC" not in run


def test_reusable_workflows_validate_flywheel_version_before_install() -> None:
    """Fail fast when flywheel_version is empty and install_from_local is false."""
    for workflow_name, job_name in REUSABLES_WITH_PYPI_INSTALL:
        workflow = _load_workflow(workflow_name)
        steps = workflow["jobs"][job_name]["steps"]
        validate_steps = [s for s in steps if s.get("name") == "Validate flywheel_version"]
        assert len(validate_steps) == 1, (
            f"{workflow_name} missing 'Validate flywheel_version' step"
        )
        step = validate_steps[0]
        assert "inputs.install_from_local == false" in step["if"]
        assert "::error::" in step["run"]
        assert "flywheel_version" in step["run"]
        assert "exit 1" in step["run"]


# A job-level `if:` is evaluated with the github, needs, vars and inputs contexts
# only, so a `secrets` reference there is silently false (METH-89,
# DFCT-20260823-claude-review-secrets-guard). Both access forms (dot and
# bracket) in any letter case, since expression context names are
# case-insensitive. Step-level `if:` may read secrets and is not scanned.
JOB_LEVEL_IF_SECRETS_RE = re.compile(r"\bsecrets\s*(?:\.|\[)", re.IGNORECASE)

# Every directory of workflows this repo ships; each is globbed so a workflow
# added later is scanned without a test edit.
SHIPPED_WORKFLOW_DIRS = (WORKFLOWS_DIR, CONSUMER_TEMPLATE_ROOT, WRAPPER_TEMPLATE_ROOT)


def _job_level_ifs(text: str) -> list[tuple[str, str]]:
    """Return (job_name, if_expression) for every job-level `if:` in a workflow."""
    workflow = yaml.safe_load(text)
    assert isinstance(workflow, dict)
    jobs = cast(dict[str, Any], workflow.get("jobs") or {})
    return [(job_name, str(job["if"])) for job_name, job in jobs.items() if "if" in job]


def _job_level_if_secret_refs(text: str) -> list[tuple[str, str]]:
    """Return (job_name, if_expression) for every job-level `if:` reading `secrets`."""
    return [
        (job_name, expression)
        for job_name, expression in _job_level_ifs(text)
        if JOB_LEVEL_IF_SECRETS_RE.search(expression) is not None
    ]


def test_job_level_if_secret_refs_negative_control() -> None:
    three_forms = """\
on: push
jobs:
  dot:
    runs-on: ubuntu-latest
    if: ${{ secrets.X != '' }}
    steps:
      - run: "true"
  bracket:
    runs-on: ubuntu-latest
    if: ${{ secrets['X'] != '' }}
    steps:
      - run: "true"
  upper:
    runs-on: ubuntu-latest
    if: ${{ SECRETS.X != '' }}
    steps:
      - run: "true"
"""
    hits = _job_level_if_secret_refs(three_forms)
    assert len(hits) == 3
    assert [job_name for job_name, _ in hits] == ["dot", "bracket", "upper"]

    step_level_only = """\
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    if: ${{ vars.ENABLED == 'true' }}
    steps:
      - run: "true"
        if: ${{ secrets.X != '' }}
"""
    assert _job_level_if_secret_refs(step_level_only) == []


def test_no_job_level_if_reads_the_secrets_context() -> None:
    offenders: list[str] = []
    scanned_ifs = 0
    for directory in SHIPPED_WORKFLOW_DIRS:
        paths = sorted(directory.glob("*.yml"))
        assert paths, f"no workflows found under {directory.relative_to(REPO_ROOT)}"
        for path in paths:
            text = _rendered_text(path)
            scanned_ifs += len(_job_level_ifs(text))
            offenders.extend(
                f"{path.relative_to(REPO_ROOT)}:{job_name} if: {expression}"
                for job_name, expression in _job_level_if_secret_refs(text)
            )
    assert scanned_ifs > 0, "no job-level if: was scanned; the glob is vacuous"
    assert not offenders, (
        "job-level if: cannot read the secrets context (it is silently false); "
        "gate on a vars on-switch instead:\n" + "\n".join(offenders)
    )


class TestSyncWorkflow:
    """Structural tests for sync.yml reusable workflow."""

    def setup_method(self) -> None:
        self.wf = _load_workflow("sync.yml")

    def test_workflow_call_trigger(self) -> None:
        assert "workflow_call" in self.wf[True], "sync.yml must declare on.workflow_call"

    def test_required_inputs(self) -> None:
        inputs = self.wf[True]["workflow_call"]["inputs"]
        required_inputs = ["project_key"]
        for inp in required_inputs:
            assert inp in inputs, f"Missing required input: {inp}"
            assert inputs[inp]["required"] is True, f"Input {inp} must be required"

    def test_optional_inputs(self) -> None:
        inputs = self.wf[True]["workflow_call"]["inputs"]
        optional_inputs = [
            "stories_dir",
            "phase_regex",
            "repo_url",
            "mode",
            "jira_cloud_id",
            "jira_base_url",
            "dedupe_strict",
        ]
        for inp in optional_inputs:
            assert inp in inputs, f"Missing optional input: {inp}"
            assert inputs[inp]["required"] is False, f"Input {inp} should be optional"

    def test_dedupe_strict_defaults_to_warn_only_and_reaches_the_cli(self) -> None:
        """METH-114: strict mode is opt-in, and the flag must survive the chain."""
        inputs = self.wf[True]["workflow_call"]["inputs"]
        assert inputs["dedupe_strict"]["type"] == "boolean"
        assert inputs["dedupe_strict"]["default"] is False
        run_step = next(
            s for s in self.wf["jobs"]["sync"]["steps"] if s.get("name") == "Run story sync"
        )
        assert run_step["env"]["DEDUPE_STRICT"] == "${{ inputs.dedupe_strict }}"
        assert "--dedupe-strict" in run_step["run"]

    def test_mode_default(self) -> None:
        inputs = self.wf[True]["workflow_call"]["inputs"]
        assert inputs["mode"]["default"] == "since-ref", "Default mode must be since-ref, not all"

    def test_retired_jira_auth_inputs_are_gone(self) -> None:
        """METH-61: OAuth client credentials are the only Jira auth path."""
        inputs = self.wf[True]["workflow_call"]["inputs"]
        assert "jira_auth_mode" not in inputs
        assert inputs["jira_cloud_id"]["required"] is False

    def test_retired_jira_secrets_are_gone(self) -> None:
        secrets = self.wf[True]["workflow_call"]["secrets"]
        assert "JIRA_API_TOKEN" not in secrets
        assert "JIRA_OAUTH_ACCESS_TOKEN" not in secrets

    def test_jira_oauth_secrets(self) -> None:
        secrets = self.wf[True]["workflow_call"]["secrets"]
        assert {name for name in secrets if name.startswith("JIRA_")} == {
            "JIRA_OAUTH_CLIENT_ID",
            "JIRA_OAUTH_CLIENT_SECRET",
        }
        for secret_name in secrets:
            assert secrets[secret_name]["required"] is False

    def test_jobs_structure(self) -> None:
        assert "jobs" in self.wf
        assert "sync" in self.wf["jobs"]
        job = self.wf["jobs"]["sync"]
        assert "runs-on" in job
        assert "steps" in job
        assert len(job["steps"]) > 0

    def test_run_step_fails_fast_on_missing_oauth_credentials(self) -> None:
        steps = self.wf["jobs"]["sync"]["steps"]
        run_step = next(s for s in steps if s.get("name") == "Run story sync")
        run = run_step["run"]
        assert '[ -z "$JIRA_OAUTH_CLIENT_ID" ] || [ -z "$JIRA_OAUTH_CLIENT_SECRET" ]' in run
        assert "JIRA_OAUTH_CLIENT_ID and JIRA_OAUTH_CLIENT_SECRET" in run
        assert "$JIRA_AUTH_MODE" not in run
        assert 'echo "$JIRA_OAUTH_CLIENT_SECRET"' not in run
        assert "JIRA_API_TOKEN" not in run

    def test_since_ref_window_is_the_pushed_range(self) -> None:
        """METH-91 regression: the since-ref window is the push range, not HEAD~1.

        Root cause of control-tower run 32728013014 (green, story silently
        unsynced): the push carried three commits, the second of which added
        ``rollback-policy-vocabulary-set-rename.md``, and the tip commit touched
        no story files. The caller's ``docs/stories/**`` path filter fired on the
        middle commit, but a ``HEAD~1`` window only diffed the tip — so the run
        found nothing to sync and exited 0. The window must therefore be seeded
        from ``github.event.before``.
        """
        steps = self.wf["jobs"]["sync"]["steps"]
        run_step = next(s for s in steps if s.get("name") == "Run story sync")
        assert run_step["env"]["PUSH_BEFORE"] == "${{ github.event.before }}"
        run = run_step["run"]
        invocation = next(
            line
            for line in run.splitlines()
            if "sync_stories_to_jira" in line and "--since-ref" in line
        )
        assert "--since-ref HEAD~1" not in invocation, (
            "The since-ref window must not be hardcoded to the tip commit — a story "
            "added mid-push is diffed away (control-tower run 32728013014)."
        )
        assert '--since-ref "$since_ref"' in invocation
        assert 'since_ref="$PUSH_BEFORE"' in run

    def test_since_ref_window_falls_back_when_push_range_unusable(self) -> None:
        """An absent, all-zeros, or unreachable ``before`` degrades to HEAD~1.

        ``github.event.before`` is empty on non-push events, all-zeros on a
        branch's first push, and gone from the object store after a force-push.
        None of those may break the sync, so each falls back to the previous
        behavior rather than passing an invalid ref to git.
        """
        steps = self.wf["jobs"]["sync"]["steps"]
        run = next(s for s in steps if s.get("name") == "Run story sync")["run"]
        assert 'since_ref="HEAD~1"' in run
        assert '[ -n "$PUSH_BEFORE" ]' in run
        assert '"$PUSH_BEFORE" != "0000000000000000000000000000000000000000"' in run
        assert 'git cat-file -e "${PUSH_BEFORE}^{commit}"' in run

    def test_run_story_sync_step_exports_gh_token(self) -> None:
        """The sync step spawns writeback.py, which shells out to gh (METH-37).

        Without GH_TOKEN in this step's env the gh subprocesses have no auth and
        PR-mode writeback fails at `gh pr list` / `gh pr create` on every
        adopter run, even though the branch push succeeds.
        """
        steps = self.wf["jobs"]["sync"]["steps"]
        run_step = next(s for s in steps if s.get("name") == "Run story sync")
        assert run_step["env"]["GH_TOKEN"] in GH_TOKEN_EXPRESSIONS


class TestAdopterContractSmokeWorkflow:
    """Structural tests for the scheduled + manual adopter/intern contract smoke caller."""

    def setup_method(self) -> None:
        self.wf = _load_workflow("adopter-contract-smoke.yml")

    def _jobs(self) -> dict[str, dict[str, Any]]:
        return cast(dict[str, dict[str, Any]], self.wf["jobs"])

    def _sync_jobs(self) -> dict[str, dict[str, Any]]:
        return {name: job for name, job in self._jobs().items() if name.startswith("sync-")}

    def test_dispatch_and_schedule_triggers_only(self) -> None:
        triggers = self.wf[True]
        assert "workflow_dispatch" in triggers
        assert "schedule" in triggers
        assert "push" not in triggers
        assert "pull_request" not in triggers

    def test_weekly_monday_schedule(self) -> None:
        """METH-78: drift surfaces on a clock, weekly before the US working day."""
        assert self.wf[True]["schedule"] == [{"cron": "0 10 * * 1"}]

    def test_dispatch_path_is_not_conditioned(self) -> None:
        """The cron must not narrow the dispatch path: no paths filters, same inputs."""
        dispatch = self.wf[True]["workflow_dispatch"]
        assert set(dispatch) == {"inputs"}
        assert list(dispatch["inputs"]) == [
            "flywheel_ref",
            "project_key",
            "mode",
            "run_populate_acus_smoke",
            "populate_story_path_pattern",
            "run_build_register_smoke",
        ]

    def test_concurrency_group_serializes_dispatch_against_cron(self) -> None:
        assert self.wf["concurrency"] == {
            "group": "adopter-contract-smoke",
            "cancel-in-progress": False,
        }

    def test_resolved_inputs_default_to_the_dispatch_defaults(self) -> None:
        """Schedule events carry no inputs, so each output repeats its dispatch default.

        Job outputs rather than workflow-level `env` because job-level `if:`
        expressions cannot read `env`. A scheduled run therefore resolves to the
        default manual `main` dispatch: the @main legs plus the pinned legs, with
        both opt-in legs off.
        """
        job = self._jobs()["resolve-inputs"]
        assert job["runs-on"] == RUNS_ON_EXPRESSION
        inputs = self.wf[True]["workflow_dispatch"]["inputs"]
        assert job["outputs"] == {
            "flywheel_ref": "${{ inputs.flywheel_ref || 'main' }}",
            "project_key": "${{ inputs.project_key || 'METH' }}",
            "mode": "${{ inputs.mode || 'since-ref' }}",
            "run_populate_acus_smoke": "${{ inputs.run_populate_acus_smoke || 'false' }}",
            "populate_story_path_pattern": (
                "${{ inputs.populate_story_path_pattern || "
                f"'{inputs['populate_story_path_pattern']['default']}' }}}}"
            ),
            "run_build_register_smoke": "${{ inputs.run_build_register_smoke || 'false' }}",
        }
        for name, output in cast(dict[str, str], job["outputs"]).items():
            assert f"|| '{inputs[name]['default']}'" in output, (
                f"resolve-inputs.{name} must fall back to its dispatch default"
            )

    def test_every_leg_reads_the_resolved_inputs(self) -> None:
        for name, job in self._jobs().items():
            if name in ("resolve-inputs", "report-scheduled-failure"):
                continue
            assert job["needs"] == "resolve-inputs", f"{name} must depend on resolve-inputs"
            assert "${{ inputs." not in str(job), (
                f"{name} must read needs.resolve-inputs.outputs.*, not inputs.* directly"
            )

    def test_scheduled_failure_opens_or_comments_on_a_tracking_issue(self) -> None:
        """A red cron lands on the repo's operational surface; green runs touch nothing."""
        job = self._jobs()["report-scheduled-failure"]
        assert job["if"] == "${{ failure() && github.event_name == 'schedule' }}"
        assert job["permissions"] == {"issues": "write"}
        assert set(cast(list[str], job["needs"])) == set(self._jobs()) - {
            "report-scheduled-failure"
        }
        step = cast(list[dict[str, Any]], job["steps"])[0]
        assert step["env"]["GH_TOKEN"] == "${{ github.token }}"
        assert step["env"]["RUN_URL"] == (
            "${{ github.server_url }}/${{ github.repository }}/actions/runs/${{ github.run_id }}"
        )
        assert "gh issue comment" in step["run"]
        assert "gh issue create" in step["run"]
        assert "${RUN_URL}" in step["run"]

    def test_no_other_job_carries_issue_write_permission(self) -> None:
        """`issues: write` is granted at the reporting job only, never workflow-wide."""
        assert "permissions" not in self.wf
        for name, job in self._jobs().items():
            if name == "report-scheduled-failure":
                continue
            assert "issues" not in cast(dict[str, str], job.get("permissions") or {})

    def test_header_documents_cadence_ref_policy_and_cron_suspension(self) -> None:
        text = (WORKFLOWS_DIR / "adopter-contract-smoke.yml").read_text(encoding="utf-8")
        header = text.split("\non:", 1)[0]
        assert "Monday" in header and "10:00 UTC" in header
        assert "60 days" in header
        assert "tracking issue" in header

    def test_operator_inputs_select_reusable_ref_and_sync_mode(self) -> None:
        inputs = self.wf[True]["workflow_dispatch"]["inputs"]
        assert inputs["flywheel_ref"]["required"] is True
        assert inputs["flywheel_ref"]["default"] == "main"
        assert inputs["flywheel_ref"]["type"] == "choice"
        assert inputs["flywheel_ref"]["options"] == ["main", PINNED_CONTRACT_REF]
        assert inputs["project_key"]["required"] is True
        assert inputs["project_key"]["default"] == "METH"
        assert inputs["mode"]["required"] is True
        assert inputs["mode"]["default"] == "since-ref"
        assert inputs["mode"]["type"] == "choice"
        assert inputs["mode"]["options"] == ["since-ref", "all"]
        assert inputs["run_populate_acus_smoke"]["default"] == "false"
        assert inputs["run_populate_acus_smoke"]["options"] == ["false", "true"]
        assert inputs["populate_story_path_pattern"]["default"] == (
            "docs/adopter-contract-smoke/no-stories/**/*.md"
        )
        assert inputs["run_build_register_smoke"]["default"] == "false"
        assert inputs["run_build_register_smoke"]["options"] == ["false", "true"]

    def test_uses_literal_reusable_workflow_refs(self) -> None:
        jobs = self._jobs()
        expected_uses = {
            "sync-main": "invoice-cloud/Flywheel/.github/workflows/sync.yml@main",
            PINNED_SYNC_JOB: (
                f"invoice-cloud/Flywheel/.github/workflows/sync.yml@{PINNED_CONTRACT_REF}"
            ),
            "populate-acus-main": (
                "invoice-cloud/Flywheel/.github/workflows/populate-story-acus.yml@main"
            ),
            PINNED_POPULATE_JOB: (
                "invoice-cloud/Flywheel/.github/workflows/populate-story-acus.yml"
                f"@{PINNED_CONTRACT_REF}"
            ),
            "build-register-main": (
                "invoice-cloud/Flywheel/.github/workflows/build-and-register.yml@main"
            ),
            PINNED_BUILD_REGISTER_JOB: (
                "invoice-cloud/Flywheel/.github/workflows/build-and-register.yml"
                f"@{PINNED_CONTRACT_REF}"
            ),
        }
        for job_name, uses in expected_uses.items():
            assert jobs[job_name]["uses"] == uses
        resolved_ref = "needs.resolve-inputs.outputs.flywheel_ref"
        assert jobs["sync-main"]["if"] == f"${{{{ {resolved_ref} == 'main' }}}}"
        assert (
            jobs[PINNED_SYNC_JOB]["if"] == f"${{{{ {resolved_ref} == '{PINNED_CONTRACT_REF}' }}}}"
        )
        assert jobs["populate-acus-main"]["if"] == (
            f"${{{{ {resolved_ref} == 'main' && "
            "needs.resolve-inputs.outputs.run_populate_acus_smoke == 'true' }}"
        )
        assert jobs["build-register-main"]["if"] == (
            f"${{{{ {resolved_ref} == 'main' && "
            "needs.resolve-inputs.outputs.run_build_register_smoke == 'true' }}"
        )

    def test_pinned_legs_call_as_adopter_contract(self) -> None:
        """Pinned legs mirror the adopter call shape: PyPI install at the floor."""
        for job_name in (PINNED_SYNC_JOB, PINNED_POPULATE_JOB, PINNED_BUILD_REGISTER_JOB):
            job = self._jobs()[job_name]
            assert job["with"]["install_from_local"] is False
            assert "run" not in job
            assert "steps" not in job

    def test_main_legs_dogfood_head_via_local_install(self) -> None:
        """The @main legs pair main's reusables with main's package (#109).

        install_from_local: false without flywheel_version fails the reusables'
        fail-fast validation (observed on dispatch, 2026-07-28), and a PyPI pin
        here would go stale every release while pairing main's workflows with
        an older package — so the main legs install from the checkout instead.
        """
        for job_name in ("sync-main", "populate-acus-main", "build-register-main"):
            job = self._jobs()[job_name]
            assert job["with"]["install_from_local"] is True
            assert "flywheel_version" not in job["with"]
            assert "run" not in job
            assert "steps" not in job

    def test_pinned_legs_pass_the_pypi_version_matching_their_ref(self) -> None:
        """The pinned contract requires flywheel_version when installing from PyPI.

        The reusables fail fast when `install_from_local: false` is passed
        without `flywheel_version`, so a pinned leg that omits it is not a valid
        call. The `@main` legs are excluded: they dogfood HEAD via
        `install_from_local: true` and pass no version at all.
        """
        for job_name in (PINNED_SYNC_JOB, PINNED_POPULATE_JOB, PINNED_BUILD_REGISTER_JOB):
            with_inputs = self._jobs()[job_name]["with"]
            assert with_inputs["flywheel_version"] == PINNED_CONTRACT_REF.removeprefix("v")

    def test_forwards_adopter_jira_config(self) -> None:
        """Every sync leg calls the single OAuth path (METH-61, floor >= v0.11.0).

        The per-leg split this test used to carry existed only while the floor
        sat below the METH-61 contract break; with the pinned leg at the current
        floor both legs assert the same shape.
        """
        for job in self._sync_jobs().values():
            with_inputs = job["with"]
            assert with_inputs["project_key"] == "${{ needs.resolve-inputs.outputs.project_key }}"
            assert with_inputs["mode"] == "${{ needs.resolve-inputs.outputs.mode }}"
            assert with_inputs["jira_base_url"] == "${{ vars.JIRA_BASE_URL }}"
            assert with_inputs["jira_cloud_id"] == "${{ vars.JIRA_CLOUD_ID }}"
            assert "jira_auth_mode" not in with_inputs
            assert "jira_user_email" not in with_inputs
            assert job["secrets"]["JIRA_OAUTH_CLIENT_ID"] == "${{ secrets.JIRA_OAUTH_CLIENT_ID }}"
            assert (
                job["secrets"]["JIRA_OAUTH_CLIENT_SECRET"]
                == "${{ secrets.JIRA_OAUTH_CLIENT_SECRET }}"
            )
            assert "JIRA_API_TOKEN" not in job["secrets"]
            assert "JIRA_OAUTH_ACCESS_TOKEN" not in job["secrets"]
            assert "INTERN" not in str(job["secrets"])

    def test_permissions_mirror_adopter_repos(self) -> None:
        # Must match both what the adopter wrapper template grants and what
        # sync.yml requests at the workflow level — a caller job granting less
        # than the called workflow requests fails GitHub's parse-time
        # validation ("Invalid workflow file", observed 2026-07-28 when the
        # legs still granted pull-requests: read).
        for job in self._sync_jobs().values():
            assert job["permissions"] == {
                "contents": "write",
                "pull-requests": "write",
            }

    def test_populate_smoke_uses_safe_no_match_default(self) -> None:
        for job_name in ("populate-acus-main", PINNED_POPULATE_JOB):
            job = self._jobs()[job_name]
            assert job["with"]["story-path-pattern"] == (
                "${{ needs.resolve-inputs.outputs.populate_story_path_pattern }}"
            )
            assert job["with"]["pr-labels"] == ""
            assert job["with"]["devin-org-id"] == "${{ vars.DEVIN_ORG_ID }}"
            # METH-61 retired the legacy token; no leg forwards it once the
            # floor is at or past that contract break.
            assert "DEVIN_API_TOKEN" not in job["secrets"]

    def test_populate_smoke_passes_enterprise_acu_token(self) -> None:
        for job_name in ("populate-acus-main", PINNED_POPULATE_JOB):
            job = self._jobs()[job_name]
            assert (
                job["secrets"]["DEVIN_ENTERPRISE_ACU_TOKEN"]
                == "${{ secrets.DEVIN_ENTERPRISE_ACU_TOKEN }}"
            )

    def test_build_register_smoke_is_explicitly_guarded(self) -> None:
        for job_name in ("build-register-main", PINNED_BUILD_REGISTER_JOB):
            job = self._jobs()[job_name]
            assert "run_build_register_smoke == 'true'" in job["if"]
            assert (
                job["with"]["playbook_body_path"]
                == "src/methodology_framework/playbooks/router-base.body.md"
            )
            assert (
                job["with"]["bindings_path"]
                == "src/methodology_framework/playbooks/bindings/greet.yaml"
            )
            assert (
                job["secrets"]["DEVIN_ENTERPRISE_API_TOKEN"]
                == "${{ secrets.DEVIN_ENTERPRISE_API_TOKEN }}"
            )
            # METH-61: registration is enterprise-only, so no leg carries the
            # retired org-scope wiring or the legacy token.
            assert "DEVIN_API_TOKEN" not in job["secrets"]
            assert "devin-playbook-scope" not in job["with"]
            assert "devin-org-id" not in job["with"]


class TestSyncStoriesCallerWorkflow:
    """Structural tests for the framework-owned story sync caller workflow."""

    def setup_method(self) -> None:
        self.wf = _load_workflow("sync-stories.yml")

    def test_flywheel_owned_caller_uses_oauth(self) -> None:
        job = self.wf["jobs"]["sync"]
        with_inputs = job["with"]
        assert "jira_auth_mode" not in with_inputs
        assert with_inputs["jira_cloud_id"] == "${{ vars.JIRA_CLOUD_ID }}"
        assert job["secrets"]["JIRA_OAUTH_CLIENT_ID"] == "${{ secrets.JIRA_OAUTH_CLIENT_ID }}"
        assert (
            job["secrets"]["JIRA_OAUTH_CLIENT_SECRET"] == "${{ secrets.JIRA_OAUTH_CLIENT_SECRET }}"
        )
        assert "JIRA_API_TOKEN" not in job["secrets"]

    def test_dedupe_strict_is_dispatch_only_and_reaches_the_reusable_workflow(self) -> None:
        """METH-114: this caller exists so the framework can run strict on itself.

        A push-triggered run has no ``inputs``, so the expression must fall back to
        false rather than evaluate an absent input.
        """
        dispatch_input = self.wf[True]["workflow_dispatch"]["inputs"]["dedupe_strict"]
        assert dispatch_input["type"] == "boolean"
        assert dispatch_input["required"] is False
        assert dispatch_input["default"] is False
        passed = self.wf["jobs"]["sync"]["with"]["dedupe_strict"]
        assert "github.event_name == 'workflow_dispatch'" in passed
        assert "inputs.dedupe_strict" in passed
        assert passed.rstrip().endswith("|| false }}")

    def test_daily_schedule_gives_the_stall_detector_a_clock(self) -> None:
        """METH-115: a stalled repo emits no pushes, so the push trigger never fires."""
        assert self.wf[True]["schedule"] == [{"cron": "0 9 * * *"}]

    def test_scheduled_runs_sweep_everything(self) -> None:
        """A schedule event carries no inputs and no push range, so mode=all."""
        mode = self.wf["jobs"]["sync"]["with"]["mode"]
        assert "github.event_name == 'schedule' && 'all'" in mode
        assert mode.rstrip().endswith("|| 'since-ref' }}")

    def test_per_repo_concurrency_queues_instead_of_canceling(self) -> None:
        """METH-115: the added trigger must not let two sync runs overlap.

        Workflow level on the caller, so the group covers the reusable workflow
        this run calls too. Never cancel: a run killed mid-create is worse than a
        queued one.
        """
        assert self.wf["concurrency"] == {
            "group": "flywheel-sync-${{ github.repository }}",
            "cancel-in-progress": False,
        }


class TestBuildAndRegisterWorkflow:
    """Structural tests for build-and-register.yml reusable workflow."""

    def setup_method(self) -> None:
        self.wf = _load_workflow("build-and-register.yml")

    def test_workflow_call_trigger(self) -> None:
        assert "workflow_call" in self.wf[True], (
            "build-and-register.yml must declare on.workflow_call"
        )

    def test_workflow_dispatch_trigger_for_direct_runs(self) -> None:
        dispatch = self.wf[True]["workflow_dispatch"]
        inputs = dispatch["inputs"]
        assert inputs["playbook_body_path"]["default"] == (
            "src/methodology_framework/playbooks/router-base.body.md"
        )
        assert inputs["bindings_path"]["default"] == (
            "src/methodology_framework/playbooks/bindings/greet.yaml"
        )
        assert inputs["install_from_local"]["default"] is True
        assert "devin-playbook-scope" not in inputs

    def test_required_inputs(self) -> None:
        inputs = self.wf[True]["workflow_call"]["inputs"]
        required_inputs = ["playbook_body_path", "bindings_path"]
        for inp in required_inputs:
            assert inp in inputs, f"Missing required input: {inp}"
            assert inputs[inp]["required"] is True, f"Input {inp} must be required"

    def test_retired_scope_inputs_are_gone(self) -> None:
        """METH-61: enterprise-only registration has no scope or org-id inputs."""
        inputs = self.wf[True]["workflow_call"]["inputs"]
        assert "devin-playbook-scope" not in inputs
        assert "devin-org-id" not in inputs
        assert inputs["devin-api-root"]["required"] is False
        assert inputs["devin-api-root"]["default"] == ""

    def test_retired_devin_api_token_secret_is_gone(self) -> None:
        secrets = self.wf[True]["workflow_call"]["secrets"]
        assert set(secrets) == {"DEVIN_ENTERPRISE_API_TOKEN"}

    def test_devin_enterprise_api_token_secret(self) -> None:
        secrets = self.wf[True]["workflow_call"]["secrets"]
        assert "DEVIN_ENTERPRISE_API_TOKEN" in secrets
        assert secrets["DEVIN_ENTERPRISE_API_TOKEN"]["required"] is False

    def test_register_step_requires_enterprise_secret(self) -> None:
        steps = self.wf["jobs"]["build-and-register"]["steps"]
        register_step = next(s for s in steps if s.get("name") == "Register playbook with Devin")
        env = register_step["env"]
        assert "DEVIN_PLAYBOOK_SCOPE" not in env
        assert "DEVIN_API_TOKEN" not in env
        assert env["DEVIN_ENTERPRISE_API_TOKEN"] == "${{ secrets.DEVIN_ENTERPRISE_API_TOKEN }}"
        assert env["DEVIN_API_ROOT"] == "${{ inputs.devin-api-root }}"
        assert "--scope enterprise" in register_step["run"]
        assert "DEVIN_ENTERPRISE_API_TOKEN secret is not set" in register_step["run"]

    def test_enterprise_auth_smoke_step_present(self) -> None:
        steps = self.wf["jobs"]["build-and-register"]["steps"]
        smoke_step = next(s for s in steps if s.get("name") == "Smoke-check Devin enterprise auth")
        assert "if" not in smoke_step
        assert (
            smoke_step["env"]["DEVIN_ENTERPRISE_API_TOKEN"]
            == "${{ secrets.DEVIN_ENTERPRISE_API_TOKEN }}"
        )
        assert smoke_step["env"]["DEVIN_API_ROOT"] == "${{ inputs.devin-api-root }}"
        assert "--auth-smoke" in smoke_step["run"]
        assert "--scope enterprise" in smoke_step["run"]

    def test_jobs_structure(self) -> None:
        assert "jobs" in self.wf
        assert "build-and-register" in self.wf["jobs"]
        job = self.wf["jobs"]["build-and-register"]
        assert "runs-on" in job
        assert "steps" in job
        assert len(job["steps"]) > 0


class TestBuildAndRegisterPlaybooksWorkflow:
    """Structural tests for the framework-owned playbook registration caller."""

    def setup_method(self) -> None:
        self.wf = _load_workflow("build-and-register-playbooks.yml")

    def test_caller_forwards_no_retired_scope_inputs(self) -> None:
        job = self.wf["jobs"]["build-and-register"]
        assert "devin-playbook-scope" not in job["with"]
        assert "devin-org-id" not in job["with"]

    def test_caller_passes_devin_api_root_variable(self) -> None:
        job = self.wf["jobs"]["build-and-register"]
        assert job["with"]["devin-api-root"] == "${{ vars.DEVIN_API_ROOT }}"

    def test_caller_wires_enterprise_secret(self) -> None:
        job = self.wf["jobs"]["build-and-register"]
        assert "DEVIN_API_TOKEN" not in job["secrets"]
        assert (
            job["secrets"]["DEVIN_ENTERPRISE_API_TOKEN"]
            == "${{ secrets.DEVIN_ENTERPRISE_API_TOKEN }}"
        )


# Runtime harness for the populate workflow's `Create pull request` step
# (METH-218). The step's script runs against a local bare repository standing in
# for `origin`, so no test touches a shared remote. A `gh` stub records every
# call; a `git` shim moves the remote rolling branch just before chosen pushes,
# producing genuine `--force-with-lease` rejections.
_ROLLING_BRANCH = "automated/populate-acus"
_ROLLING_REF = f"refs/heads/{_ROLLING_BRANCH}"

_GH_STUB = """#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$HARNESS_DIR/gh.log"
"""

_GIT_SHIM = """#!/usr/bin/env bash
if [ "$1" = "push" ]; then
  n=$(cat "$HARNESS_DIR/pushes" 2>/dev/null || echo 0)
  n=$((n + 1))
  echo "$n" > "$HARNESS_DIR/pushes"
  if [ "$n" -le "$MOVE_BEFORE_PUSHES" ]; then
    tree=$("$REAL_GIT" --git-dir="$REMOTE" rev-parse 'refs/heads/main^{tree}')
    moved=$("$REAL_GIT" --git-dir="$REMOTE" commit-tree "$tree" -p refs/heads/main -m "moved $n")
    "$REAL_GIT" --git-dir="$REMOTE" update-ref "$ROLLING_REF" "$moved"
  fi
fi
exec "$REAL_GIT" "$@"
"""


def _git(*args: str, cwd: Path | None = None) -> str:
    result = subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True, env=_GIT_ENV
    )
    return result.stdout.strip()


_GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "harness",
    "GIT_AUTHOR_EMAIL": "harness@example.invalid",
    "GIT_COMMITTER_NAME": "harness",
    "GIT_COMMITTER_EMAIL": "harness@example.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
}


def _remote_rolling_sha(remote: Path) -> str:
    out = _git("--git-dir", str(remote), "for-each-ref", "--format=%(objectname)", _ROLLING_REF)
    return out


def _run_create_pr_step(
    tmp_path: Path,
    *,
    branch_on_remote: bool,
    delete_after_checkout: bool = False,
    move_before_pushes: int = 0,
) -> tuple[subprocess.CompletedProcess[str], Path, Path]:
    """Run the step's script; return (result, bare remote, harness dir)."""
    remote = tmp_path / "remote.git"
    seed = tmp_path / "seed"
    work = tmp_path / "work"
    harness = tmp_path / "harness"
    bin_dir = harness / "bin"
    bin_dir.mkdir(parents=True)

    _git("init", "--bare", "-b", "main", str(remote))
    _git("init", "-b", "main", str(seed))
    (seed / "story.md").write_text("agent_acus: pending\n", encoding="utf-8")
    _git("add", "-A", cwd=seed)
    _git("commit", "-m", "seed", cwd=seed)
    _git("remote", "add", "origin", str(remote), cwd=seed)
    _git("push", "origin", "main", cwd=seed)
    if branch_on_remote:
        (seed / "old.md").write_text("superseded cut\n", encoding="utf-8")
        _git("checkout", "-b", _ROLLING_BRANCH, cwd=seed)
        _git("add", "-A", cwd=seed)
        _git("commit", "-m", "previous run", cwd=seed)
        _git("push", "origin", _ROLLING_BRANCH, cwd=seed)

    # checkout@v7 with fetch-depth: 0 — the default branch plus every remote ref.
    _git("clone", "-b", "main", str(remote), str(work))
    if delete_after_checkout:
        _git("--git-dir", str(remote), "update-ref", "-d", _ROLLING_REF)
    # The populator's change, left in the working tree for the step to commit.
    (work / "story.md").write_text("agent_acus: 3.5\n", encoding="utf-8")

    real_git = shutil.which("git")
    assert real_git is not None, "git is required for the workflow runtime tests"
    (bin_dir / "gh").write_text(_GH_STUB, encoding="utf-8")
    (bin_dir / "git").write_text(_GIT_SHIM, encoding="utf-8")
    for tool in ("gh", "git"):
        (bin_dir / tool).chmod(stat.S_IRWXU)

    step = next(
        s
        for s in _load_workflow("populate-story-acus.yml")["jobs"]["populate-acus"]["steps"]
        if s.get("name") == "Create pull request"
    )
    script = (
        step["run"]
        .replace("${{ steps.populate.outputs.count }}", "1")
        .replace("${{ inputs.pr-labels }}", "methodology,automated")
        .replace("${{ inputs.default-branch }}", "main")
    )
    assert "${{" not in script, "unrendered expression left in the step script"
    script_path = harness / "step.sh"
    script_path.write_text(script, encoding="utf-8")

    env = {
        **_GIT_ENV,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "HARNESS_DIR": str(harness),
        "REAL_GIT": real_git,
        "REMOTE": str(remote),
        "ROLLING_REF": _ROLLING_REF,
        "MOVE_BEFORE_PUSHES": str(move_before_pushes),
        "GH_TOKEN": "harness-token",
        "GIT_IDENTITY_NAME": "flywheel-loop[bot]",
        "GIT_IDENTITY_EMAIL": "flywheel-loop[bot]@users.noreply.github.com",
    }
    # GitHub's default `run` shell for a step without `shell:`.
    result = subprocess.run(
        ["bash", "-e", str(script_path)],
        cwd=work,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    return result, remote, harness


def _gh_calls(harness: Path) -> list[str]:
    log = harness / "gh.log"
    return log.read_text(encoding="utf-8").splitlines() if log.exists() else []


class TestPopulateStoryAcusWorkflow:
    """Structural tests for populate-story-acus.yml reusable workflow."""

    def setup_method(self) -> None:
        self.wf = _load_workflow("populate-story-acus.yml")

    def test_workflow_call_trigger(self) -> None:
        assert "workflow_call" in self.wf[True], (
            "populate-story-acus.yml must declare on.workflow_call"
        )

    def test_required_inputs(self) -> None:
        inputs = self.wf[True]["workflow_call"]["inputs"]
        assert inputs["devin-org-id"]["required"] is True, (
            "devin-org-id must be required (per § 4.10.1 — the v3 API path is "
            "org-scoped and the script fails fast without it)"
        )

    def test_devin_api_root_input_is_optional(self) -> None:
        inputs = self.wf[True]["workflow_call"]["inputs"]
        assert inputs["devin-api-root"]["required"] is False
        assert inputs["devin-api-root"]["default"] == "https://api.devin.ai"

    def test_devin_session_api_root_input_is_optional(self) -> None:
        inputs = self.wf[True]["workflow_call"]["inputs"]
        assert inputs["devin-session-api-root"]["required"] is False
        assert inputs["devin-session-api-root"]["default"] == ""

    def test_pr_labels_input_is_optional(self) -> None:
        """pr-labels MUST be optional so adopters can opt out by passing ''."""
        inputs = self.wf[True]["workflow_call"]["inputs"]
        assert "pr-labels" in inputs
        assert inputs["pr-labels"]["required"] is False
        # Default is the framework's standard label pair; adopters override
        # by passing pr-labels: "" or their own list.
        assert "default" in inputs["pr-labels"]

    def test_devin_enterprise_acu_token_secret_preferred(self) -> None:
        secrets = self.wf[True]["workflow_call"]["secrets"]
        assert "DEVIN_ENTERPRISE_ACU_TOKEN" in secrets
        assert secrets["DEVIN_ENTERPRISE_ACU_TOKEN"]["required"] is False

    def test_retired_devin_api_token_secret_is_gone(self) -> None:
        """METH-61: DEVIN_ENTERPRISE_ACU_TOKEN is the only ACU credential."""
        secrets = self.wf[True]["workflow_call"]["secrets"]
        devin_secrets = {name for name in secrets if name.startswith("DEVIN_")}
        assert devin_secrets == {"DEVIN_ENTERPRISE_ACU_TOKEN"}

    def test_jira_status_secrets_are_optional(self) -> None:
        """METH-68: the done-tier move's Jira reads never gate ACU population."""
        secrets = self.wf[True]["workflow_call"]["secrets"]
        jira_secrets = {name for name in secrets if name.startswith("JIRA_")}
        assert jira_secrets == {
            "JIRA_OAUTH_CLIENT_ID",
            "JIRA_OAUTH_CLIENT_SECRET",
        }
        for name in jira_secrets:
            assert secrets[name]["required"] is False

    def test_cloud_id_is_an_optional_input_not_a_secret(self) -> None:
        """METH-73: the cloud ID is a tenant identifier, matching sync.yml's shape.

        The org model holds it as a variable (identifier, auditable), so sourcing
        it from ``secrets.*`` resolved empty and left the sweep silently dark on
        a green run.
        """
        call = self.wf[True]["workflow_call"]
        assert "JIRA_CLOUD_ID" not in call["secrets"]
        cloud_id = call["inputs"]["jira-cloud-id"]
        assert cloud_id["required"] is False
        assert cloud_id["type"] == "string"
        assert cloud_id["default"] == ""

    def test_populator_step_reads_cloud_id_from_the_input(self) -> None:
        steps = self.wf["jobs"]["populate-acus"]["steps"]
        populate_step = next(s for s in steps if s.get("name") == "Run ACU populator")
        env = populate_step["env"]
        assert env["JIRA_CLOUD_ID"] == "${{ inputs.jira-cloud-id }}"
        assert env["JIRA_OAUTH_CLIENT_ID"] == "${{ secrets.JIRA_OAUTH_CLIENT_ID }}"
        assert env["JIRA_OAUTH_CLIENT_SECRET"] == "${{ secrets.JIRA_OAUTH_CLIENT_SECRET }}"

    def _steps(self) -> list[dict[str, Any]]:
        return cast(list[dict[str, Any]], self.wf["jobs"]["populate-acus"]["steps"])

    def test_populator_pipeline_runs_under_pipefail(self) -> None:
        """DFCT-20261025: tee must not swallow the populator's exit code."""
        run = next(s for s in self._steps() if s.get("name") == "Run ACU populator")["run"]
        assert "set -o pipefail" in run
        assert run.index("set -o pipefail") < run.index("python -m methodology_framework")
        assert "| tee /tmp/populate-output.txt" in run
        # Scoped to the populator pipe: the change-detection pipes run without it.
        assert (
            run.index("| tee /tmp/populate-output.txt")
            < run.index("set +o pipefail")
            < run.index("UNTRACKED_COUNT=")
        )
        # The exit is captured, not left to bash -e, so `changed` is still written.
        assert run.index('echo "changed=') < run.rindex('exit "$POPULATE_RC"')

    def test_writeback_steps_run_on_always_when_files_changed(self) -> None:
        gate = "always() && steps.populate.outputs.changed == 'true'"
        for name in ("Ensure PR labels exist in adopter repo", "Create pull request"):
            step = next(s for s in self._steps() if s.get("name") == name)
            assert step["if"] == gate, name

    def test_final_step_keeps_a_failed_populate_red(self) -> None:
        last = self._steps()[-1]
        assert last["if"] == "always() && steps.populate.outcome == 'failure'"
        assert "exit 1" in last["run"]

    def test_validate_acu_token_step_present(self) -> None:
        steps = self.wf["jobs"]["populate-acus"]["steps"]
        validate_steps = [s for s in steps if s.get("name") == "Validate ACU token"]
        assert len(validate_steps) == 1, "Missing 'Validate ACU token' step"
        step = validate_steps[0]
        assert set(step["env"]) == {"DEVIN_ENTERPRISE_ACU_TOKEN"}
        assert "::error::" in step["run"]
        assert "exit 1" in step["run"]

    def test_run_populator_step_wires_devin_api_root(self) -> None:
        steps = self.wf["jobs"]["populate-acus"]["steps"]
        populate_step = next(s for s in steps if s.get("name") == "Run ACU populator")
        assert populate_step["env"]["DEVIN_API_ROOT"] == "${{ inputs.devin-api-root }}"
        assert (
            populate_step["env"]["DEVIN_SESSION_API_ROOT"]
            == "${{ inputs.devin-session-api-root }}"
        )

    def test_ensures_pr_labels_step_present(self) -> None:
        """The 'Ensure PR labels exist' step must run BEFORE the PR-create step.

        Adopter repos typically don't pre-create the framework's default
        labels; without this step the gh pr create call fails the entire
        run when any requested label is missing. Same fail-silent class as
        task #82 — the populator must succeed end-to-end on a fresh adopter
        repo. Surfaced as task #84.
        """
        steps = self.wf["jobs"]["populate-acus"]["steps"]
        step_names = [s.get("name", "") for s in steps]
        ensure_idx = next(
            (i for i, n in enumerate(step_names) if "Ensure PR labels exist" in n),
            None,
        )
        create_idx = next(
            (i for i, n in enumerate(step_names) if n == "Create pull request"),
            None,
        )
        assert ensure_idx is not None, "Missing 'Ensure PR labels exist' step"
        assert create_idx is not None, "Missing 'Create pull request' step"
        assert ensure_idx < create_idx, (
            "'Ensure PR labels exist' must run before 'Create pull request' "
            "so labels are guaranteed to exist when gh pr create runs"
        )

    def test_ensures_labels_step_always_creates_writeback(self) -> None:
        """The label-ensure step runs whenever there is a PR, even with pr-labels ''.

        `writeback` is appended to whatever the operator passes: it is the label
        the skeleton's writeback-merge workflow selects the PR by, so an operator
        opt-out of the default labels must not drop it.
        """
        steps = self.wf["jobs"]["populate-acus"]["steps"]
        ensure_step = next(s for s in steps if "Ensure PR labels exist" in s.get("name", ""))
        assert "inputs.pr-labels" not in ensure_step["if"]
        assert '"${{ inputs.pr-labels }},writeback"' in ensure_step["run"]
        assert "--force" in ensure_step["run"]
        create = next(s for s in steps if s.get("name") == "Create pull request")
        assert '"${{ inputs.pr-labels }},writeback"' in create["run"]
        assert 'gh pr edit "$EXISTING_PR" --add-label writeback' in create["run"]

    def test_auto_merge_step_is_gone(self) -> None:
        """No step arms auto-merge: writeback-merge lands the PR as the loop app."""
        steps = self.wf["jobs"]["populate-acus"]["steps"]
        for step in steps:
            assert "auto-merge" not in step.get("name", "").lower()
            run = step.get("run") or ""
            assert "gh pr merge" not in run
            assert "--auto" not in run

    def test_create_pr_step_uses_one_rolling_branch(self) -> None:
        """METH-144: one fixed writeback branch, force-updated, one PR.

        A timestamped branch per run opened a new PR from whatever main was at
        that moment; consecutive runs produced superset PRs that conflicted
        on the same done-tier move (2026-10-05: #496/#498).
        """
        steps = self.wf["jobs"]["populate-acus"]["steps"]
        step = next(s for s in steps if s.get("name") == "Create pull request")
        run = step["run"]
        assert 'BRANCH="automated/populate-acus"' in run
        assert "$(date" not in run
        assert 'gh pr list --head "$BRANCH"' in run

    def test_create_pr_step_leases_on_the_remote_ref_read_before_each_push(self) -> None:
        """METH-218: the lease is the remote ref read just before pushing, not checkout's fetch.

        Run 45306531449 fetched the branch at checkout, the merged PR's head ref
        was deleted before the push, and the stale lease was refused.
        """
        steps = self.wf["jobs"]["populate-acus"]["steps"]
        run = next(s for s in steps if s.get("name") == "Create pull request")["run"]
        assert 'git ls-remote origin "refs/heads/$BRANCH"' in run
        assert (
            'git push --force-with-lease="refs/heads/$BRANCH:${remote_sha}" origin "$BRANCH"'
        ) in run
        # The bare form leases on checkout's remote-tracking ref.
        assert 'git push --force-with-lease origin "$BRANCH"' not in run
        # Never an unconditional force push.
        for line in run.splitlines():
            if "git push" in line:
                assert re.search(r"\s(--force|-f)(\s|$)", line) is None, line
        assert run.count("leased_push") == 3, "one definition, one push, one retry"
        assert run.index("leased_push") < run.index("gh pr list")

    def test_first_push_over_a_fresh_branch_succeeds(self, tmp_path: Path) -> None:
        result, remote, harness = _run_create_pr_step(tmp_path, branch_on_remote=True)
        assert result.returncode == 0, result.stderr
        assert _remote_rolling_sha(remote) == _git("rev-parse", "HEAD", cwd=tmp_path / "work")
        assert (harness / "pushes").read_text(encoding="utf-8").strip() == "1"
        assert any(c.startswith("pr create") for c in _gh_calls(harness))

    def test_push_creates_a_branch_absent_from_the_remote(self, tmp_path: Path) -> None:
        result, remote, harness = _run_create_pr_step(tmp_path, branch_on_remote=False)
        assert result.returncode == 0, result.stderr
        assert _remote_rolling_sha(remote) == _git("rev-parse", "HEAD", cwd=tmp_path / "work")
        assert any(c.startswith("pr create") for c in _gh_calls(harness))

    def test_branch_deleted_after_checkout_is_pushed_without_a_retry(self, tmp_path: Path) -> None:
        """Run 45306531449's shape: fetched at checkout, deleted on merge before the push."""
        result, remote, harness = _run_create_pr_step(
            tmp_path, branch_on_remote=True, delete_after_checkout=True
        )
        assert result.returncode == 0, result.stderr
        assert _remote_rolling_sha(remote) == _git("rev-parse", "HEAD", cwd=tmp_path / "work")
        assert (harness / "pushes").read_text(encoding="utf-8").strip() == "1"
        assert any(c.startswith("pr create") for c in _gh_calls(harness))

    def test_one_rejection_is_retried_after_refreshing_the_lease(self, tmp_path: Path) -> None:
        result, remote, harness = _run_create_pr_step(
            tmp_path, branch_on_remote=True, move_before_pushes=1
        )
        assert result.returncode == 0, result.stderr
        assert "stale info" in result.stderr
        assert _remote_rolling_sha(remote) == _git("rev-parse", "HEAD", cwd=tmp_path / "work")
        assert (harness / "pushes").read_text(encoding="utf-8").strip() == "2"
        assert any(c.startswith("pr create") for c in _gh_calls(harness))

    def test_second_rejection_fails_before_any_pr_action(self, tmp_path: Path) -> None:
        result, remote, harness = _run_create_pr_step(
            tmp_path, branch_on_remote=True, move_before_pushes=2
        )
        assert result.returncode != 0
        assert "::error::" in result.stdout
        # The concurrent writer's ref survives: no third, unconditional push.
        assert (harness / "pushes").read_text(encoding="utf-8").strip() == "2"
        assert _remote_rolling_sha(remote) != _git("rev-parse", "HEAD", cwd=tmp_path / "work")
        assert _gh_calls(harness) == []

    def test_populate_job_is_serialized_per_repo(self) -> None:
        """Overlapping runs on the one rolling branch must queue, not race the lease."""
        concurrency = self.wf["jobs"]["populate-acus"]["concurrency"]
        assert concurrency["group"] == "populate-acus-${{ github.repository }}"
        assert concurrency["cancel-in-progress"] is False

    def test_jobs_structure(self) -> None:
        assert "jobs" in self.wf
        assert "populate-acus" in self.wf["jobs"]
        job = self.wf["jobs"]["populate-acus"]
        assert "runs-on" in job
        assert "steps" in job
        assert len(job["steps"]) > 0


class TestPopulateAcusCallerWorkflow:
    """Structural tests for the framework-owned populator caller workflow."""

    def setup_method(self) -> None:
        self.wf = _load_workflow("populate-acus.yml")

    def test_caller_passes_devin_api_root_variable(self) -> None:
        job = self.wf["jobs"]["populate"]
        assert job["with"]["devin-api-root"] == (
            "${{ vars.DEVIN_API_ROOT || 'https://api.devin.ai' }}"
        )

    def test_caller_passes_devin_session_api_root_variable(self) -> None:
        job = self.wf["jobs"]["populate"]
        assert job["with"]["devin-session-api-root"] == "${{ vars.DEVIN_SESSION_API_ROOT }}"

    def test_caller_feeds_cloud_id_from_the_variable(self) -> None:
        """METH-73: the caller reads the org *variable*, not a duplicated secret."""
        job = self.wf["jobs"]["populate"]
        assert job["with"]["jira-cloud-id"] == "${{ vars.JIRA_CLOUD_ID }}"
        assert "JIRA_CLOUD_ID" not in job["secrets"]
        assert job["secrets"]["JIRA_OAUTH_CLIENT_ID"] == "${{ secrets.JIRA_OAUTH_CLIENT_ID }}"
        assert (
            job["secrets"]["JIRA_OAUTH_CLIENT_SECRET"] == "${{ secrets.JIRA_OAUTH_CLIENT_SECRET }}"
        )


class TestLoopAppIdentity:
    """METH-81: loop writes carry the loop's own identity when configured.

    `github-actions[bot]` cannot be named as a ruleset bypass actor, and a PR it
    opens does not trigger `pull_request` workflows. Both reusables therefore
    mint an installation token for a GitHub App when the caller supplies one,
    and fall back to GITHUB_TOKEN — unchanged behavior — when it does not.
    """

    # (workflow filename, job name, the step whose credential must be the token)
    REUSABLES = (
        ("sync.yml", "sync"),
        ("populate-story-acus.yml", "populate-acus"),
    )
    TOKEN_EXPRESSION = "${{ steps.app-token.outputs.token || github.token }}"

    def _steps(self, workflow_name: str, job_name: str) -> list[dict[str, Any]]:
        return cast(list[dict[str, Any]], _load_workflow(workflow_name)["jobs"][job_name]["steps"])

    def _step(self, workflow_name: str, job_name: str, step_name: str) -> dict[str, Any]:
        return next(s for s in self._steps(workflow_name, job_name) if s.get("name") == step_name)

    def test_app_id_input_is_optional_with_an_empty_default(self) -> None:
        """Both-absent is a quiet opt-out, so the input cannot be required."""
        for workflow_name, _job_name in self.REUSABLES:
            app_id = _load_workflow(workflow_name)[True]["workflow_call"]["inputs"]["app-id"]
            assert app_id["required"] is False
            assert app_id["type"] == "string"
            assert app_id["default"] == ""

    def test_private_key_is_an_optional_secret(self) -> None:
        """Only the key is a secret; the app id is an identifier (an input)."""
        for workflow_name, _job_name in self.REUSABLES:
            call = _load_workflow(workflow_name)[True]["workflow_call"]
            assert call["secrets"]["APP_PRIVATE_KEY"]["required"] is False
            assert "APP_PRIVATE_KEY" not in call["inputs"]

    def test_mint_step_is_gated_on_both_values_being_present(self) -> None:
        for workflow_name, job_name in self.REUSABLES:
            mint = self._step(workflow_name, job_name, "Mint loop app token")
            assert mint["uses"] == "actions/create-github-app-token@v3"
            assert mint["id"] == "app-token"
            assert mint["if"] == "steps.app-identity.outputs.configured == 'true'"
            assert mint["with"]["app-id"] == "${{ inputs.app-id }}"
            assert mint["with"]["private-key"] == "${{ secrets.APP_PRIVATE_KEY }}"
            # Installation-scoped default (current repository only) — no
            # owner/repositories widening.
            assert "owner" not in mint["with"]
            assert "repositories" not in mint["with"]

    def test_identity_resolution_reads_both_values_from_step_env(self) -> None:
        """The `secrets` context is unavailable in a step `if`, hence the run step."""
        for workflow_name, job_name in self.REUSABLES:
            resolve = self._step(workflow_name, job_name, "Resolve loop app identity")
            assert resolve["id"] == "app-identity"
            assert resolve["env"]["APP_ID"] == "${{ inputs.app-id }}"
            assert resolve["env"]["APP_PRIVATE_KEY"] == "${{ secrets.APP_PRIVATE_KEY }}"
            run = resolve["run"]
            assert '[ -n "$APP_ID" ] && [ -n "$APP_PRIVATE_KEY" ]' in run
            assert 'echo "configured=true" >> "$GITHUB_OUTPUT"' in run
            assert 'echo "configured=false" >> "$GITHUB_OUTPUT"' in run
            # Never echo the key itself.
            assert 'echo "$APP_PRIVATE_KEY"' not in run

    def test_partial_config_warns_naming_the_missing_value_and_does_not_fail(self) -> None:
        """§ 3.13: warn and degrade — the writeback matters more than the identity."""
        for workflow_name, job_name in self.REUSABLES:
            run = self._step(workflow_name, job_name, "Resolve loop app identity")["run"]
            warnings = [line.strip() for line in run.splitlines() if "::warning::" in line]
            assert len(warnings) == 2, f"{workflow_name}: expected one warning per partial case"
            assert any("APP_PRIVATE_KEY secret is missing" in w for w in warnings)
            assert any("app-id input is missing" in w for w in warnings)
            assert "exit 1" not in run

    def test_both_absent_falls_back_to_github_token_quietly(self) -> None:
        for workflow_name, job_name in self.REUSABLES:
            run = self._step(workflow_name, job_name, "Resolve loop app identity")["run"]
            fallback_lines = [
                line for line in run.splitlines() if "not configured" in line and "echo" in line
            ]
            assert fallback_lines, f"{workflow_name}: no both-absent log line"
            for line in fallback_lines:
                assert "::warning::" not in line, "both-absent must be a quiet opt-out"

    def test_checkout_credential_is_the_app_token_when_minted(self) -> None:
        """The checkout token is the credential the writeback push carries."""
        for workflow_name, job_name in self.REUSABLES:
            checkout = next(
                s
                for s in self._steps(workflow_name, job_name)
                if str(s.get("uses", "")).startswith("actions/checkout@")
            )
            assert checkout["with"]["token"] == self.TOKEN_EXPRESSION

    def test_sync_checkout_still_persists_credentials_for_the_direct_push(self) -> None:
        checkout = next(
            s
            for s in self._steps("sync.yml", "sync")
            if str(s.get("uses", "")).startswith("actions/checkout@")
        )
        assert checkout["with"]["persist-credentials"] is True

    def test_sync_writeback_commit_is_attributed_to_the_app_when_minted(self) -> None:
        """git's env identity overrides the `git config` identity writeback.py sets."""
        env = self._step("sync.yml", "sync", "Run story sync")["env"]
        for name in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
            assert env[name] == (
                "${{ steps.app-token.outputs.app-slug "
                "&& format('{0}[bot]', steps.app-token.outputs.app-slug) "
                "|| 'github-actions[bot]' }}"
            )
        for name in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
            assert "steps.app-token.outputs.app-slug" in env[name]
            assert "41898282+github-actions[bot]@users.noreply.github.com" in env[name]

    def test_populate_pr_step_pushes_and_opens_the_pr_under_the_app_token(self) -> None:
        """A GITHUB_TOKEN-created PR never triggers `pull_request` workflows."""
        step = self._step("populate-story-acus.yml", "populate-acus", "Create pull request")
        assert step["env"]["GH_TOKEN"] == self.TOKEN_EXPRESSION
        run = step["run"]
        assert (
            'git push --force-with-lease="refs/heads/$BRANCH:${remote_sha}" origin "$BRANCH"'
        ) in run
        assert "gh pr create" in run
        # No auto-merge: the writeback-merge workflow lands the PR as the loop app.
        assert "gh pr merge" not in run
        assert "--auto" not in run
        # The hardcoded github-actions[bot] identity is gone; both values now
        # come from the resolved app identity (with the bot as fallback).
        assert 'git config user.name "$GIT_IDENTITY_NAME"' in run
        assert 'git config user.email "$GIT_IDENTITY_EMAIL"' in run
        assert 'user.name "github-actions[bot]"' not in run
        assert "steps.app-token.outputs.app-slug" in step["env"]["GIT_IDENTITY_NAME"]
        assert "github-actions[bot]" in step["env"]["GIT_IDENTITY_NAME"]

    def test_populate_branch_commit_never_skips_ci(self) -> None:
        """Required checks must be created on the writeback PR for writeback-merge to fire."""
        step = self._step("populate-story-acus.yml", "populate-acus", "Create pull request")
        assert "[skip ci]" not in step["run"]

    def test_sync_run_step_gh_subprocesses_use_the_app_token_when_minted(self) -> None:
        """METH-111: PR-mode writeback's `gh pr create` must carry the app identity.

        A GITHUB_TOKEN-created PR does not trigger `pull_request` workflows, so its
        checks never report and auto-merge never fires (Runway writeback PR #91).
        """
        env = self._step("sync.yml", "sync", "Run story sync")["env"]
        assert env["GH_TOKEN"] == self.TOKEN_EXPRESSION

    def test_reusables_document_the_optional_app_configuration(self) -> None:
        for workflow_name, _job_name in self.REUSABLES:
            text = (WORKFLOWS_DIR / workflow_name).read_text(encoding="utf-8")
            assert "app-id" in text
            assert "APP_PRIVATE_KEY" in text

    def test_framework_callers_forward_the_app_configuration(self) -> None:
        callers = (("sync-stories.yml", "sync"), ("populate-acus.yml", "populate"))
        for workflow_name, job_name in callers:
            job = _load_workflow(workflow_name)["jobs"][job_name]
            assert job["with"]["app-id"] == "${{ vars.FLYWHEEL_LOOP_APP_ID }}"
            assert job["secrets"]["APP_PRIVATE_KEY"] == (
                "${{ secrets.FLYWHEEL_LOOP_APP_PRIVATE_KEY }}"
            )


class TestRunnerSelectionParameterization:
    """METH-110: runner selection is capability-keyed with a legacy fallback.

    Every job in the cohort files selects its runner via the literal
    RUNS_ON_EXPRESSION: the capability variable RUNNER_DEFAULT wins when set, the
    legacy FLYWHEEL_RUNS_ON is honored next, and GitHub-hosted ubuntu-latest is
    the final fallback. Zero-behavior-change proof: with none of the capability
    variables set, every expression resolves exactly as it did under METH-47 —
    the legacy variable if it is set, else ubuntu-latest. The sibling capability
    names RUNNER_DOCKER (needs a Docker daemon) and RUNNER_AZURE (needs
    private-endpoint line-of-sight) are shared vocabulary consumed by
    adopter-owned files; no framework job needs either. The three
    sync/register/populate wrapper templates are explicitly unchanged.
    """

    def test_all_cohort_files_parse_as_yaml(self) -> None:
        for path in RUNNER_SELECTION_FILES:
            assert path.exists(), f"runner-selection file not found: {path}"
            parsed = yaml.safe_load(_rendered_text(path))
            assert isinstance(parsed, dict), f"{path.name} did not parse to a mapping"

    def test_every_job_uses_the_runner_selection_expression(self) -> None:
        """Assert the runs-on expression on EVERY job in every cohort file."""
        for path in RUNNER_SELECTION_FILES:
            workflow = yaml.safe_load(_rendered_text(path))
            jobs = cast(dict[str, Any], workflow.get("jobs") or {})
            assert jobs, f"{path.name} declares no jobs"
            for job_name, job in jobs.items():
                assert job.get("runs-on") == RUNS_ON_EXPRESSION, (
                    f"{path.name}:{job_name} runs-on must be {RUNS_ON_EXPRESSION!r}, "
                    f"got {job.get('runs-on')!r}"
                )

    def test_expression_present_as_literal_string_in_each_file(self) -> None:
        """Literal-string assertion (mirrors the story's inline Validation snippet)."""
        for path in RUNNER_SELECTION_FILES:
            text = path.read_text(encoding="utf-8")
            assert RUNS_ON_EXPRESSION in text, f"expression missing from {path.name}"

    def test_no_bare_ubuntu_latest_runs_on_remains(self) -> None:
        """No bare hosted runner anywhere in the cohort or the template tree.

        Scanning the whole template tree (not just the cohort) catches a future
        hardcode in any skeleton-managed workflow, not only a regression in a
        file already known to the cohort.
        """
        scanned = set(RUNNER_SELECTION_FILES) | set(TEMPLATE_ROOT.rglob("*.yml"))
        for path in sorted(scanned):
            text = path.read_text(encoding="utf-8")
            assert "runs-on: ubuntu-latest" not in text, (
                f"{path.relative_to(REPO_ROOT)} still hardcodes runs-on: ubuntu-latest"
            )

    def test_reusable_workflows_document_flywheel_runs_on_in_header_block(self) -> None:
        """AC: the OPTIONAL CALLER REPO VARIABLES header block documents the chain."""
        for name in ("sync.yml", "build-and-register.yml", "populate-story-acus.yml"):
            text = (WORKFLOWS_DIR / name).read_text(encoding="utf-8")
            assert "OPTIONAL CALLER REPO VARIABLES" in text, (
                f"{name} missing the OPTIONAL CALLER REPO VARIABLES header block"
            )
            assert "RUNNER_DEFAULT" in text, f"{name} header block omits RUNNER_DEFAULT"
            assert "FLYWHEEL_RUNS_ON" in text, f"{name} header block omits FLYWHEEL_RUNS_ON"

    def test_sync_register_populate_wrapper_templates_untouched_by_this_story(self) -> None:
        """The three wrapper templates carry no runs_on / FLYWHEEL_RUNS_ON reference."""
        for name in UNCHANGED_WRAPPER_TEMPLATES:
            text = (WRAPPER_TEMPLATE_ROOT / name).read_text(encoding="utf-8")
            assert "FLYWHEEL_RUNS_ON" not in text, (
                f"{name} must not reference FLYWHEEL_RUNS_ON (wrapper templates are "
                "unchanged by METH-47)"
            )
            assert "runs_on" not in text, f"{name} must not reference runs_on"
            assert "runs-on" not in text, f"{name} must not declare runs-on"


class TestClaudeReviewRefuteJob:
    """METH-159: the advisory refutation pass — a second job, filing PRs only."""

    COPIES = (
        WORKFLOWS_DIR / "claude-review.yml",
        CONSUMER_TEMPLATE_ROOT / "claude-review.yml",
    )

    @staticmethod
    def _wf(path: Path) -> dict[Any, Any]:
        return cast(dict[Any, Any], yaml.safe_load(path.read_text(encoding="utf-8")))

    def _jobs(self) -> list[dict[str, Any]]:
        return [cast(dict[str, Any], self._wf(p)["jobs"]) for p in self.COPIES]

    @staticmethod
    def _review_step(jobs: dict[str, Any], key: str) -> dict[str, Any]:
        return cast(
            dict[str, Any],
            next(s for s in jobs["review"]["steps"] if key in (s.get("id"), s.get("name"))),
        )

    def test_flywheel_copy_matches_the_consumer_template(self) -> None:
        texts = {p.read_text(encoding="utf-8") for p in self.COPIES}
        assert len(texts) == 1

    def test_refute_is_a_second_job_sharing_the_review_contract(self) -> None:
        for jobs in self._jobs():
            assert set(jobs) == {"review", "refute"}
            review, refute = jobs["review"], jobs["refute"]
            # METH-173: same guard, then the refute job's own trigger clauses.
            shared_guard = review["if"].removesuffix(" && github.event.action != 'labeled' }}")
            assert refute["if"].startswith(shared_guard + " && ")
            # issues: write creates the labels and removes `refute` from the PR.
            assert refute["permissions"] == {**review["permissions"], "issues": "write"}
            review_action = self._review_step(jobs, "review")["with"]
            refute_action = next(s for s in refute["steps"] if s.get("id") == "refute")["with"]
            assert refute_action["allowed_bots"] == review_action["allowed_bots"]
            review_args = shlex.split(review_action["claude_args"])
            refute_args = shlex.split(refute_action["claude_args"])
            schema_at = review_args.index("--json-schema") + 1
            assert refute_args[:schema_at] == review_args[:schema_at]
            assert refute_args[schema_at + 1 :] == review_args[schema_at + 1 :]
            refute_schema = json.loads(refute_args[schema_at])
            refute_schema["properties"].pop("thread_verdicts")
            refute_schema["required"].remove("thread_verdicts")
            assert refute_schema == json.loads(review_args[schema_at])

    def test_refute_runs_only_on_filing_shaped_prs(self) -> None:
        for jobs in self._jobs():
            steps = jobs["refute"]["steps"]
            at = next(i for i, s in enumerate(steps) if s.get("id") == "shape")
            assert steps[0]["name"] == "Ensure the workflow's labels exist"
            assert steps[at] == self._review_step(jobs, "shape")
            assert steps[1 : at + 1] == jobs["review"]["steps"][1 : at + 1]
            script = steps[at]["with"]["script"]
            assert "f.filename.endsWith('.md')" in script
            assert r"/\b[A-Z][A-Z0-9]+-[0-9]+\b/" in script
            assert "const filing = markdownOnly && !keyed;" in script
            # The label-event steps run on any PR the label lands on, so it is always cleared.
            label_steps = {"threads", "Clear the refute label"}
            for step in steps[at + 1 :]:
                if label_steps & {step.get("id"), step.get("name")}:
                    assert "github.event.action == 'labeled'" in step["if"]
                elif step.get("id") == "loop-token":
                    # Gated through app-identity, which is skipped (empty output) off-shape.
                    assert step["if"] == "steps.app-identity.outputs.configured == 'true'"
                else:
                    assert "steps.shape.outputs.filing == 'true'" in step["if"]

    def test_refute_prompt_selects_the_refutation_section(self) -> None:
        for jobs in self._jobs():
            action = next(s for s in jobs["refute"]["steps"] if s.get("id") == "refute")
            prompt = action["with"]["prompt"]
            assert prompt.startswith("/flywheel-pr-review refute\n")
            review_prompt = self._review_step(jobs, "review")["with"]["prompt"]
            review_only = ("Review stage:", "Review categories:", "PR opened by:", "PR comments:")
            context_lines = "\n".join(
                line for line in review_prompt.split("\n")[1:] if not line.startswith(review_only)
            )
            assert "Review stage: ${{ steps.shape.outputs.stage }}" in review_prompt
            assert "Review categories: ${{ steps.shape.outputs.categories }}" in review_prompt
            assert prompt.split("\n", 1)[1].startswith(context_lines)
            assert prompt.split("\n", 1)[1].removeprefix(context_lines).splitlines() == [
                "Round: ${{ steps.cap.outputs.next }} of ${{ env.REFUTATION_ROUND_CAP }}",
                "Open threads: ${{ steps.threads.outputs.file || 'none' }}",
                "Refutation stage: ${{ steps.shape.outputs.stage }}",
                "Refutation categories: ${{ steps.cap.outputs.categories }}",
            ]

    def test_refute_grants_no_execution_tool(self) -> None:
        for jobs in self._jobs():
            action = next(s for s in jobs["refute"]["steps"] if s.get("id") == "refute")
            args = action["with"]["claude_args"]
            granted = args.split('--allowedTools "', 1)[1].rsplit('"', 1)[0].split(",")
            for grant in granted:
                assert "python" not in grant and "pytest" not in grant, grant
                assert grant not in ("Bash", "Edit", "Write", "MultiEdit"), grant
                if grant.startswith("Bash"):
                    assert grant.startswith("Bash(git "), grant

    def test_refutation_line_shares_the_sticky_without_disturbing_the_review(self) -> None:
        for jobs in self._jobs():
            post = self._refutation_post(jobs)
            script = post["with"]["script"]
            assert "<!-- flywheel-review" in script
            assert "'<!-- flywheel-refutation'" in script
            counts = "${count} new finding(s), ${addressed} addressed, ${standing} standing."
            assert f"refutation: {counts}" in script
            assert "actions/runs/${context.runId}" in script
            # replaces only its own block (found by prefix, METH-173); the review's
            # marker line and review line are kept verbatim
            assert (
                "/\\n*<!-- flywheel-refutation[\\s\\S]*?<!-- \\/flywheel-refutation -->/" in script
            )
            assert ".replace(refutationBlock, '')" in script
            assert "flywheel-review cost_usd" not in script
            review_script = self._review_step(jobs, "Post the review line")["with"]["script"]
            assert "<!-- flywheel-refutation[" in review_script
            assert "startsWith('refutation')" in review_script

    SKIP_SUBSTRING = "skipped by the action (workflow file changed on this PR)"

    @staticmethod
    def _skip_guard(script: str, literal: str) -> str:
        match = re.search(
            r"if \(([^{]*)\) \{\s*line = `" + re.escape(literal),
            script,
        )
        assert match, f"no guarded branch assigns {literal!r}"
        return match.group(1)

    @staticmethod
    def _refutation_post(jobs: dict[str, Any]) -> dict[str, Any]:
        steps = jobs["refute"]["steps"]
        return cast(
            dict[str, Any], next(s for s in steps if s.get("name") == "Post the refutation line")
        )

    def _post_steps(self, jobs: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
        return [
            ("review", self._review_step(jobs, "Post the review line")),
            ("refute", self._refutation_post(jobs)),
        ]

    def test_sticky_review_line_names_the_skip_when_the_action_did_not_run(self) -> None:
        for jobs in self._jobs():
            post = self._review_step(jobs, "Post the review line")
            assert post["name"] == "Post the review line"
            script = post["with"]["script"]
            skip = f"Reviewed ${{sha}}: review {self.SKIP_SUBSTRING}."
            assert skip in script
            assert "Reviewed ${sha}: review did not complete (see job log)." in script
            guard = self._skip_guard(script, skip)
            assert "result === null" in guard
            assert "process.env.REVIEW_CONCLUSION === 'success'" in guard
            assert "fs.existsSync(process.env.EXECUTION_FILE)" in guard
            assert "actions/runs/${context.runId}" in script

    def test_sticky_refutation_line_names_the_skip_when_the_action_did_not_run(self) -> None:
        for jobs in self._jobs():
            script = self._refutation_post(jobs)["with"]["script"]
            skip = f"refutation: {self.SKIP_SUBSTRING}. ${{jobLink}}"
            assert skip in script
            assert "refutation: did not complete (see job log). ${jobLink}" in script
            guard = self._skip_guard(script, skip)
            assert "result === null" in guard
            assert "process.env.REVIEW_CONCLUSION === 'success'" in guard
            assert "fs.existsSync(process.env.EXECUTION_FILE)" in guard

    def test_sticky_post_steps_declare_review_conclusion_in_env(self) -> None:
        for jobs in self._jobs():
            for action_id, post in self._post_steps(jobs):
                env = post["env"]
                assert env["REVIEW_CONCLUSION"] == f"${{{{ steps.{action_id}.conclusion }}}}"
                execution_file = f"${{{{ steps.{action_id}.outputs.execution_file }}}}"
                assert env["EXECUTION_FILE"] == execution_file
                assert f"steps.{action_id}.conclusion != 'skipped'" in post["if"]

    def test_skipped_substring_is_written_once_per_post_step(self) -> None:
        for path in self.COPIES:
            lines = path.read_text(encoding="utf-8").splitlines()
            assert sum(self.SKIP_SUBSTRING in line for line in lines) == 2, path

    def test_refute_is_advisory_never_a_gate(self) -> None:
        for path in self.COPIES:
            text = path.read_text(encoding="utf-8")
            assert "never a required check" in text
        for jobs in self._jobs():
            assert "continue-on-error" not in jobs["review"]
            assert not any("needs" in job for job in jobs.values())
