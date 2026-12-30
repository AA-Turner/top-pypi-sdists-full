"""Tests for shipped Flywheel wrapper workflow templates."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from typing import Any

import yaml

from methodology_framework.flywheel_skeleton import WRAPPER_DESTINATIONS

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_ROOT = REPO_ROOT / "src" / "methodology_framework" / "templates"
WRAPPER_ROOT = TEMPLATE_ROOT / "github_workflows" / "wrappers"
VERSION_TEMPLATE = TEMPLATE_ROOT / ".flywheel" / "version"
PACKAGED_RELEASE_POLICY = (
    REPO_ROOT / "src" / "methodology_framework" / "release_policy" / "release-policy.json"
)
RELEASE_POLICY = REPO_ROOT / ".flywheel" / "release-policy.json"
WRAPPER_DOC = REPO_ROOT / "docs" / "flywheel-wrapper-automation.md"

# The version-guard wrapper is the guard itself — it carries no pinned reusable
# ref of its own and is asserted separately below.
_GUARD_WRAPPER = "flywheel-version-guard.yml"


def _derive_wrapper_files() -> dict[str, str]:
    """Filename -> real job name, derived from the skeleton's own wrapper list.

    Producer-derived so a new wrapper cannot be missed by the pin tests: the
    hand-enumerated predecessor of this dict silently skipped
    ``flywheel-story-post-exec-gate.yml`` when METH-74 added it, leaving its
    ``flywheel_version`` pin unasserted going into a release cut (the
    enumerated-list-skips-new-files lesson, again).
    """
    files: dict[str, str] = {}
    for dest in WRAPPER_DESTINATIONS:
        filename = Path(dest).name
        if filename == _GUARD_WRAPPER:
            continue
        workflow = yaml.safe_load((WRAPPER_ROOT / filename).read_text(encoding="utf-8"))
        real_jobs = [name for name in workflow["jobs"] if name != "version-guard"]
        assert len(real_jobs) == 1, (
            f"{filename}: expected exactly one job besides version-guard, got {real_jobs}"
        )
        files[filename] = real_jobs[0]
    return files


WRAPPER_FILES = _derive_wrapper_files()


def _load_yaml(path: Path) -> dict[Any, Any]:
    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(workflow, dict)
    return workflow


def _project_version() -> str:
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    version = pyproject["project"]["version"]
    assert isinstance(version, str)
    return version


def _project_version_ref() -> str:
    return f"v{_project_version()}"


def _workflow_call_inputs(workflow: dict[Any, Any]) -> dict[str, Any]:
    inputs = workflow[True]["workflow_call"].get("inputs", {})
    assert isinstance(inputs, dict)
    return inputs


def test_wrapper_templates_exist() -> None:
    for filename in WRAPPER_FILES:
        assert (WRAPPER_ROOT / filename).exists()
    assert (WRAPPER_ROOT / _GUARD_WRAPPER).exists()


def test_test_folder_pr_wrapper_forwards_to_the_reusable_check() -> None:
    workflow = _load_yaml(WRAPPER_ROOT / "flywheel-test-folder-pr-check.yml")
    assert _workflow_call_inputs(workflow)["stories_dir"]["default"] == "docs/stories"
    job = workflow["jobs"]["test-folder-pr-check"]
    assert job == {
        "needs": "version-guard",
        "permissions": {"contents": "read"},
        "uses": f"invoice-cloud/Flywheel/.github/workflows/test-folder-pr-check.yml@"
        f"{_project_version_ref()}",
        "with": {
            "stories_dir": "${{ inputs.stories_dir }}",
            "install_from_local": False,
            "flywheel_version": _project_version(),
        },
    }


def test_wrapper_inventory_covers_every_shipped_template() -> None:
    """Every shipped wrapper template is under pin/guard assertions.

    Catches the other direction of the enumerated-list hazard: a template file
    added to the wrappers directory without a WRAPPER_DESTINATIONS entry would
    ship unpinned and unasserted.
    """
    shipped = {path.name for path in WRAPPER_ROOT.glob("*.yml")}
    assert shipped == set(WRAPPER_FILES) | {_GUARD_WRAPPER}


def test_evidence_wrapper_version_guards_the_advisory_check() -> None:
    name = "flywheel-test-story-evidence-gate.yml"
    workflow = _load_yaml(WRAPPER_ROOT / name)
    assert set(_workflow_call_inputs(workflow)) == {"stories_dir"}
    assert workflow["jobs"]["version-guard"] == {
        "uses": "./.github/workflows/flywheel-version-guard.yml",
        "with": {"wrapper_file": f".github/workflows/{name}"},
    }
    assert workflow["jobs"]["test-story-evidence-gate"] == {
        "needs": "version-guard",
        "permissions": {"checks": "read", "contents": "read"},
        "uses": "invoice-cloud/Flywheel/.github/workflows/test-story-evidence-gate.yml@"
        f"{_project_version_ref()}",
        "with": {
            "stories_dir": "${{ inputs.stories_dir }}",
            "install_from_local": False,
            "flywheel_version": _project_version(),
        },
    }


def test_version_file_template_exists_and_pins_current_release() -> None:
    assert VERSION_TEMPLATE.exists()
    assert VERSION_TEMPLATE.read_text(encoding="utf-8").strip() == _project_version_ref()


def test_release_policy_exists_and_has_required_fields() -> None:
    policy = json.loads(RELEASE_POLICY.read_text(encoding="utf-8"))
    assert set(policy) == {
        "latest",
        "minimum_supported",
        "max_minor_lag",
        "blocked_versions",
        "warning_versions",
    }
    assert isinstance(policy["latest"], str)
    assert policy["latest"].startswith("v")
    assert isinstance(policy["minimum_supported"], str)
    assert policy["minimum_supported"].startswith("v")
    assert policy["max_minor_lag"] == 3
    assert policy["blocked_versions"] == []
    assert policy["warning_versions"] == []


def test_packaged_release_policy_matches_repo_policy() -> None:
    assert PACKAGED_RELEASE_POLICY.exists()
    assert not (TEMPLATE_ROOT / ".flywheel" / "release-policy.json").exists()
    assert json.loads(PACKAGED_RELEASE_POLICY.read_text(encoding="utf-8")) == json.loads(
        RELEASE_POLICY.read_text(encoding="utf-8")
    )


def test_wrapper_templates_pin_to_current_release_and_pass_explicit_package_version() -> None:
    expected_ref = _project_version_ref()
    expected_package = _project_version()
    for filename in WRAPPER_FILES:
        text = (WRAPPER_ROOT / filename).read_text(encoding="utf-8")
        assert f"@{expected_ref}" in text
        assert "install_from_local: false" in text
        assert f'flywheel_version: "{expected_package}"' in text


def test_wrapper_templates_do_not_ship_stale_flywheel_version() -> None:
    for filename in WRAPPER_FILES:
        text = (WRAPPER_ROOT / filename).read_text(encoding="utf-8")
        assert 'flywheel_version: "0.4.6"' not in text


def test_wrapper_templates_include_version_guard_dependency() -> None:
    for filename, real_job_name in WRAPPER_FILES.items():
        workflow = _load_yaml(WRAPPER_ROOT / filename)
        jobs = workflow["jobs"]
        assert jobs["version-guard"]["uses"] == "./.github/workflows/flywheel-version-guard.yml"
        assert jobs["version-guard"]["with"]["wrapper_file"] == f".github/workflows/{filename}"
        assert jobs[real_job_name]["needs"] == "version-guard"


def test_sync_wrapper_uses_oauth_jira_wiring() -> None:
    workflow = _load_yaml(WRAPPER_ROOT / "flywheel-sync.yml")
    sync_job = workflow["jobs"]["sync"]
    assert "jira_auth_mode" not in sync_job["with"]
    assert sync_job["with"]["jira_cloud_id"] == "${{ vars.JIRA_CLOUD_ID }}"
    assert "JIRA_API_TOKEN" not in sync_job["secrets"]
    assert "JIRA_OAUTH_ACCESS_TOKEN" not in sync_job["secrets"]
    assert sync_job["secrets"]["JIRA_OAUTH_CLIENT_ID"] == "${{ secrets.JIRA_OAUTH_CLIENT_ID }}"
    assert (
        sync_job["secrets"]["JIRA_OAUTH_CLIENT_SECRET"]
        == "${{ secrets.JIRA_OAUTH_CLIENT_SECRET }}"
    )


def test_sync_wrapper_exposes_writeback_mode_passthrough() -> None:
    workflow = _load_yaml(WRAPPER_ROOT / "flywheel-sync.yml")
    inputs = _workflow_call_inputs(workflow)
    writeback_mode = inputs["writeback_mode"]
    assert writeback_mode["required"] is False
    assert writeback_mode["type"] == "string"
    assert writeback_mode["default"] == "direct"

    sync_job = workflow["jobs"]["sync"]
    assert sync_job["permissions"]["pull-requests"] == "write"
    assert sync_job["with"]["writeback_mode"] == "${{ inputs.writeback_mode }}"

    upstream = _load_yaml(REPO_ROOT / ".github" / "workflows" / "sync.yml")
    assert "writeback_mode" in _workflow_call_inputs(upstream)


def test_sync_wrapper_exposes_dedupe_strict_passthrough() -> None:
    """METH-114/METH-109: an input that stops short of the wrapper reaches no adopter."""
    workflow = _load_yaml(WRAPPER_ROOT / "flywheel-sync.yml")
    dedupe_strict = _workflow_call_inputs(workflow)["dedupe_strict"]
    assert dedupe_strict["required"] is False
    assert dedupe_strict["type"] == "boolean"
    assert dedupe_strict["default"] is False

    sync_job = workflow["jobs"]["sync"]
    assert sync_job["with"]["dedupe_strict"] == "${{ inputs.dedupe_strict }}"

    upstream = _load_yaml(REPO_ROOT / ".github" / "workflows" / "sync.yml")
    assert "dedupe_strict" in _workflow_call_inputs(upstream)


def test_wrapper_templates_do_not_reference_undeclared_inputs() -> None:
    input_reference = re.compile(r"\$\{\{\s*inputs\.([A-Za-z0-9_-]+)\s*\}\}")
    for filename in WRAPPER_FILES:
        workflow = _load_yaml(WRAPPER_ROOT / filename)
        declared_inputs = set(_workflow_call_inputs(workflow))
        text = (WRAPPER_ROOT / filename).read_text(encoding="utf-8")
        referenced_inputs = set(input_reference.findall(text))
        undeclared_inputs = referenced_inputs - declared_inputs
        assert undeclared_inputs == set(), (
            f"{filename} references undeclared workflow_call input(s): {sorted(undeclared_inputs)}"
        )


def test_build_register_wrapper_is_directly_runnable_with_required_defaults() -> None:
    workflow = _load_yaml(WRAPPER_ROOT / "flywheel-build-and-register.yml")
    triggers = workflow[True]
    assert "workflow_call" in triggers
    assert "workflow_dispatch" in triggers
    inputs = triggers["workflow_dispatch"]["inputs"]
    assert inputs["playbook_body_path"]["default"] == "methodology/playbooks/router-base.body.md"
    assert inputs["bindings_path"]["default"] == ".flywheel/playbook-bindings.yml"
    assert workflow["jobs"]["build-and-register"]["with"]["playbook_body_path"] == (
        "${{ inputs.playbook_body_path || 'methodology/playbooks/router-base.body.md' }}"
    )
    assert workflow["jobs"]["build-and-register"]["with"]["bindings_path"] == (
        "${{ inputs.bindings_path || '.flywheel/playbook-bindings.yml' }}"
    )
    assert workflow["jobs"]["build-and-register"]["uses"] == (
        f"invoice-cloud/Flywheel/.github/workflows/build-and-register.yml@{_project_version_ref()}"
    )
    assert workflow["jobs"]["build-and-register"]["with"]["flywheel_version"] == (
        _project_version()
    )
    assert workflow["jobs"]["build-and-register"]["with"]["install_from_local"] is False


def test_build_register_wrapper_registers_on_a_default_branch_push() -> None:
    workflow = _load_yaml(WRAPPER_ROOT / "flywheel-build-and-register.yml")
    triggers = workflow[True]
    assert triggers["push"]["paths"] == [
        ".flywheel/version",
        ".flywheel/playbook-bindings.yml",
        "methodology/playbooks/router-base.body.md",
    ]
    assert "branches" not in triggers["push"]
    assert workflow["jobs"]["version-guard"]["if"] == (
        "${{ github.event_name != 'push' || "
        "github.ref_name == github.event.repository.default_branch }}"
    )
    assert workflow["concurrency"] == {
        "group": "flywheel-build-and-register",
        "cancel-in-progress": False,
    }


def test_version_guard_template_invokes_checker_with_packaged_policy() -> None:
    workflow = _load_yaml(WRAPPER_ROOT / "flywheel-version-guard.yml")
    inputs = workflow[True]["workflow_call"]["inputs"]
    assert "policy_url" not in inputs
    steps = workflow["jobs"]["guard"]["steps"]
    install_step = next(step for step in steps if step.get("name") == "Install Flywheel checker")
    assert 'pip install "FlywheelIC==${PACKAGE_VERSION}"' in install_step["run"]
    run_step = next(
        step
        for step in steps
        if step.get("name") == "Check Flywheel wrapper refs and freshness policy"
    )
    run = run_step["run"]
    assert "python -m methodology_framework.check_flywheel_workflow_refs" in run
    assert '--wrapper-file "$WRAPPER_FILE"' in run
    assert "--policy-url" not in run
    assert "POLICY_URL" not in run


def test_acu_wrapper_template_passes_enterprise_acu_token() -> None:
    workflow = _load_yaml(WRAPPER_ROOT / "flywheel-populate-story-acus.yml")
    secrets = workflow["jobs"]["populate-acus"]["secrets"]
    assert "DEVIN_ENTERPRISE_ACU_TOKEN" in secrets
    assert secrets["DEVIN_ENTERPRISE_ACU_TOKEN"] == "${{ secrets.DEVIN_ENTERPRISE_ACU_TOKEN }}"
    assert "DEVIN_API_TOKEN" not in secrets


def test_acu_wrapper_template_forwards_jira_config_for_done_moves() -> None:
    """METH-73: adopters opt into done-moves by configuration alone.

    The wrapper forwards the two OAuth secrets and feeds the cloud ID from the
    org *variable* (identifier, not credential). All three are optional by
    construction: absent values keep ACU-only behavior.
    """
    workflow = _load_yaml(WRAPPER_ROOT / "flywheel-populate-story-acus.yml")
    job = workflow["jobs"]["populate-acus"]
    assert job["with"]["jira-cloud-id"] == "${{ vars.JIRA_CLOUD_ID }}"
    assert job["secrets"]["JIRA_OAUTH_CLIENT_ID"] == "${{ secrets.JIRA_OAUTH_CLIENT_ID }}"
    assert job["secrets"]["JIRA_OAUTH_CLIENT_SECRET"] == "${{ secrets.JIRA_OAUTH_CLIENT_SECRET }}"
    assert "JIRA_CLOUD_ID" not in job["secrets"]

    upstream = _load_yaml(REPO_ROOT / ".github" / "workflows" / "populate-story-acus.yml")
    call = upstream[True]["workflow_call"]
    assert "jira-cloud-id" in call["inputs"]
    assert set(job["secrets"]) <= set(call["secrets"])


def test_wrapper_templates_forward_the_loop_app_identity() -> None:
    """METH-81: adopters opt in by configuration alone — a variable plus a secret.

    The app id is an identifier (org variable), the private key a credential
    (org secret). Both absent, the reusables fall back to GITHUB_TOKEN, so an
    adopter who configures neither sees byte-for-byte today's behavior.
    """
    for filename, job_name in (
        ("flywheel-sync.yml", "sync"),
        ("flywheel-populate-story-acus.yml", "populate-acus"),
    ):
        workflow = _load_yaml(WRAPPER_ROOT / filename)
        job = workflow["jobs"][job_name]
        assert job["with"]["app-id"] == "${{ vars.FLYWHEEL_LOOP_APP_ID }}"
        assert job["secrets"]["APP_PRIVATE_KEY"] == (
            "${{ secrets.FLYWHEEL_LOOP_APP_PRIVATE_KEY }}"
        )
        assert "APP_PRIVATE_KEY" not in job["with"]

        upstream_name = (
            "sync.yml" if filename == "flywheel-sync.yml" else "populate-story-acus.yml"
        )
        upstream = _load_yaml(REPO_ROOT / ".github" / "workflows" / upstream_name)
        call = upstream[True]["workflow_call"]
        assert "app-id" in call["inputs"]
        assert set(job["secrets"]) <= set(call["secrets"])


def test_nested_templates_are_included_in_package_data() -> None:
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    package_data = pyproject["tool"]["setuptools"]["package-data"]["methodology_framework"]
    assert "templates/.flywheel/version" in package_data
    assert "templates/.flywheel/release-policy.json" not in package_data
    assert "release_policy/*.json" in package_data
    assert "templates/github_workflows/wrappers/*.yml" in package_data


def test_wrapper_automation_docs_cover_rollout_upgrade_and_check() -> None:
    text = WRAPPER_DOC.read_text(encoding="utf-8")
    assert "Broad rollout should wait" in text
    assert "uses: ./.github/workflows/flywheel-sync.yml" in text
    assert "python -m methodology_framework.update_flywheel_workflow_refs --version v0.4.7" in text
    assert "python -m methodology_framework.check_flywheel_workflow_refs" in text
    assert "packaged" in text
    assert "release policy" in text
    assert "Consuming repos should not" in text
    assert "carry `.flywheel/release-policy.json`" in text
    assert "Freshness guard" in text
    assert "Intern controlled test checklist" in text
