"""Check PR changes for test-folder separation without running any tests."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

from methodology_framework.build_playbook import TestStoryConfig, extract_test_story_config
from methodology_framework.check_story_lint import BINDINGS_PATH, listed_file_bullets
from methodology_framework.pr_story_guard import (
    is_exception_a_removal,
    path_is_within,
    resolve_pr_story,
)
from methodology_framework.story_model import DEFAULT_STORIES_DIR
from methodology_framework.story_parser import parse_story_file

CHECK_OFF = "test-folder PR check is off"


@dataclass(frozen=True)
class _Change:
    paths: tuple[str, ...]
    status: bytes
    old_mode: bytes
    new_mode: bytes
    old_blob: bytes
    new_blob: bytes


def _git(repo_root: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=repo_root, stderr=subprocess.PIPE)


def _changes(repo_root: Path, base_ref: str, head_ref: str) -> list[_Change]:
    fields = iter(
        _git(
            repo_root,
            "diff",
            "--raw",
            "-z",
            "--no-abbrev",
            "--find-renames",
            "--ignore-submodules=none",
            "--end-of-options",
            f"{base_ref}...{head_ref}",
            "--",
        )
        .removesuffix(b"\0")
        .split(b"\0")
    )
    changes = []
    for header in fields:
        if not header:
            continue
        old_mode, new_mode, old_blob, new_blob, status = header.removeprefix(b":").split()
        paths: tuple[str, ...] = (os.fsdecode(next(fields)),)
        if status.startswith((b"R", b"C")):
            paths += (os.fsdecode(next(fields)),)
        changes.append(_Change(paths, status, old_mode, new_mode, old_blob, new_blob))
    return changes


def _contained_directory(repo_root: Path, relative: str, setting: str) -> Path:
    if path_is_within(relative, "."):
        path = (repo_root / relative).resolve()
        if path.is_relative_to(repo_root):
            return path
    raise ValueError(f"{setting} must resolve to a directory inside the repository")


def _config(repo_root: Path) -> TestStoryConfig:
    try:
        text = (repo_root / BINDINGS_PATH).read_text(encoding="utf-8")
    except FileNotFoundError:
        return TestStoryConfig("off")
    return extract_test_story_config(text)


def _feature_removal(repo_root: Path, change: _Change, name: str, slug: str) -> bool:
    if (
        change.status != b"M"
        or change.old_mode != change.new_mode
        or change.old_mode not in (b"100644", b"100755")
    ):
        return False
    try:
        before = _git(repo_root, "cat-file", "blob", change.old_blob.decode()).decode("utf-8")
        after = _git(repo_root, "cat-file", "blob", change.new_blob.decode()).decode("utf-8")
    except UnicodeDecodeError:
        return False
    return is_exception_a_removal(before, after, scenario_name=name, story_slug=slug)


def check_pr(
    repo_root: Path, stories_dir: str, base_ref: str, head_ref: str, pr_title: str
) -> list[str]:
    """Return findings for the PR's merge-base-to-head diff."""
    repo_root = repo_root.resolve()
    config = _config(repo_root)
    if config.mode == "off":
        print(CHECK_OFF)
        return []

    test_folder = config.test_folder
    assert test_folder is not None
    _contained_directory(repo_root, test_folder, "TEST_FOLDER")
    stories_root = _contained_directory(repo_root, stories_dir, "stories_dir")
    changes = _changes(repo_root, base_ref, head_ref)
    inside: dict[str, _Change] = {}
    has_outside = False
    for change in changes:
        for path in change.paths:
            if path_is_within(path, stories_dir):
                continue
            if path_is_within(path, test_folder):
                inside[path] = change
            else:
                has_outside = True
    if not inside:
        return []

    story_path = resolve_pr_story(pr_title, stories_root)
    if story_path is None:
        return [f"{path!r}: no active story resolves from the PR title" for path in sorted(inside)]

    declarations = [
        path for path, _ in listed_file_bullets(story_path.read_text(encoding="utf-8"))
    ]
    undeclared = {
        path
        for path in inside
        if not any(path_is_within(path, declaration) for declaration in declarations)
    }
    if len(inside) == len(undeclared) == 1 and not any(
        path_is_within(p, test_folder) for p in declarations
    ):
        story = parse_story_file(story_path)
        regression = story.regression_test
        path, change = next(iter(inside.items()))
        if (
            regression is not None
            and regression.kind == "scenario"
            and path.endswith(".feature")
            and path_is_within(path, regression.path)
            and path_is_within(regression.path, path)
            and _feature_removal(repo_root, change, regression.name, story.slug)
        ):
            return []

    findings = []
    for path in sorted(inside):
        if path in undeclared:
            findings.append(f"{path!r}: not declared in {story_path.name} (## Files)")
        if has_outside:
            findings.append(f"{path!r}: PR mixes paths inside and outside {test_folder}")
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--stories-dir", default=DEFAULT_STORIES_DIR)
    parser.add_argument("--base-ref", required=True)
    parser.add_argument("--head-ref", default="HEAD")
    parser.add_argument("--pr-title", default="")
    args = parser.parse_args(argv)
    try:
        findings = check_pr(
            args.repo_root, args.stories_dir, args.base_ref, args.head_ref, args.pr_title
        )
    except subprocess.CalledProcessError as exc:
        print(f"test-folder PR check: {os.fsdecode(exc.stderr).strip()}", file=sys.stderr)
        return 1
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"test-folder PR check: {exc}", file=sys.stderr)
        return 1
    for finding in findings:
        print(f"test-folder PR check: {finding}", file=sys.stderr)
    return int(bool(findings))


if __name__ == "__main__":
    sys.exit(main())
