"""Check local Flywheel wrapper workflow refs for drift."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from methodology_framework.flywheel_workflow_refs import (
    ReleasePolicy,
    check_workflow_refs,
    evaluate_version_freshness,
    fetch_latest_published_release_policy,
    fetch_release_policy,
    format_check_summary,
    format_freshness_failure,
    format_freshness_summary,
    format_live_policy_summary,
    format_mismatch,
    format_packaged_policy_fallback_warning,
    load_packaged_release_policy,
    load_release_policy_file,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate local flywheel wrapper workflow refs against .flywheel/version.",
    )
    parser.add_argument(
        "--repo-root",
        default=".",
        help="Repository root to check. Defaults to the current directory.",
    )
    parser.add_argument(
        "--wrapper-file",
        default="",
        help="Optional repo-relative wrapper file to check instead of all flywheel wrappers.",
    )
    parser.add_argument(
        "--policy-file",
        default="",
        help="Local Flywheel release policy JSON file for tests/offline checks.",
    )
    parser.add_argument(
        "--policy-url",
        default="",
        help=(
            "Explicit Flywheel release policy URL override. Defaults to the policy shipped in "
            "the latest FlywheelIC release on PyPI."
        ),
    )
    parser.add_argument(
        "--packaged-only",
        action="store_true",
        help=(
            "Resolve the release policy from the copy packaged inside the installed "
            "FlywheelIC instead of the latest release on PyPI (for tests and air-gapped "
            "runs). Blind-spot consequence: the pinned version being judged then supplies "
            "the policy it is judged by, so a raised minimum_supported or a newly blocked "
            "version in a later release is invisible and a stale pin can pass green."
        ),
    )
    parser.add_argument(
        "--skip-policy-fetch",
        action="store_true",
        help=(
            "Skip the freshness policy check entirely when no --policy-file or --policy-url "
            "is supplied. Use --packaged-only to still evaluate policy, but against the "
            "packaged copy."
        ),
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

    try:
        repo_root = Path(args.repo_root)
        wrapper_file = Path(args.wrapper_file) if args.wrapper_file else None
        drift_result = check_workflow_refs(repo_root, wrapper_file=wrapper_file)
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    errors: list[str] = []
    if (
        drift_result.mismatches
        or drift_result.version_input_mismatches
        or drift_result.missing_version_inputs
    ):
        errors.append(format_mismatch(drift_result))

    policy: ReleasePolicy
    freshness_result = None
    if args.policy_file:
        try:
            policy = load_release_policy_file(Path(args.policy_file), repo_root=repo_root)
            freshness_result = evaluate_version_freshness(
                drift_result.expected_version,
                policy,
                max_minor_lag=args.max_minor_lag,
            )
        except (FileNotFoundError, ValueError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
    elif args.policy_url:
        try:
            policy = fetch_release_policy(args.policy_url)
            freshness_result = evaluate_version_freshness(
                drift_result.expected_version,
                policy,
                max_minor_lag=args.max_minor_lag,
            )
        except (OSError, ValueError) as exc:
            print(f"ERROR: Could not load Flywheel release policy: {exc}", file=sys.stderr)
            return 1
    elif not args.skip_policy_fetch:
        live_summary = ""
        if args.packaged_only:
            policy_source: ReleasePolicy | None = None
        else:
            try:
                resolution = fetch_latest_published_release_policy()
            except (OSError, ValueError) as exc:
                print(format_packaged_policy_fallback_warning(str(exc)), file=sys.stderr)
                policy_source = None
            else:
                policy_source = resolution.policy
                live_summary = format_live_policy_summary(resolution)

        try:
            policy = load_packaged_release_policy() if policy_source is None else policy_source
            freshness_result = evaluate_version_freshness(
                drift_result.expected_version,
                policy,
                max_minor_lag=args.max_minor_lag,
            )
        except (FileNotFoundError, ValueError) as exc:
            print(f"ERROR: Could not load Flywheel release policy: {exc}", file=sys.stderr)
            return 1
        if live_summary:
            print(live_summary)

    if freshness_result is not None:
        if freshness_result.failures:
            errors.append(format_freshness_failure(freshness_result))
        for warning in freshness_result.warnings:
            print(f"WARNING: {warning}", file=sys.stderr)

    if errors:
        print("\n\n".join(errors), file=sys.stderr)
        return 1

    print(format_check_summary(drift_result))
    if freshness_result is None:
        print("Flywheel version freshness check skipped.")
    else:
        print(format_freshness_summary(freshness_result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
