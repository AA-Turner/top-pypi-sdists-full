"""Warn about workflows whose ``pull_request`` trigger never fires into ``fb/<slug>``.

A ruleset can require a check on ``fb/**`` PRs; it cannot make the workflow that
produces it run. This CLI names each such workflow as a ``::warning::``
annotation and, when ``GITHUB_STEP_SUMMARY`` is set, appends a
``### Workflow trigger warnings`` section. It always exits 0: the workflows are
the adopter's, and the condition only matters at the first FB epic.

Usage::

    python -m methodology_framework.check_workflow_pr_filters --repo-root .
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

from methodology_framework.ci_annotations import emit_annotation, flatten_lines
from methodology_framework.flywheel_skeleton import check_workflow_pr_filters

SUMMARY_HEADING = "### Workflow trigger warnings"


def _summary_section(findings: list[str]) -> str:
    lines = ["", SUMMARY_HEADING, ""]
    if findings:
        lines.extend(f"- `{flatten_lines(finding)}`" for finding in findings)
    else:
        lines.append("none")
    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Warn about workflows whose pull_request trigger never fires on a PR into "
            "fb/<slug>. Always exits 0."
        ),
    )
    parser.add_argument(
        "--repo-root",
        default=".",
        help="Repository root to scan. Defaults to the current directory.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    try:
        findings = check_workflow_pr_filters(Path(args.repo_root).expanduser())
    except Exception as exc:  # never fail the materialize on this check
        emit_annotation(f"::warning::workflow pull_request filter check did not run: {exc}")
        findings = []

    for finding in findings:
        emit_annotation(f"::warning::{finding}")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        try:
            with open(summary_path, "a", encoding="utf-8") as fh:
                fh.write(_summary_section(findings))
        except OSError as exc:
            emit_annotation(f"::warning::could not append to GITHUB_STEP_SUMMARY: {exc}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
