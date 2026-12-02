"""Fail a PR that merges a story file with default post-execution notes (METH-74).

The changed-file list is supplied by the caller (CI computes it from the PR diff)
and every decision lives in :mod:`methodology_framework.post_exec_gate`, so the
workflow shell only marshals paths.
"""

from __future__ import annotations

import argparse
import dataclasses
import subprocess
import sys
from pathlib import Path

from methodology_framework.post_exec_gate import (
    AC_COVERAGE_FINDING,
    BASE_TARGET_FINDING,
    DEFAULT_BRANCH,
    _branch_name,
    evaluate_feature_branch_closure,
    evaluate_post_exec_gate,
    evaluate_pr_base_against_story_target,
    feature_branch_slug,
)
from methodology_framework.story_model import DEFAULT_STORIES_DIR


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Fail when a story file changed in this PR carries the unmodified template "
            "post-execution-notes block and the PR is the story's closure artifact."
        ),
    )
    parser.add_argument(
        "--repo-root",
        default=".",
        help="Repository root the changed paths are relative to. Defaults to the CWD.",
    )
    parser.add_argument(
        "--changed-files-from",
        default="",
        help=(
            "File holding the PR's changed paths, one per line. '-' reads stdin. "
            "Repeatable --changed-file arguments are appended to this list."
        ),
    )
    parser.add_argument(
        "--changed-file",
        action="append",
        default=[],
        dest="changed_files",
        help="A single changed path, repeatable.",
    )
    parser.add_argument(
        "--base-ref",
        default="",
        help=(
            "Git ref the PR merges into (e.g. 'origin/main'). When given, each changed "
            "story's base version is read with `git show <ref>:<path>` so the gate can "
            "recognize a notes writeback on an already-keyed story as that story's "
            "closure, and the PR base is checked against the titled story's derived target. "
            "Omitted, only the PR-wide shape rule applies."
        ),
    )
    parser.add_argument(
        "--head-ref",
        default="",
        help=(
            "Branch name the PR merges from (e.g. 'fb/my-epic'). With a base ref naming "
            "the default branch, an 'fb/<slug>' head puts the gate in feature-branch "
            "closure mode: it judges epic <slug>'s member stories instead of this PR's "
            "changed files."
        ),
    )
    parser.add_argument(
        "--pr-title",
        default="",
        help=(
            "The PR's title. In feature-branch closure mode it must be the epic's Jira "
            "key alone, so the adopter's epic-close automation fires on it."
        ),
    )
    parser.add_argument(
        "--default-branch",
        default=DEFAULT_BRANCH,
        help=(
            "The repository's default branch name. Feature-branch closure mode only "
            f"activates on a PR into it. Defaults to {DEFAULT_BRANCH}."
        ),
    )
    parser.add_argument(
        "--stories-dir",
        default=DEFAULT_STORIES_DIR,
        help=f"Repo-relative stories root. Defaults to {DEFAULT_STORIES_DIR}.",
    )
    return parser


def _read_changed_paths(args: argparse.Namespace) -> list[str]:
    paths: list[str] = []
    source = str(args.changed_files_from)
    if source == "-":
        paths.extend(sys.stdin.read().splitlines())
    elif source:
        paths.extend(Path(source).read_text(encoding="utf-8").splitlines())
    paths.extend(str(path) for path in args.changed_files)
    return [path.strip() for path in paths if path.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    repo_root = Path(args.repo_root)
    try:
        changed_paths = _read_changed_paths(args)
    except OSError as exc:
        print(f"ERROR: could not read the changed-file list: {exc}", file=sys.stderr)
        return 1

    def read_content(rel_path: str) -> str | None:
        try:
            return (repo_root / rel_path).read_text(encoding="utf-8")
        except OSError:
            return None

    base_ref = str(args.base_ref)

    def read_at(ref: str, rel_path: str) -> str | None:
        """The file's content on *ref*, or None when it is not there."""
        completed = subprocess.run(
            ["git", "-C", str(repo_root), "show", f"{ref}:{rel_path}"],
            capture_output=True,
            text=True,
            check=False,
        )
        return completed.stdout if completed.returncode == 0 else None

    def read_base_content(rel_path: str) -> str | None:
        return read_at(base_ref, rel_path)

    default_branch = _branch_name(str(args.default_branch))

    def read_default_branch_content(rel_path: str) -> str | None:
        return read_at(f"origin/{default_branch}", rel_path)

    into_feature_branch = _branch_name(base_ref).startswith("fb/")

    slug = feature_branch_slug(str(args.head_ref), base_ref, str(args.default_branch))
    if slug is not None:
        result = evaluate_feature_branch_closure(
            slug,
            str(args.pr_title),
            stories_root=repo_root / str(args.stories_dir),
        )
    else:
        result = evaluate_post_exec_gate(
            changed_paths,
            read_content,
            stories_dir=str(args.stories_dir),
            read_base_content=read_base_content if base_ref else None,
            read_default_branch_content=(
                read_default_branch_content if into_feature_branch else None
            ),
        )
        for path in result.default_branch_identical:
            print(
                f"{path}: identical to {default_branch} — default-branch content "
                "arriving on the FB, not judged"
            )
        if base_ref:
            target = evaluate_pr_base_against_story_target(
                str(args.pr_title),
                base_ref,
                str(args.default_branch),
                stories_root=repo_root / str(args.stories_dir),
            )
            result = dataclasses.replace(
                result,
                findings=result.findings + target.findings,
                evaluated=result.evaluated
                + tuple(p for p in target.evaluated if p not in result.evaluated),
                closure_shaped=result.closure_shaped or target.closure_shaped,
            )
    if not result.ok:
        first = result.findings[0]
        if result.feature_branch_mode:
            print(f"::error::{first.path}: feature-branch epic {result.fb_slug} is not closed")
        elif first.kind == BASE_TARGET_FINDING:
            print(f"::error::{first.path}: PR base does not match the story's target")
        elif first.kind == AC_COVERAGE_FINDING:
            print(f"::error::{first.path}: scoping block does not map every acceptance criterion")
        else:
            print(f"::error::{first.path}: default post-execution notes in a closure PR")
        print(result.format_failure(), file=sys.stderr)
        return 1

    print(result.format_summary())
    return 0


if __name__ == "__main__":
    sys.exit(main())
