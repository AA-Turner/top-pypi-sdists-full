"""Require version bumps when shipped, versioned skill text changes in a PR."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

import frontmatter
import yaml

SKILL_ROOTS = (
    "src/methodology_framework/templates/claude_skills",
    "src/methodology_framework/templates/agents_skills",
    ".claude/skills",
    ".agents/skills",
)
VERSION_KEY = "flywheel-skill-version"


def _git(repo_root: Path, *args: str) -> bytes:
    try:
        return subprocess.check_output(["git", *args], cwd=repo_root, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError as exc:
        detail = os.fsdecode(exc.stderr).strip()
        raise ValueError(f"git {' '.join(args)} failed{f': {detail}' if detail else ''}") from exc


def _version(text: bytes) -> str | None:
    metadata = frontmatter.loads(text.decode("utf-8")).metadata.get("metadata")
    if not isinstance(metadata, dict) or VERSION_KEY not in metadata:
        return None
    version = metadata[VERSION_KEY]
    if not isinstance(version, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", version):
        raise ValueError(f"metadata.{VERSION_KEY} must be a dotted-integer version")
    return version


def _version_tuple(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def check_pr(repo_root: Path, base_ref: str, head_ref: str) -> list[str]:
    """Return version violations for modified skill files in the PR's three-dot diff."""
    base = _git(repo_root, "rev-parse", "--verify", "--end-of-options", f"{base_ref}^{{commit}}")
    head = _git(repo_root, "rev-parse", "--verify", "--end-of-options", f"{head_ref}^{{commit}}")
    head_sha = head.decode("ascii").strip()
    merge_base = _git(repo_root, "merge-base", base.decode("ascii").strip(), head_sha)
    merge_base_sha = merge_base.decode("ascii").strip()
    paths = _git(
        repo_root,
        "diff",
        "--name-only",
        "-z",
        "--diff-filter=MT",
        "--no-renames",
        merge_base_sha,
        head_sha,
        "--",
        *SKILL_ROOTS,
    )
    findings = []
    for path in map(os.fsdecode, paths.split(b"\0")):
        if not path.endswith("/SKILL.md"):
            continue
        before = _git(repo_root, "show", f"{merge_base_sha}:{path}")
        after = _git(repo_root, "show", f"{head_sha}:{path}")
        if before == after:
            continue
        try:
            old_version = _version(before)
            new_version = _version(after)
            if old_version is None:
                continue
            if new_version is not None and _version_tuple(new_version) > _version_tuple(
                old_version
            ):
                continue
        except (ValueError, yaml.YAMLError) as exc:
            findings.append(f"{path}: {exc}")
            continue
        findings.append(
            f"{path}: text changed; metadata.{VERSION_KEY} must increase from {old_version} "
            f"(found {new_version if new_version is not None else 'no version'})"
        )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--base-ref", required=True)
    parser.add_argument("--head-ref", default="HEAD")
    args = parser.parse_args(argv)
    try:
        findings = check_pr(args.repo_root, args.base_ref, args.head_ref)
    except (OSError, ValueError) as exc:
        findings = [str(exc)]
    for finding in findings:
        print(f"skill version check: {finding}", file=sys.stderr)
    return int(bool(findings))


if __name__ == "__main__":
    sys.exit(main())
