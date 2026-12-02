"""Render the shared story-authoring rules into both story-authoring skills.

`templates/shared-story-authoring-rules.md` is the one source of the rules that
`flywheel-story-set-author` and `flywheel-story-author` share. Each skill template
carries it between two marker lines; this module re-renders that block into the
package templates and Flywheel's in-repo copies, or (`--check`) reports the files
that differ from a fresh render.

    python -m methodology_framework.story_author_skills --repo-root . [--check]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

TEMPLATES_ROOT = Path(__file__).resolve().parent / "templates"
RULES_PATH = TEMPLATES_ROOT / "shared-story-authoring-rules.md"

BEGIN_MARKER = "<!-- flywheel-shared-authoring-rules: begin -->"
END_MARKER = "<!-- flywheel-shared-authoring-rules: end -->"

SKILL_COPIES: dict[str, str] = {
    "agents_skills/flywheel-story-set-author/SKILL.md": (
        ".agents/skills/flywheel-story-set-author/SKILL.md"
    ),
    "claude_skills/flywheel-story-author/SKILL.md": (
        ".claude/skills/flywheel-story-author/SKILL.md"
    ),
}


def _marker_index(lines: list[str], marker: str) -> int:
    found = [i for i, line in enumerate(lines) if line.rstrip("\r\n") == marker]
    if not found:
        raise ValueError(f"skill has no marker line {marker!r}")
    if len(found) > 1:
        raise ValueError(f"skill has the marker line {marker!r} {len(found)} times")
    return found[0]


def render_skill(skill_text: str, rules: str) -> str:
    """Return ``skill_text`` with the block between the marker lines replaced by ``rules``."""
    lines = skill_text.splitlines(keepends=True)
    begin = _marker_index(lines, BEGIN_MARKER)
    end = _marker_index(lines, END_MARKER)
    if end < begin:
        raise ValueError(f"the marker line {END_MARKER!r} comes before {BEGIN_MARKER!r}")
    return "".join(lines[: begin + 1]) + rules + "".join(lines[end:])


def _read(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def rendered_files(repo_root: Path) -> dict[Path, bytes]:
    """Map every package template and its in-repo copy to its freshly rendered bytes."""
    rules = _read(RULES_PATH)
    files: dict[Path, bytes] = {}
    for template, copy in SKILL_COPIES.items():
        template_path = TEMPLATES_ROOT / template
        rendered = render_skill(_read(template_path), rules).encode("utf-8")
        files[template_path] = rendered
        files[repo_root / copy] = rendered
    return files


def _differs(path: Path, content: bytes) -> bool:
    return not path.is_file() or path.read_bytes() != content


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m methodology_framework.story_author_skills",
        description=(
            "Render the shared story-authoring rules into both story-authoring skill "
            "templates and their in-repo copies."
        ),
    )
    parser.add_argument(
        "--repo-root", required=True, help="Repository root that holds the in-repo copies."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Write nothing; print each file that differs from a fresh render and exit 1.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    repo_root = Path(args.repo_root)
    try:
        files = rendered_files(repo_root)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    stale = [path for path, content in files.items() if _differs(path, content)]
    if args.check:
        for path in stale:
            print(path)
        return 1 if stale else 0

    for path in stale:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(files[path])
        print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
