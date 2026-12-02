"""Validate a Flywheel skeleton in a target repository.

Checks file existence, manifest shape, wrapper version alignment, and
playbook binding health.  Reuses existing validation from
``flywheel_workflow_refs`` and ``build_playbook`` rather than duplicating.

Usage::

    python -m methodology_framework.check_flywheel_skeleton --repo-root /path/to/repo
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from methodology_framework.build_playbook import (
    extract_bindings,
    extract_version,
    find_unreplaced,
    substitute,
)
from methodology_framework.flywheel_skeleton import (
    MANIFEST_PATH,
    SkeletonValidationResult,
    check_manifest_class_b_exclusion,
    check_manifest_shape,
    check_router_skill_files,
    check_skeleton_content,
    check_skeleton_files,
)
from methodology_framework.flywheel_workflow_refs import (
    check_workflow_refs,
    format_mismatch,
)
from methodology_framework.materialize_flywheel_skeleton import _safe_skeleton_path

# The only wrapper allowed to carry no upstream Flywheel ``uses:`` ref: the
# version guard runs entirely locally. Every other wrapper must reference an
# upstream reusable workflow, so a refless one is a real defect.
NO_UPSTREAM_REF_EXEMPTION = "flywheel-version-guard.yml"

# The consumer workflow whose composite action pin is aligned like a wrapper ref.
CONSUMER_MATERIALIZE_FILENAME = "flywheel-materialize.yml"


def _check_workflow_ref_alignment(repo_root: Path) -> list[str]:
    """Reuse workflow-ref checker per wrapper; return error strings on drift.

    Also checks the consumer materialize caller, whose composite action pin is a
    Flywheel ref like every wrapper's workflow pin.

    Checks each wrapper individually so that the single exempt wrapper
    (``flywheel-version-guard.yml``, which legitimately has no upstream ref) is
    skipped by exact filename. Any other wrapper that cannot be checked — no
    upstream ref, unreadable version file — is reported.
    """
    from methodology_framework.flywheel_skeleton import (
        CONSUMER_WORKFLOW_DESTINATIONS,
        WRAPPER_DESTINATIONS,
    )

    consumer_materialize = tuple(
        dest
        for dest in CONSUMER_WORKFLOW_DESTINATIONS
        if Path(dest).name == CONSUMER_MATERIALIZE_FILENAME
    )

    errors: list[str] = []
    for wrapper_rel in (*WRAPPER_DESTINATIONS, *consumer_materialize):
        wrapper_path = repo_root / wrapper_rel
        if not wrapper_path.exists():
            continue
        try:
            result = check_workflow_refs(repo_root, wrapper_file=Path(wrapper_rel))
        except (FileNotFoundError, ValueError) as exc:
            if Path(wrapper_rel).name == NO_UPSTREAM_REF_EXEMPTION:
                continue
            errors.append(f"{wrapper_rel}: workflow-ref check failed: {exc}")
            continue
        if result.mismatches or result.version_input_mismatches or result.missing_version_inputs:
            errors.append(format_mismatch(result))
    return errors


def _check_manifest_path_safety(repo_root: Path) -> list[str]:
    """Validate every manifest ``files`` entry stays strictly inside *repo_root*.

    Mirrors the materializer's deletion-time constraint so a corrupt manifest is
    caught by the checker before the next materialization reads it. Manifest
    absence / shape problems are reported by ``check_manifest_shape``.
    """
    manifest_file = repo_root / MANIFEST_PATH
    if not manifest_file.exists():
        return []

    try:
        data = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []

    if not isinstance(data, dict) or not isinstance(data.get("files"), list):
        return []

    errors: list[str] = []
    for entry in data["files"]:
        if not isinstance(entry, str):
            errors.append(f"{MANIFEST_PATH} 'files' entry is not a string: {entry!r}")
            continue
        try:
            _safe_skeleton_path(repo_root, entry)
        except ValueError as exc:
            errors.append(f"{MANIFEST_PATH} {exc}")
    return errors


def _check_playbook_bindings(repo_root: Path) -> list[str]:
    """Reuse build_playbook --check logic; return error strings on failure."""
    body_path = repo_root / "methodology" / "playbooks" / "router-base.body.md"
    bindings_path = repo_root / ".flywheel" / "playbook-bindings.yml"

    if not body_path.exists():
        return [f"Playbook body not found: {body_path.relative_to(repo_root)}"]
    if not bindings_path.exists():
        return [f"Playbook bindings not found: {bindings_path.relative_to(repo_root)}"]

    try:
        body = body_path.read_text(encoding="utf-8")
        config = bindings_path.read_text(encoding="utf-8")
        bindings = extract_bindings(config)
    except Exception as exc:
        return [f"Failed to read playbook bindings: {exc}"]

    if not bindings:
        return ["No playbook_bindings found in bindings file."]

    version = extract_version(body)
    if version:
        bindings["VERSION"] = version

    result = substitute(body, bindings)
    unreplaced = find_unreplaced(result)
    if unreplaced:
        return [f"Unreplaced playbook tokens: {unreplaced}"]

    return []


def validate_skeleton(repo_root: Path) -> SkeletonValidationResult:
    """Run all skeleton validation checks and return aggregated results."""
    result = SkeletonValidationResult()
    result.missing_files = check_skeleton_files(repo_root)
    result.manifest_errors = (
        check_manifest_shape(repo_root)
        + _check_manifest_path_safety(repo_root)
        + check_manifest_class_b_exclusion(repo_root)
    )
    result.workflow_ref_errors = _check_workflow_ref_alignment(repo_root)
    result.playbook_errors = _check_playbook_bindings(repo_root)
    try:
        result.missing_files += check_router_skill_files(repo_root)
    except ValueError as exc:
        result.playbook_errors.append(f"Router skill: {exc}")
    result.content_errors = check_skeleton_content(repo_root)
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate the Flywheel skeleton in a target repository.",
    )
    parser.add_argument(
        "--repo-root",
        default=".",
        help="Repository root to validate. Defaults to the current directory.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    repo_root = Path(args.repo_root).expanduser().resolve(strict=False)
    if not repo_root.is_dir():
        print(f"ERROR: repo-root is not a directory: {repo_root}", file=sys.stderr)
        return 1

    result = validate_skeleton(repo_root)

    if result.ok:
        print("Flywheel skeleton validation passed: all checks green.")
        return 0

    print("Flywheel skeleton validation FAILED:", file=sys.stderr)
    print(result.format_errors(), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
