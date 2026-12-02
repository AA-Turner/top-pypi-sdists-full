"""Git and filesystem story-file discovery helpers.

Extracted from ``sync_stories_to_jira`` so that discovery can be reused
independently of Jira sync orchestration.  Every function preserves the
exact behavior of the original inline implementation — this module is a
pure extraction with no semantic changes.
"""

from __future__ import annotations

import logging
import re
import subprocess
from pathlib import Path

from methodology_framework.story_model import EpicMeta, StoryMeta, is_sidecar
from methodology_framework.story_parser import parse_epic_file

logger = logging.getLogger(__name__)

# Marker filename that turns a directory into an epic. Never returned as a story.
EPIC_MARKER = "epic.md"

# A synced epic's marker is renamed to its Jira key (``METH-66.md``) so that
# unsynced vs synced epics are visible at the directory level. Both forms are
# markers; the frontmatter ``jira_key`` stays authoritative for parsing.
KEYED_EPIC_MARKER_RE = re.compile(r"^[A-Z][A-Z0-9]*-\d+\.md$")

# Filenames under the stories tree that are not stories.
_NON_STORY_FILES = frozenset({"README.md", EPIC_MARKER})


def is_epic_marker(path: Path) -> bool:
    """True if *path* names an epic marker: ``epic.md`` or ``<JIRA-KEY>.md``."""
    return path.name == EPIC_MARKER or bool(KEYED_EPIC_MARKER_RE.match(path.name))


def _is_story_file(path: Path) -> bool:
    """True if *path* is a story .md file (not README.md, an epic marker, or a sidecar).

    A completion sidecar (``<slug>.sidecar.json``) is populator-owned process
    metadata, never a story — excluded explicitly so a caller that widens the
    walk beyond ``*.md`` cannot start syncing sidecars as stories.
    """
    if is_sidecar(path):
        return False
    return path.name not in _NON_STORY_FILES and not is_epic_marker(path)


def get_changed_story_files(
    since_ref: str,
    repo_root: Path,
    stories_dir_rel: str,
) -> list[Path]:
    """Get story .md files changed since the given git ref."""
    prefix = stories_dir_rel.rstrip("/") + "/"
    # Safe: list-form subprocess (no shell=True), fixed git argv.
    result = subprocess.run(
        ["git", "diff", "--name-only", "--diff-filter=ACDMR", since_ref, "HEAD"],
        capture_output=True,
        text=True,
        cwd=str(repo_root),
        check=True,
    )
    changed: list[Path] = []
    for line in result.stdout.strip().split("\n"):
        line = line.strip()
        if not line:
            continue
        if line.startswith(prefix) and line.endswith(".md"):
            full_path = repo_root / line
            if not _is_story_file(full_path):
                continue
            if full_path.exists() or line.split("/")[-1].startswith("_"):
                changed.append(full_path)
    return changed


def get_all_story_files(stories_dir: Path) -> list[Path]:
    """Get all story .md files under the stories directory."""
    files: list[Path] = []
    # Safe: stories_dir is a controlled repo-relative path, not user input.
    for md_file in sorted(stories_dir.rglob("*.md")):
        if not _is_story_file(md_file):
            continue
        files.append(md_file)
    return files


def discover_epics(stories_dir: Path) -> dict[Path, EpicMeta]:
    """Discover all epics under *stories_dir*.

    Walks for epic markers — ``epic.md`` (unsynced) or ``<JIRA-KEY>.md`` (synced,
    renamed by the sync writeback) — and returns a mapping of each epic's
    directory (resolved absolute path) to its parsed :class:`EpicMeta`.

    Each marker is parsed against *stories_dir* so its epic state derives from
    position (the ``done/`` tier) rather than frontmatter.

    A directory carrying two markers is ambiguous (which one is authoritative?)
    and raises :class:`ValueError` naming both files rather than silently
    picking one.
    """
    # Resolve to an absolute base and only accept markers that stay within it,
    # so a discovered path can never escape the stories tree.
    base = stories_dir.resolve(strict=False)
    index: dict[Path, EpicMeta] = {}
    marker_by_dir: dict[Path, Path] = {}
    for candidate in sorted(base.rglob("*.md")):
        if not is_epic_marker(candidate):
            continue
        resolved = candidate.resolve(strict=False)
        if not resolved.is_relative_to(base):
            continue
        existing = marker_by_dir.get(resolved.parent)
        if existing is not None:
            raise ValueError(
                f"Epic directory {resolved.parent} has two epic markers: "
                f"{existing.name} and {resolved.name}. Keep exactly one "
                "(the keyed marker for a synced epic, epic.md otherwise)."
            )
        marker_by_dir[resolved.parent] = resolved
        index[resolved.parent] = parse_epic_file(resolved, base)
    return index


def epic_for_story(path: Path, epic_index: dict[Path, EpicMeta]) -> EpicMeta | None:
    """Return the nearest ancestor epic for a story *path*, or None.

    When epics are nested, the deepest (most specific) enclosing epic wins.
    """
    resolved = path.resolve(strict=False)
    best: EpicMeta | None = None
    best_depth = -1
    for epic_dir, meta in epic_index.items():
        try:
            resolved.relative_to(epic_dir)
        except ValueError:
            continue
        depth = len(epic_dir.parts)
        if depth > best_depth:
            best, best_depth = meta, depth
    return best


def tag_story_with_epic(story: StoryMeta, epic_index: dict[Path, EpicMeta]) -> StoryMeta:
    """Tag *story* in place with its enclosing epic's slug, closed and FB flags.

    The closed flag is position-derived (see
    :func:`methodology_framework.story_parser.epic_status_from_position`); the
    FB flag is the epic marker's declared ``feature_branch``, mirrored onto the
    story because the shape belongs to the epic and stories carry no
    target-branch field of their own.

    Flat layouts (no enclosing epic) are left inert: ``epic_slug=None``,
    ``epic_closed=False``, ``epic_feature_branch=False``. Returns the same
    story for convenience.
    """
    meta = epic_for_story(story.path, epic_index)
    if meta is not None:
        story.epic_slug = meta.slug
        story.epic_closed = meta.is_closed
        story.epic_feature_branch = meta.feature_branch
    return story


def _path_key(path: Path) -> Path:
    return path.resolve(strict=False)


def expand_story_files_with_downstream_dependents(
    changed_story_files: list[Path],
    all_stories: dict[str, StoryMeta],
) -> list[Path]:
    """Include unchanged downstream dependents of changed story files.

    Since-ref sync starts from changed files, but dependency reconciliation
    also needs to revisit unchanged stories whose ``depends_on`` references a
    changed story. The expansion walks the full parsed corpus recursively:
    changed A -> dependent B -> dependent C includes A, B, and C.
    """
    result: list[Path] = []
    seen_paths: set[Path] = set()
    included_slugs: set[str] = set()

    path_to_slug = {_path_key(story.path): slug for slug, story in all_stories.items()}
    frontier: set[str] = set()

    for path in changed_story_files:
        key = _path_key(path)
        if key not in seen_paths:
            result.append(path)
            seen_paths.add(key)
        slug = path_to_slug.get(key)
        if slug:
            included_slugs.add(slug)
            frontier.add(slug)

    while frontier:
        next_frontier: set[str] = set()
        for slug, story in all_stories.items():
            if slug in included_slugs:
                continue
            if any(dep_slug in frontier for dep_slug in story.depends_on):
                key = _path_key(story.path)
                if key not in seen_paths:
                    result.append(story.path)
                    seen_paths.add(key)
                included_slugs.add(slug)
                next_frontier.add(slug)
        frontier = next_frontier

    return result


def get_renamed_files(
    since_ref: str,
    repo_root: Path,
    stories_dir_rel: str,
) -> dict[str, str]:
    """Detect renames (old path -> new path) for underscore-prefix detection."""
    prefix = stories_dir_rel.rstrip("/") + "/"
    # Safe: list-form subprocess (no shell=True), fixed git argv.
    result = subprocess.run(
        ["git", "diff", "--name-status", "--diff-filter=R", "-M", since_ref, "HEAD"],
        capture_output=True,
        text=True,
        cwd=str(repo_root),
        check=True,
    )
    renames: dict[str, str] = {}
    for line in result.stdout.strip().split("\n"):
        if not line:
            continue
        parts = line.split("\t")
        if len(parts) >= 3 and parts[0].startswith("R"):
            old_path = parts[1]
            new_path = parts[2]
            if old_path.startswith(prefix) and old_path.endswith(".md"):
                renames[old_path] = new_path
    return renames
