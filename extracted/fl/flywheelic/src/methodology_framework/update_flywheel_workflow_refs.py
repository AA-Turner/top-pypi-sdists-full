"""Update local Flywheel wrapper workflow refs to a release version."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from methodology_framework.flywheel_workflow_refs import (
    display_path,
    evaluate_version_freshness,
    fetch_release_policy,
    format_freshness_failure,
    load_packaged_release_policy,
    load_release_policy_file,
    update_workflow_refs,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Update .flywheel/version and local flywheel wrapper workflow refs.",
    )
    parser.add_argument(
        "--version",
        required=True,
        help="Flywheel reusable workflow release ref, for example v0.4.7.",
    )
    parser.add_argument(
        "--repo-root",
        default=".",
        help="Repository root to update. Defaults to the current directory.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print files that would change without writing them.",
    )
    parser.add_argument(
        "--allow-missing",
        action="store_true",
        help="Allow no .github/workflows/flywheel-*.yml wrapper files to exist.",
    )
    parser.add_argument(
        "--policy-file",
        default="",
        help="Local Flywheel release policy JSON file for tests/offline checks.",
    )
    parser.add_argument(
        "--policy-url",
        default="",
        help="Explicit Flywheel release policy URL override. Defaults to packaged policy.",
    )
    parser.add_argument(
        "--skip-policy-check",
        action="store_true",
        help="Skip target-version release policy validation.",
    )
    parser.add_argument(
        "--max-minor-lag",
        type=int,
        default=None,
        help="Override policy max_minor_lag.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    repo_root = Path(args.repo_root)

    if not args.skip_policy_check:
        try:
            if args.policy_file:
                policy = load_release_policy_file(Path(args.policy_file), repo_root=repo_root)
            elif args.policy_url:
                policy = fetch_release_policy(args.policy_url)
            else:
                policy = load_packaged_release_policy()
            freshness_result = evaluate_version_freshness(
                args.version,
                policy,
                max_minor_lag=args.max_minor_lag,
            )
        except (OSError, FileNotFoundError, ValueError) as exc:
            print(f"ERROR: Could not validate Flywheel release policy: {exc}", file=sys.stderr)
            return 1
        if freshness_result.failures:
            print(format_freshness_failure(freshness_result), file=sys.stderr)
            return 1
        for warning in freshness_result.warnings:
            print(f"WARNING: {warning}", file=sys.stderr)

    try:
        result = update_workflow_refs(
            repo_root,
            args.version,
            dry_run=args.dry_run,
            allow_missing=args.allow_missing,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    action = "Would update" if result.dry_run else "Updated"
    if result.changed_files:
        print(f"{action} Flywheel wrapper refs to {result.version}:")
        for changed_file in result.changed_files:
            print(f"  {display_path(changed_file)}")
    else:
        print(f"Flywheel wrapper refs already aligned to {result.version}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
