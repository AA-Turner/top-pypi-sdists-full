"""Warn when the default-branch ruleset requires only the skeleton's own checks.

The router's ``first_pass_ci`` reads "every required check is ``success``" as
"CI passed". A required set naming only the skeleton's checks (``story-lint``,
``post-exec-gate``) gives that reading no product CI, and nothing would say so.
This CLI prints one line per materialize run: the adopter and skeleton counts
when the set holds a check the skeleton did not produce, a ``::warning::`` when
it holds none, and a different ``::warning::`` when the set could not be read.
It always exits 0: which checks an adopter requires is the adopter's decision.

Usage::

    python -m methodology_framework.check_required_check_adequacy --repo owner/name
"""

from __future__ import annotations

import argparse
import logging
import os
import sys

from methodology_framework.ci_annotations import emit_annotation
from methodology_framework.populate_acus import build_github_fetcher
from methodology_framework.required_checks import required_check_names

SKELETON_CHECK_JOBS = frozenset({"story-lint", "post-exec-gate"})

_SEGMENT_SEPARATOR = " / "


def classify(required: frozenset[str]) -> tuple[frozenset[str], frozenset[str]]:
    """Split *required* into ``(skeleton, adopter)`` contexts.

    A context is skeleton when its leading segment — the text before the first
    `` / ``, or the whole context without one — is in ``SKELETON_CHECK_JOBS``.
    """
    skeleton = frozenset(
        context
        for context in required
        if context.split(_SEGMENT_SEPARATOR, 1)[0] in SKELETON_CHECK_JOBS
    )
    return skeleton, required - skeleton


def _names(contexts: frozenset[str]) -> str:
    return ", ".join(sorted(contexts))


def report(repo: str, required: frozenset[str] | None) -> None:
    """Print the one line describing *repo*'s required check set."""
    skeleton, adopter = classify(required) if required else (frozenset(), frozenset())
    if adopter:
        print(
            f"required checks: {len(adopter)} adopter ({_names(adopter)}), "
            f"{len(skeleton)} skeleton",
            flush=True,
        )
    elif skeleton:
        emit_annotation(
            "::warning::the default-branch ruleset requires only the skeleton's checks "
            f"({_names(skeleton)}) — the router's first_pass_ci sees no product CI; add the "
            "repo's own CI lane to the required set (checklist row 2.6a)"
        )
    else:
        emit_annotation(
            f"::warning::could not read the required check set of {repo} (token lacks "
            "administration:read, or no active ruleset covers the default branch) — "
            "first_pass_ci cannot be trusted until it can"
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Report whether the default-branch ruleset requires a check the Flywheel "
            "skeleton did not produce. Reads GH_TOKEN. Always exits 0."
        ),
    )
    parser.add_argument(
        "--repo",
        default=os.environ.get("GITHUB_REPOSITORY", ""),
        help="owner/name (default: $GITHUB_REPOSITORY)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    repo = args.repo.strip()

    required: frozenset[str] | None = None
    if repo:
        try:
            fetch = build_github_fetcher(os.environ.get("GH_TOKEN", ""))
            required = required_check_names(repo, fetch)
        except Exception as exc:  # never fail the materialize on this check
            logging.getLogger(__name__).info("required check set read failed: %s", exc)
            required = None

    report(repo or "<no --repo or $GITHUB_REPOSITORY>", required)
    return 0


if __name__ == "__main__":
    sys.exit(main())
