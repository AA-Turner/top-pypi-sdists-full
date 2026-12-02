"""Render the router as a repo Agent Skill.

``render_router_skill`` turns the parameterized router body and a repo's
playbook bindings into the two files of the managed skill folder
``.agents/skills/flywheel-router-<repo name>/``:

* ``SKILL.md`` — Agent Skills frontmatter (``name``, ``description``,
  ``metadata``) followed by the rendered router from its first ``# `` heading.
* ``references/CHANGELOG.md`` — the router's version history, reference only.

CLI::

    python -m methodology_framework.router_skill \\
        --body src/methodology_framework/playbooks/router-base.body.md \\
        --bindings .flywheel/playbook-bindings.yml --repo-root . [--check]

``--check`` writes nothing and exits 1 naming every path that is missing or
differs from a fresh render; line endings are not compared.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

from methodology_framework.build_playbook import (
    FRONTMATTER_RE,
    BindingConfigError,
    extract_bindings,
    extract_version,
    find_unreplaced,
    substitute,
)

SKILLS_DIR = ".agents/skills"
SKILL_NAME_PREFIX = "flywheel-router-"
SKILL_NAME_MAX_LENGTH = 64
SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REQUIRED_BINDINGS = ("REPO", "PROJECT_KEY", "PLAYBOOK_ID")

DESCRIPTION_TEMPLATE = (
    "Flywheel router for {repo} (Jira project {project_key}). Picks up a ticket "
    "that reached Ready for AI agent, scopes it against its story file and "
    "implements it through to a pull request. Use when a pickup automation or a "
    "prompt tells you to invoke this skill, or names a {project_key} ticket to "
    "pick up."
)

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def skill_name(repo: str) -> str:
    """Return ``flywheel-router-<normalized repo basename>`` for *repo*.

    Raises ``ValueError`` naming *repo* when no valid Agent Skill name results.
    """
    basename = repo.rsplit("/", 1)[-1]
    normalized = _NON_ALNUM_RE.sub("-", basename.lower()).strip("-")
    if not normalized:
        raise ValueError(f"Cannot derive a router skill name from repo {repo!r}: empty name")
    name = f"{SKILL_NAME_PREFIX}{normalized}"
    if len(name) > SKILL_NAME_MAX_LENGTH:
        raise ValueError(
            f"Router skill name for repo {repo!r} is {len(name)} characters "
            f"(max {SKILL_NAME_MAX_LENGTH}): {name}"
        )
    if not SKILL_NAME_RE.match(name):
        raise ValueError(f"Router skill name for repo {repo!r} is not valid: {name}")
    return name


def skill_paths(repo: str) -> tuple[str, str]:
    """Return the repo-relative ``SKILL.md`` and changelog paths for *repo*."""
    folder = f"{SKILLS_DIR}/{skill_name(repo)}"
    return f"{folder}/SKILL.md", f"{folder}/references/CHANGELOG.md"


def _finish(text: str) -> str:
    return text.replace("\r\n", "\n").rstrip("\n") + "\n"


def _router_from_first_heading(rendered: str) -> str:
    fm_match = FRONTMATTER_RE.match(rendered)
    rest = rendered[fm_match.end() :] if fm_match else rendered
    lines = rest.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if line.startswith("# "):
            return "".join(lines[index:])
    raise ValueError("Router body has no '# ' heading to start the skill at")


def _changelog_entries(rendered: str) -> list[str]:
    fm_match = FRONTMATTER_RE.match(rendered)
    if not fm_match:
        return []
    frontmatter = yaml.safe_load(fm_match.group(1)) or {}
    entries = frontmatter.get("changelog") or []
    if not isinstance(entries, list):
        raise ValueError("Router body frontmatter 'changelog' must be a list")
    return [" ".join(str(entry).split()) for entry in entries]


def render_router_skill(body: str, bindings: dict[str, str]) -> dict[str, str]:
    """Render the router skill; return ``{repo-relative path: file content}``."""
    missing = [key for key in REQUIRED_BINDINGS if not bindings.get(key)]
    if missing:
        raise ValueError(f"Missing playbook binding(s) for the router skill: {', '.join(missing)}")
    body = body.replace("\r\n", "\n")
    version = extract_version(body)
    if not version:
        raise ValueError("Router body frontmatter has no version")

    repo = bindings["REPO"]
    project_key = bindings["PROJECT_KEY"]
    name = skill_name(repo)
    skill_path, changelog_path = skill_paths(repo)

    rendered = substitute(body, {**bindings, "VERSION": version})

    description = DESCRIPTION_TEMPLATE.format(repo=repo, project_key=project_key)
    frontmatter = (
        "---\n"
        f"name: {name}\n"
        f"description: {json.dumps(description, ensure_ascii=False)}\n"
        "metadata:\n"
        f"  flywheel-playbook-id: {json.dumps(bindings['PLAYBOOK_ID'], ensure_ascii=False)}\n"
        f"  flywheel-router-version: {json.dumps(version)}\n"
        "---\n\n"
    )
    skill = _finish(frontmatter + _router_from_first_heading(rendered))

    bullets = "".join(f"- {entry}\n" for entry in _changelog_entries(rendered))
    changelog = _finish(
        f"# {name} changelog\n\n"
        "Reference only: the router's version history, copied from its body "
        "frontmatter; the instructions are in `../SKILL.md`.\n\n" + bullets
    )

    files = {skill_path: skill, changelog_path: changelog}
    for path, content in files.items():
        unreplaced = find_unreplaced(content)
        if unreplaced:
            raise ValueError(
                f"Unreplaced binding token(s) in {path}: {', '.join(sorted(set(unreplaced)))}"
            )
    return files


def _skill_file_path(repo_root: Path, rel: str) -> Path:
    """Return ``repo_root / rel`` after proving *rel* is a router skill path inside *repo_root*."""
    candidate = Path(rel)
    root = repo_root.resolve(strict=False)
    resolved = (root / candidate).resolve(strict=False)
    if (
        candidate.is_absolute()
        or ".." in candidate.parts
        or not rel.startswith(f"{SKILLS_DIR}/{SKILL_NAME_PREFIX}")
        or not resolved.is_relative_to(root / SKILLS_DIR)
    ):
        raise ValueError(f"Router skill path is not inside {root / SKILLS_DIR}: {rel!r}")
    return resolved


def write_router_skill(files: dict[str, str], repo_root: Path) -> list[str]:
    """Write *files* under *repo_root*; return the relative paths written."""
    for rel, content in files.items():
        dest = _skill_file_path(repo_root, rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8", newline="\n")
    return list(files)


def stale_router_skill_paths(files: dict[str, str], repo_root: Path) -> list[str]:
    """Return a message for every path in *files* that is missing or differs on disk."""
    problems: list[str] = []
    for rel, content in files.items():
        dest = _skill_file_path(repo_root, rel)
        if not dest.is_file():
            problems.append(f"missing: {rel}")
            continue
        try:
            on_disk = dest.read_bytes().decode("utf-8").replace("\r\n", "\n")
        except UnicodeDecodeError:
            on_disk = None
        if on_disk != content:
            problems.append(f"differs from a fresh render: {rel}")
    return problems


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m methodology_framework.router_skill",
        description="Render the router as the repo skill .agents/skills/flywheel-router-<repo>/.",
    )
    parser.add_argument("--body", required=True, help="Path to the parameterized router body")
    parser.add_argument(
        "--bindings", required=True, help="Path to the YAML file with top-level playbook_bindings:"
    )
    parser.add_argument("--repo-root", required=True, help="Repository root to write under")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Write nothing; exit 1 naming every path missing or differing from a fresh render",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    body_path = Path(args.body)
    bindings_path = Path(args.bindings)
    repo_root = Path(args.repo_root)
    for label, path in (("Body", body_path), ("Bindings", bindings_path)):
        if not path.is_file():
            print(f"ERROR: {label} file not found: {path}", file=sys.stderr)
            return 1
    try:
        bindings = extract_bindings(bindings_path.read_text(encoding="utf-8"))
        files = render_router_skill(body_path.read_text(encoding="utf-8"), bindings)
    except (BindingConfigError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.check:
        problems = stale_router_skill_paths(files, repo_root)
        for problem in problems:
            print(problem, file=sys.stderr)
        if problems:
            print(
                "Router skill is stale; re-run without --check to regenerate it.", file=sys.stderr
            )
            return 1
        print("OK: router skill matches a fresh render.")
        return 0

    for rel in write_router_skill(files, repo_root):
        print(f"Wrote {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
