"""Skeleton action pins track the framework's own majors.

Dependabot keeps `.github/workflows/*.yml` current but cannot see the skeleton
copies under `src/methodology_framework/templates/` or the materialize composite
action, so every third-party action bump is a two-surface change
(`methodology/lessons.md`, 2026-09-02). These tests are the second surface: a
repo-side bump that leaves the skeleton behind is a red line, one per action.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_ROOT = REPO_ROOT / "src" / "methodology_framework" / "templates"
COMPOSITE_ACTION = (
    REPO_ROOT / ".github" / "actions" / "materialize-flywheel-skeleton" / "action.yml"
)
WORKFLOW_DIR = REPO_ROOT / ".github" / "workflows"

# Semantic self-references (release version pins, the minimum-supported contract
# floor in adopter-contract-smoke.yml) are moved by humans, never tied to a major.
SELF_REF_PREFIX = "invoice-cloud/Flywheel/"

USES_RE = re.compile(r"^[ \t-]*uses:\s*(?P<ref>[^\s#]+)", re.MULTILINE)
MAJOR_RE = re.compile(r"v?(?P<major>\d+)")

FLEET_CHECKLIST = (
    "Before arming auto-merge on a bump of a runtime-sensitive step (credential mint, "
    "writeback), check the action's release notes for runner-version floors and "
    "proxy/network behavior changes against the self-hosted fleet "
    "(methodology/lessons.md, 2026-09-02)."
)


@dataclass(frozen=True)
class Pin:
    action: str
    ref: str
    path: str
    surface: str

    @property
    def major(self) -> str:
        match = MAJOR_RE.match(self.ref)
        return match.group("major") if match else self.ref

    def __str__(self) -> str:
        return f"{self.path}: {self.action}@{self.ref}"


def _collect(path: Path, surface: str) -> list[Pin]:
    pins: list[Pin] = []
    for ref in USES_RE.findall(path.read_text(encoding="utf-8")):
        if ref.startswith("./") or ref.startswith(SELF_REF_PREFIX) or "@" not in ref:
            continue
        action, _, version = ref.partition("@")
        pins.append(
            Pin(
                action=action,
                ref=version,
                path=path.relative_to(REPO_ROOT).as_posix(),
                surface=surface,
            )
        )
    return pins


def _skeleton_pins() -> list[Pin]:
    pins: list[Pin] = []
    for template in sorted(TEMPLATE_ROOT.rglob("*.yml")):
        pins += _collect(template, "skeleton template")
    pins += _collect(COMPOSITE_ACTION, "composite action")
    return pins


def _repo_pins() -> list[Pin]:
    pins: list[Pin] = []
    for workflow in sorted(WORKFLOW_DIR.glob("*.yml")):
        pins += _collect(workflow, "repo workflow")
    return pins


def _by_action(pins: list[Pin]) -> dict[str, list[Pin]]:
    grouped: dict[str, list[Pin]] = defaultdict(list)
    for pin in pins:
        grouped[pin.action].append(pin)
    return dict(grouped)


SKELETON = _by_action(_skeleton_pins())
REPO = _by_action(_repo_pins())
TIED_ACTIONS = sorted(set(SKELETON) & set(REPO))
UNTIED_ACTIONS = sorted(set(SKELETON) - set(REPO))


def _drift_message(action: str, skeleton: list[Pin], repo: list[Pin]) -> str:
    lines = [
        f"{action} is pinned at different majors in the skeleton and in this repo's own "
        "workflows; a skeleton pin tracks the repo's major.",
        "  skeleton side:",
    ]
    lines += [f"    - {pin}" for pin in skeleton]
    lines.append("  repo side:")
    lines += [f"    - {pin}" for pin in repo]
    lines.append(f"  {FLEET_CHECKLIST}")
    return "\n".join(lines)


def test_the_tie_test_has_actions_to_check() -> None:
    assert TIED_ACTIONS, (
        "no action was found on both the skeleton and the repo side — the collector's "
        "globs or the uses: pattern have gone stale, and every tie case would vacuously pass"
    )


@pytest.mark.parametrize("action", TIED_ACTIONS)
def test_skeleton_action_pin_tracks_the_repo_major(action: str) -> None:
    skeleton = SKELETON[action]
    repo = REPO[action]
    majors = {pin.major for pin in skeleton + repo}
    assert len(majors) == 1, _drift_message(action, skeleton, repo)


def test_template_only_actions_are_reported_not_asserted(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """An action with no repo-side pin has no major to track — report it, never fail on it."""
    with capsys.disabled():
        if UNTIED_ACTIONS:
            print("\ntemplate-only actions (no repo-side pin to track):")
            for action in UNTIED_ACTIONS:
                for pin in SKELETON[action]:
                    print(f"  - {pin}")
        else:
            print("\ntemplate-only actions (no repo-side pin to track): none")


def test_drift_message_names_both_sides_and_the_fleet_checklist() -> None:
    skeleton = [Pin("actions/checkout", "v6", "templates/example.yml", "skeleton template")]
    repo = [Pin("actions/checkout", "v7", ".github/workflows/ci.yml", "repo workflow")]
    message = _drift_message("actions/checkout", skeleton, repo)
    assert "actions/checkout" in message
    assert "templates/example.yml: actions/checkout@v6" in message
    assert ".github/workflows/ci.yml: actions/checkout@v7" in message
    assert FLEET_CHECKLIST in message


def test_semantic_flywheel_refs_and_local_actions_are_out_of_scope() -> None:
    assert SELF_REF_PREFIX not in set(SKELETON) | set(REPO)
    collected = {pin.action for pin in _skeleton_pins() + _repo_pins()}
    assert not [action for action in collected if action.startswith(SELF_REF_PREFIX)], (
        "release-version pins and the contract floor are semantic; humans move them"
    )
    assert not [action for action in collected if action.startswith("./")]


def test_no_framework_reference_is_pinned_to_main() -> None:
    """Checklist row 4.2: adopter-facing framework refs ride the release tag, never `@main`."""
    main_ref = re.compile(re.escape(SELF_REF_PREFIX) + r"\S*@main\b")
    offenders = [
        f"{path.relative_to(REPO_ROOT)}:{lineno}: {line.strip()}"
        for path in sorted((TEMPLATE_ROOT / "github_workflows").rglob("*"))
        if path.is_file()
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if main_ref.search(line)
    ]
    assert not offenders, "framework references pinned to @main:\n" + "\n".join(offenders)
