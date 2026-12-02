"""Ties the adopter contract smoke's pinned legs to the release-policy floor.

The pinned legs of `.github/workflows/adopter-contract-smoke.yml` exist to
exercise the *oldest supported* contract, which is exactly
`release-policy.json`'s `minimum_supported`. Nothing enforced that until
METH-54: PR #210 (a grouped github-actions dependabot bump) silently rewrote the
`uses:` refs while leaving the coupled `if:` guards behind, and the floor could
be raised without re-pinning the legs at all.

These tests read the **packaged** policy copy
(`src/methodology_framework/release_policy/release-policy.json`) — the one the
version guard ships to adopters — and assert every pinned surface of the smoke
agrees with it: the `uses:` refs, the `flywheel_ref` dispatch choices, and the
`if:` conditions that gate each pinned leg.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, cast

import yaml

from methodology_framework.flywheel_workflow_refs import load_packaged_release_policy

REPO_ROOT = Path(__file__).resolve().parent.parent
SMOKE_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "adopter-contract-smoke.yml"
REPO_ROOT_POLICY = REPO_ROOT / ".flywheel" / "release-policy.json"
PACKAGED_POLICY = (
    REPO_ROOT / "src" / "methodology_framework" / "release_policy" / "release-policy.json"
)

# A pinned self-reference: this repo's reusable workflow at a stable version tag.
# `@main` legs are matched by neither group and are ignored by design — they test
# the current contract, not the floor.
PINNED_USES_RE = re.compile(
    r"invoice-cloud/Flywheel/\.github/workflows/[\w.-]+\.yml@(v\d+\.\d+\.\d+)"
)
VERSION_REF_RE = re.compile(r"v\d+\.\d+\.\d+")


def _load_smoke(text: str | None = None) -> dict[str, Any]:
    payload = text if text is not None else SMOKE_WORKFLOW.read_text(encoding="utf-8")
    return cast(dict[str, Any], yaml.safe_load(payload))


def _pinned_uses(workflow: dict[str, Any]) -> dict[str, str]:
    """Map job name -> pinned version ref for every pinned reusable-workflow leg."""
    pinned: dict[str, str] = {}
    for job_name, job in workflow["jobs"].items():
        match = PINNED_USES_RE.search(str(job.get("uses", "")))
        if match:
            pinned[job_name] = match.group(1)
    return pinned


def _dispatch_ref_choices(workflow: dict[str, Any]) -> list[str]:
    # PyYAML parses the bare `on:` key as the boolean True.
    inputs = workflow[True]["workflow_dispatch"]["inputs"]
    options = inputs["flywheel_ref"]["options"]
    return [option for option in options if VERSION_REF_RE.fullmatch(str(option))]


def _if_condition_refs(workflow: dict[str, Any]) -> dict[str, list[str]]:
    return {
        job_name: VERSION_REF_RE.findall(str(job.get("if", "")))
        for job_name, job in workflow["jobs"].items()
        if VERSION_REF_RE.search(str(job.get("if", "")))
    }


def pin_policy_divergences(workflow: dict[str, Any], floor: str) -> list[str]:
    """Return one message per pinned surface disagreeing with the policy floor.

    Every message names both the offending pin and the floor, so a CI failure is
    actionable without opening either file.
    """
    divergences = [
        f"{surface} is pinned to {ref} but release-policy.json minimum_supported is {floor}"
        for surface, ref in (
            *((f"job '{job}' uses:", ref) for job, ref in _pinned_uses(workflow).items()),
            *(("flywheel_ref dispatch choice", ref) for ref in _dispatch_ref_choices(workflow)),
            *(
                (f"job '{job}' if: condition", ref)
                for job, refs in _if_condition_refs(workflow).items()
                for ref in refs
            ),
        )
        if ref != floor
    ]
    if not _pinned_uses(workflow):
        divergences.append(
            "no pinned invoice-cloud/Flywheel reusable-workflow ref found in the contract "
            f"smoke; the legs must pin release-policy.json minimum_supported ({floor})"
        )
    return divergences


def assert_pins_match_floor(workflow: dict[str, Any], floor: str) -> None:
    divergences = pin_policy_divergences(workflow, floor)
    assert not divergences, "\n".join(divergences)


def test_packaged_and_repo_root_policies_declare_the_same_floor() -> None:
    packaged = json.loads(PACKAGED_POLICY.read_text(encoding="utf-8"))
    repo_root = json.loads(REPO_ROOT_POLICY.read_text(encoding="utf-8"))
    assert packaged["minimum_supported"] == repo_root["minimum_supported"]
    assert load_packaged_release_policy().minimum_supported == packaged["minimum_supported"]


def test_pinned_smoke_legs_equal_the_packaged_policy_floor() -> None:
    assert_pins_match_floor(_load_smoke(), load_packaged_release_policy().minimum_supported)


def test_every_pinned_leg_family_is_covered() -> None:
    """The floor is only honestly exercised if all three reusables are pinned."""
    pinned_workflows = {
        str(job["uses"]).rsplit("/", 1)[-1].split("@", 1)[0]
        for job in _load_smoke()["jobs"].values()
        if PINNED_USES_RE.search(str(job.get("uses", "")))
    }
    assert pinned_workflows == {"sync.yml", "populate-story-acus.yml", "build-and-register.yml"}


def test_dependabot_class_uses_rewrite_names_both_values() -> None:
    """PR #210's shape: a tool bumps `uses:` and leaves the floor behind."""
    floor = load_packaged_release_policy().minimum_supported
    rewritten = SMOKE_WORKFLOW.read_text(encoding="utf-8").replace(
        f"sync.yml@{floor}", "sync.yml@v9.9.9"
    )
    divergences = pin_policy_divergences(_load_smoke(rewritten), floor)
    assert len(divergences) == 1
    assert "v9.9.9" in divergences[0]
    assert floor in divergences[0]
    assert "uses:" in divergences[0]


def test_floor_raise_without_repin_names_both_values() -> None:
    """The reverse divergence: the policy floor moves, the pins do not."""
    current_floor = load_packaged_release_policy().minimum_supported
    divergences = pin_policy_divergences(_load_smoke(), "v9.9.9")
    assert divergences, "raising the floor without re-pinning the legs must fail"
    assert all("v9.9.9" in message and current_floor in message for message in divergences)


def test_if_condition_drift_from_uses_is_caught() -> None:
    """A leg whose `uses:` and `if:` disagree is incoherent — the #210 residue."""
    floor = load_packaged_release_policy().minimum_supported
    # Matched on the comparison alone: the guards read the resolved ref
    # (needs.resolve-inputs.outputs.flywheel_ref) since METH-78, and this
    # mutation must stay agnostic to how the ref reaches the comparison.
    stale_guard = SMOKE_WORKFLOW.read_text(encoding="utf-8").replace(
        f"flywheel_ref == '{floor}'", "flywheel_ref == 'v0.4.6'"
    )
    divergences = pin_policy_divergences(_load_smoke(stale_guard), floor)
    assert divergences
    assert all("if: condition" in message for message in divergences)
    assert all("v0.4.6" in message and floor in message for message in divergences)
