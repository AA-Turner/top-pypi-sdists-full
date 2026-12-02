"""Stamp Flywheel release/version artifacts from one release version."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path

from methodology_framework.doc_version_literals import (
    STAMPED_DOC_FILES,
    stamp_doc_versions,
)
from methodology_framework.flywheel_workflow_refs import (
    display_path,
    normalize_version_ref,
    stamp_workflow_version,
)

PROJECT_VERSION_RE = re.compile(r"^(?P<indent>\s*)version\s*=")

PYPROJECT_FILE = Path("pyproject.toml")
VERSION_FILE = Path(".flywheel") / "version"
RELEASE_POLICY_FILE = Path(".flywheel") / "release-policy.json"
PACKAGED_RELEASE_POLICY_FILE = (
    Path("src") / "methodology_framework" / "release_policy" / "release-policy.json"
)
TEMPLATE_VERSION_FILE = (
    Path("src") / "methodology_framework" / "templates" / ".flywheel" / "version"
)
WRAPPER_TEMPLATE_DIR = (
    Path("src") / "methodology_framework" / "templates" / "github_workflows" / "wrappers"
)
CONSUMER_MATERIALIZE_TEMPLATE = (
    Path("src")
    / "methodology_framework"
    / "templates"
    / "github_workflows"
    / "consumer"
    / "flywheel-materialize.yml"
)
ONBOARDING_DECK_FILE = (
    Path("src") / "methodology_framework" / "templates" / "docs" / "Flywheel_Onboarding.pptx"
)
_SLIDE_XML_RE = re.compile(r"^ppt/slides/slide\d+\.xml$")
_SLIDE_TEXT_RUN_RE = re.compile(r"<a:t(?:\s[^>]*)?>(.*?)</a:t>", re.DOTALL)
DECK_RULE = "methodology/followups.md § 'Retro 2026-10-20 follow-ups (first clean run)'"


@dataclass(frozen=True)
class PreparedRelease:
    """Result of stamping release artifacts."""

    package_version: str
    version_ref: str
    changed_files: tuple[Path, ...]


def normalize_package_version(version: str) -> tuple[str, str]:
    """Return ``(package_version, version_ref)`` for a stable release version."""
    stripped = version.strip()
    version_ref = stripped if stripped.startswith("v") else f"v{stripped}"
    normalized_ref = normalize_version_ref(version_ref)
    return normalized_ref.removeprefix("v"), normalized_ref


def _write_if_changed(
    repo_root: Path, relative_path: Path, text: str, changed: list[Path]
) -> None:
    path = repo_root / relative_path
    original = path.read_text(encoding="utf-8") if path.exists() else None
    if original != text:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        changed.append(relative_path)


def _replace_project_version(pyproject_text: str, package_version: str) -> str:
    lines = pyproject_text.splitlines(keepends=True)
    in_project = False
    replaced = False
    updated: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_project = stripped == "[project]"
        if in_project and PROJECT_VERSION_RE.match(line):
            newline = "\r\n" if line.endswith("\r\n") else "\n" if line.endswith("\n") else ""
            indent = PROJECT_VERSION_RE.match(line)
            prefix = indent.group("indent") if indent else ""
            updated.append(f'{prefix}version = "{package_version}"{newline}')
            replaced = True
        else:
            updated.append(line)

    if not replaced:
        raise ValueError("pyproject.toml is missing [project].version")
    return "".join(updated)


def _stamp_release_policy(text: str, version_ref: str) -> str:
    data: object = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("Release policy must be a JSON object.")
    if "latest" not in data:
        raise ValueError("Release policy missing required field: latest")
    if "minimum_supported" not in data:
        raise ValueError("Release policy missing required field: minimum_supported")
    data["latest"] = version_ref
    # `minimum_supported` is deliberately NOT stamped. Floor moves are policy
    # decisions carried by their own stories (a raise requires the contract-smoke
    # leg re-pin and an operator decision — METH-54/62), never release mechanics.
    # Stamping floor=latest here fails every not-yet-upgraded adopter's version
    # guard the moment the wheel publishes (caught by the METH-54 tie test at the
    # v0.12.0 cut, 2026-08-19). The field is validated above so guards can rely
    # on its presence; its value belongs to the operator.
    return f"{json.dumps(data, indent=2)}\n"


def _deck_slide_texts(deck_path: Path) -> list[str]:
    """Return each slide's text: its ``<a:t>`` runs concatenated, entities unescaped."""
    with zipfile.ZipFile(deck_path) as deck:
        names = sorted(name for name in deck.namelist() if _SLIDE_XML_RE.match(name))
        return [
            html.unescape("".join(_SLIDE_TEXT_RUN_RE.findall(deck.read(name).decode("utf-8"))))
            for name in names
        ]


def check_onboarding_deck(repo_root: Path, version_ref: str) -> None:
    """Raise ``ValueError`` unless a slide of the onboarding deck names *version_ref*.

    The deck is updated in the release's own PR, so the rule is enforced here,
    at prepare time, rather than by a test on ``main``.
    """
    deck_path = repo_root / ONBOARDING_DECK_FILE
    if not deck_path.exists():
        raise FileNotFoundError(f"Missing Flywheel onboarding deck: {ONBOARDING_DECK_FILE}")
    needle = f"What's New in {version_ref}"
    texts = [text.replace("\u2019", "'") for text in _deck_slide_texts(deck_path)]
    if not any(needle in text for text in texts):
        raise ValueError(
            f"onboarding deck does not name {version_ref} — update docs 'What's New' and "
            f"'Picking Up' slides before preparing the release (rule: {DECK_RULE})"
        )


def prepare_release(repo_root: Path, version: str) -> PreparedRelease:
    """Stamp Flywheel release artifacts under ``repo_root``."""
    root = repo_root.resolve(strict=False)
    package_version, version_ref = normalize_package_version(version)
    check_onboarding_deck(root, version_ref)
    changed: list[Path] = []

    pyproject_path = root / PYPROJECT_FILE
    pyproject_text = pyproject_path.read_text(encoding="utf-8")
    _write_if_changed(
        root,
        PYPROJECT_FILE,
        _replace_project_version(pyproject_text, package_version),
        changed,
    )

    _write_if_changed(root, VERSION_FILE, f"{version_ref}\n", changed)
    _write_if_changed(root, TEMPLATE_VERSION_FILE, f"{version_ref}\n", changed)

    for policy_file in (RELEASE_POLICY_FILE, PACKAGED_RELEASE_POLICY_FILE):
        policy_text = (root / policy_file).read_text(encoding="utf-8")
        _write_if_changed(
            root,
            policy_file,
            _stamp_release_policy(policy_text, version_ref),
            changed,
        )

    wrappers_dir = root / WRAPPER_TEMPLATE_DIR
    if not wrappers_dir.exists():
        raise FileNotFoundError(
            f"Missing Flywheel wrapper template directory: {WRAPPER_TEMPLATE_DIR}"
        )
    for wrapper_path in sorted(wrappers_dir.glob("flywheel-*.yml")):
        relative = wrapper_path.relative_to(root)
        text = wrapper_path.read_text(encoding="utf-8")
        _write_if_changed(
            root,
            relative,
            stamp_workflow_version(text, version_ref),
            changed,
        )

    materialize_path = root / CONSUMER_MATERIALIZE_TEMPLATE
    if not materialize_path.exists():
        raise FileNotFoundError(
            f"Missing Flywheel consumer materialize template: {CONSUMER_MATERIALIZE_TEMPLATE}"
        )
    _write_if_changed(
        root,
        CONSUMER_MATERIALIZE_TEMPLATE,
        stamp_doc_versions(materialize_path.read_text(encoding="utf-8"), version_ref),
        changed,
    )

    for doc_file in STAMPED_DOC_FILES:
        doc_path = root / doc_file
        if not doc_path.exists():
            raise FileNotFoundError(f"Missing Flywheel adopter-facing doc: {doc_file}")
        doc_text = doc_path.read_text(encoding="utf-8")
        _write_if_changed(
            root,
            doc_file,
            stamp_doc_versions(doc_text, version_ref),
            changed,
        )

    return PreparedRelease(
        package_version=package_version,
        version_ref=version_ref,
        changed_files=tuple(changed),
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Prepare Flywheel release artifacts from one stable version.",
    )
    parser.add_argument(
        "--version",
        required=True,
        help="Stable Flywheel package version, for example 0.4.15 or v0.4.15.",
    )
    parser.add_argument(
        "--repo-root",
        default=".",
        help="Repository root to stamp. Defaults to the current directory.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = prepare_release(Path(args.repo_root), args.version)
    except (FileNotFoundError, ValueError, json.JSONDecodeError, zipfile.BadZipFile) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if result.changed_files:
        print(f"Prepared Flywheel release {result.version_ref}:")
        for changed_file in result.changed_files:
            print(f"  {display_path(changed_file)}")
    else:
        print(f"Flywheel release artifacts already stamped for {result.version_ref}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
