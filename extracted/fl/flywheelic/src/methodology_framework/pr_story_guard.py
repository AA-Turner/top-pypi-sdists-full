"""Shared PR story rules.

Router step 22 puts the primary Jira key in the PR title as `(KEY-123)`.
The post-exec target gate takes the first whole-word key from the title and
looks it up in active story frontmatter (`jira_key:`). A human PR uses exactly
the same lookup; neither author resolves to a story without a key or an active
match. The post-merge Jira closer is separate: it selects the ticket from the
merged PR's head branch (`KEY-123/slug` for a story) and gates on the PR author's
login matching an agent commit identity. It does not close based on the title.
"""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from methodology_framework.post_exec_gate import active_story_by_key, story_key_from_title

_SCENARIO_RE = re.compile(r"^(?:Scenario(?: Outline| Template)?|Example):\s*(.*)$")
_BLOCKED_TOKEN_RE = re.compile(r"(?<!\S)@blocked(?!\S)")


def resolve_pr_story(pr_title: str, stories_root: Path) -> Path | None:
    """Resolve the PR title to an active story, independent of author or branch."""
    key = story_key_from_title(pr_title)
    return active_story_by_key(stories_root, key) if key is not None else None


def path_is_within(path: str, directory: str) -> bool:
    """Match an exact repo-relative POSIX path or a component-wise descendant."""
    if not path or not directory or "\0" in path or "\0" in directory:
        return False
    candidate, parent = PurePosixPath(path), PurePosixPath(directory)
    if any(p.is_absolute() or ".." in p.parts for p in (candidate, parent)):
        return False
    return candidate.is_relative_to(parent)


def _scenario_tags(lines: list[str], scenario_name: str) -> list[int]:
    """Find tag lines for one unambiguously named English Gherkin scenario."""
    matches: list[list[int]] = []
    tags: list[int] = []
    docstring: str | None = None
    for index, raw in enumerate(lines):
        line = raw.strip()
        if docstring is not None:
            if line == docstring:
                docstring = None
            continue
        if not line or line.startswith("#"):
            continue
        if line.startswith("@"):
            tags.append(index)
            continue
        if line.startswith(('"""', "```")):
            docstring = line[:3]
        if (match := _SCENARIO_RE.fullmatch(line)) and match[1] == scenario_name:
            matches.append(tags)
        tags = []
    return matches[0] if len(matches) == 1 else []


def _without_blocked(line: str) -> list[str]:
    matches = list(_BLOCKED_TOKEN_RE.finditer(line))
    if len(matches) != 1:
        return []
    start, end = matches[0].span()
    if line.strip() == "@blocked":
        return []
    # Preserve indentation, line endings and other tags. Either adjacent
    # separator may be removed with the token, but no other whitespace.
    before, after = line[:start], line[end:]
    without_following_gap = before + after.lstrip(" \t")
    if before.strip():
        without_preceding_gap = before.rstrip(" \t") + after
        if not after.strip():
            return [without_preceding_gap]
        return [without_following_gap, without_preceding_gap]
    return [without_following_gap]


def is_exception_a_removal(
    before: str, after: str, *, scenario_name: str, story_slug: str
) -> bool:
    """Whether the only feature edit removes the named scenario's plain @blocked."""
    lines = before.splitlines(keepends=True)
    tags = _scenario_tags(lines, scenario_name)
    tokens = [token for index in tags for token in lines[index].split()]
    if tokens.count("@blocked") != 1 or f"@story:{story_slug}" not in tokens:
        return False
    index = next(index for index in tags if "@blocked" in lines[index].split())
    line = lines[index]
    replacements = [""] if line.strip() == "@blocked" else _without_blocked(line)
    return any(
        "".join([*lines[:index], new, *lines[index + 1 :]]) == after for new in replacements
    )
