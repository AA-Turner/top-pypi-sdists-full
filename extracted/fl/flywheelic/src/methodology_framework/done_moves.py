"""Automated done-tier moves for the tiered story library (METH-68).

The story library's ``done/`` tier is a mirror of the active tiers: a finished
epic-less story lives at ``<stories-root>/done/stories/<slug>.md`` and a closed
epic is the whole directory ``<stories-root>/done/<epic-slug>/``. Moving work
there is mechanized rather than an operator habit, and the ownership is split:

* the **ACU populator** moves epic-less stories, because its post-merge
  writeback is already the moment the story file is edited last (see
  :mod:`methodology_framework.populate_acus`);
* the **sync** renames closed epic directories, because it is the component
  that already reads live epic and member statuses.

Both owners call into this module, which holds the whole policy: the move
preconditions, the epic-member exclusion, the git renames, and the epic-close
straggler guard. Moves are safe end-to-end because the sync treats a moved,
already-keyed file as an UPDATE and heals its Story File URL on the next pass.
"""

from __future__ import annotations

import logging
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

from methodology_framework.story_discovery import is_epic_marker
from methodology_framework.story_model import (
    DONE_TIER,
    STORIES_TIER,
    is_in_done_tier,
    sidecar_path_for,
)
from methodology_framework.story_model import (
    post_exec_block as _shared_post_exec_block,
)
from methodology_framework.story_model import (
    relative_parts as _relative_parts,
)

logger = logging.getLogger(__name__)

# Value that marks an agent-populated field as deliberately inapplicable
# (manual-gate stories: the operator is the executor, so there is no agent
# session and no ACU consumption). Such a field counts as populated.
NOT_APPLICABLE = "not_applicable"

# Operator-written terminal value: the session is permanently unreadable by the
# ACU token, so no number will ever arrive. Settled, like ``not_applicable``;
# the populator never writes it, only honours it.
UNRECOVERABLE = "unrecoverable"

# Post-execution notes fields the populated-precondition reads. ``actual_hours``
# carries the template default ``0``; ``agent_acus`` carries ``pending`` until
# the populator backfills it.
# The negated classes exclude the quote, comment and newline characters so a
# missing value cannot swallow the following lines.
_ACTUAL_HOURS_RE = re.compile(r"^\s*actual_hours:\s*[\"']?([^\"'\s#]+)", re.MULTILINE)
_AGENT_ACUS_RE = re.compile(r"^\s*agent_acus:\s*[\"']?([^\"'#\n]*)", re.MULTILINE)
_AGENT_SESSION_URL_RE = re.compile(r"^\s*agent_session_url:\s*[\"']?([^\"'#\n]*)", re.MULTILINE)


class DoneMoveRefused(Exception):
    """An epic-close rename was refused because its guard did not hold."""


@dataclass(frozen=True)
class StoryMoveDecision:
    """Outcome of evaluating one story file against the move preconditions."""

    target: Path | None
    reason: str

    @property
    def should_move(self) -> bool:
        return self.target is not None


# ---------------------------------------------------------------------------
# Tier arithmetic
# ---------------------------------------------------------------------------


def enclosing_epic_dir(path: Path, stories_root: Path) -> Path | None:
    """Return the nearest ancestor directory of *path* carrying an epic marker.

    Walks the ancestors between *stories_root* (exclusive) and *path*'s own
    directory (inclusive), so a story is an epic member whenever any directory
    on its path below the stories root holds an ``epic.md`` or ``<KEY>.md``
    marker. Returns None for a story in a flat / tier directory.
    """
    resolved = path.resolve(strict=False)
    root = stories_root.resolve(strict=False)
    if _relative_parts(resolved, root) is None:
        return None
    for ancestor in resolved.parents:
        if ancestor == root:
            break
        if not ancestor.is_relative_to(root):
            break
        if any(is_epic_marker(child) for child in ancestor.glob("*.md")):
            return ancestor
    return None


def is_epic_member(path: Path, stories_root: Path) -> bool:
    """True when *path* lives inside an epic directory."""
    return enclosing_epic_dir(path, stories_root) is not None


def story_done_target(path: Path, stories_root: Path) -> Path:
    """The ``done/stories/`` path an epic-less story retires to."""
    return stories_root / DONE_TIER / STORIES_TIER / path.name


def epic_done_target(epic_dir: Path, stories_root: Path) -> Path:
    """The ``done/<epic-slug>/`` path a closed epic directory retires to."""
    return stories_root / DONE_TIER / epic_dir.name


# ---------------------------------------------------------------------------
# Preconditions
# ---------------------------------------------------------------------------


def post_exec_block(content: str) -> str:
    """Return the slice of *content* the post-execution field reads apply to.

    Thin wrapper over :func:`methodology_framework.story_model.post_exec_block`,
    the single owner of the block's bounds, carrying this consumer's no-heading
    behavior: a file with no post-execution-notes heading yields the whole
    content, so the reads degrade to their pre-anchoring behavior rather than
    silently finding nothing. Backfill-era files depend on that degrade, so it is
    deliberate, not an oversight.
    """
    block = _shared_post_exec_block(content)
    return content if block is None else block


def _field(pattern: re.Pattern[str], content: str) -> str | None:
    match = pattern.search(content)
    if match is None:
        return None
    return match.group(1).strip()


def _is_nonzero_number(value: str) -> bool:
    try:
        return float(value) != 0.0
    except ValueError:
        return False


def acus_unrecoverable(content: str) -> bool:
    """True when the post-execution block's ``agent_acus`` reads ``unrecoverable``."""
    acus = _field(_AGENT_ACUS_RE, post_exec_block(content))
    return acus is not None and acus.lower() == UNRECOVERABLE


def post_exec_populated(content: str) -> bool:
    """True when a story's post-execution notes block is populated.

    Conjunction of two reads:

    * ``agent_acus`` is **settled** — present and no longer ``pending``, i.e. the
      populator has nothing left to write (a numeric value, ``not_applicable``
      on a manual-gate story, or the operator's ``unrecoverable`` write-off,
      which settles the block on its own);
    * the block carries real content — a non-default ``actual_hours``, or an
      explicit ``not_applicable`` marker on an agent field (the manual-gate
      pattern, where the operator executed the story and no agent session
      exists).

    Both reads apply to :func:`post_exec_block` — the block following the last
    ``## Post-execution notes`` heading — so stale pseudo-blocks earlier in the
    file cannot veto the block the operator maintains.
    """
    content = post_exec_block(content)
    acus = _field(_AGENT_ACUS_RE, content)
    if acus is None:
        return False
    acus = acus.strip()
    if not acus or acus.lower() == "pending":
        return False
    if acus.lower() == UNRECOVERABLE:
        return True

    not_applicable = (
        NOT_APPLICABLE in acus.lower()
        or NOT_APPLICABLE in (_field(_AGENT_SESSION_URL_RE, content) or "").lower()
    )
    actual_hours = _field(_ACTUAL_HOURS_RE, content)
    return not_applicable or bool(actual_hours and _is_nonzero_number(actual_hours))


def evaluate_story_move(
    path: Path,
    content: str,
    stories_root: Path,
    *,
    status_is_terminal: bool,
) -> StoryMoveDecision:
    """Decide whether one story file retires to ``done/stories/``.

    The precondition is deliberately conjunctive — terminal status alone is not
    enough (the populator may still owe the ACU backfill) and population alone
    is not enough (the ticket may have been reopened). Epic members are excluded
    unconditionally: their epic moves as one directory or not at all.
    """
    if is_in_done_tier(path, stories_root):
        return StoryMoveDecision(None, "already in the done tier")
    epic_dir = enclosing_epic_dir(path, stories_root)
    if epic_dir is not None:
        return StoryMoveDecision(None, f"epic member (epic dir: {epic_dir.name})")
    if not status_is_terminal:
        return StoryMoveDecision(None, "ticket status is not terminal")
    if not post_exec_populated(content):
        return StoryMoveDecision(None, "post-execution notes are not populated")
    target = story_done_target(path, stories_root)
    if target.resolve(strict=False) == path.resolve(strict=False):
        return StoryMoveDecision(None, "already at its done-tier path")
    if target.exists():
        return StoryMoveDecision(None, f"target already exists: {target}")
    return StoryMoveDecision(target, "terminal ticket with populated post-execution notes")


# ---------------------------------------------------------------------------
# Git renames
# ---------------------------------------------------------------------------


def _within(path: Path, boundary: Path) -> Path:
    """Resolve *path* and assert it stays inside *boundary*.

    Both operands of a move are derived from repository content (story paths,
    epic directory names, the configured stories root), so they are resolved and
    bounds-checked before any rename touches the filesystem: a traversing name
    can never make a move escape the story library.
    """
    resolved = path.resolve(strict=False)
    root = boundary.resolve(strict=False)
    if resolved != root and root not in resolved.parents:
        raise ValueError(f"refusing to move outside {root}: {resolved}")
    return resolved


def git_move(src: Path, dst: Path, boundary: Path, repo_root: Path | None = None) -> None:
    """Rename *src* to *dst*, preferring ``git mv`` so history follows the file.

    Both paths must resolve inside *boundary* (the stories root). Falls back to a
    plain filesystem rename outside a git work tree (fixtures, adopter checkouts
    without git). Parent directories are created first: the ``done/`` mirror does
    not exist until the first thing retires into it.
    """
    safe_src = _within(src, boundary)
    safe_dst = _within(dst, boundary)
    safe_dst.parent.mkdir(parents=True, exist_ok=True)
    cwd = repo_root if repo_root is not None else safe_src.parent
    # Safe: list-form subprocess (no shell=True), fixed git argv.
    moved = subprocess.run(
        ["git", "mv", str(safe_src), str(safe_dst)],
        capture_output=True,
        text=True,
        cwd=str(cwd),
        check=False,
    )
    if moved.returncode != 0:
        logger.debug(
            "git mv %s -> %s failed (%s); falling back to a filesystem rename.",
            safe_src,
            safe_dst,
            moved.stderr.strip(),
        )
        safe_src.rename(safe_dst)


# ---------------------------------------------------------------------------
# Story sweep (populator-owned)
# ---------------------------------------------------------------------------


def sweep_story_done_moves(
    story_files: Iterable[Path],
    stories_root: Path,
    is_terminal: Callable[[str], bool | None],
    *,
    repo_root: Path | None = None,
    dry_run: bool = False,
    before_move: Callable[[Path, str], None] | None = None,
) -> list[tuple[Path, Path]]:
    """Move every eligible epic-less story file into ``done/stories/``.

    *before_move*, when given, is called with a story's path and content just
    before it moves (never in ``dry_run``), so a caller can write the sidecar
    that then travels with it.

    *is_terminal* is called with a story's ``jira_key`` and returns True when the
    ticket sits in a terminal status (Done / Won't do), False when it does not,
    and None when the status could not be read — an unreadable status never
    moves a file.

    Returns the ``(old_path, new_path)`` pairs that were moved (or, in
    ``dry_run``, would be moved). Files whose preconditions do not hold are left
    untouched, which makes a re-run over an already-moved corpus a byte-level
    no-op.
    """
    moved: list[tuple[Path, Path]] = []
    for path in sorted(story_files):
        if not path.is_file():
            continue
        content = path.read_text(encoding="utf-8")
        key = _jira_key_from_content(content)
        terminal = bool(key) and is_terminal(str(key)) is True
        decision = evaluate_story_move(
            path,
            content,
            stories_root,
            status_is_terminal=terminal,
        )
        if not decision.should_move:
            logger.debug("Not retiring %s: %s", path, decision.reason)
            continue
        target = decision.target
        assert target is not None  # narrowed by should_move
        if dry_run:
            logger.info("[DRY RUN] Would retire %s -> %s", path, target)
        else:
            if before_move is not None:
                before_move(path, content)
            git_move(path, target, stories_root, repo_root)
            logger.info("Retired %s -> %s (%s)", path, target, key)
        moved.append((path, target))
        _move_sidecar_with_story(path, target, stories_root, repo_root=repo_root, dry_run=dry_run)
    return moved


def _move_sidecar_with_story(
    path: Path,
    target: Path,
    stories_root: Path,
    *,
    repo_root: Path | None,
    dry_run: bool,
) -> Path | None:
    """Carry a story's completion sidecar into the done tier beside it.

    Absence is silent and never blocks the story's own move: every story drafted
    before the sidecar existed has none, so a missing sidecar is expected
    historical state rather than a half-finished configuration. Returns the new
    sidecar path when one moved (or would move in ``dry_run``).
    """
    sidecar = sidecar_path_for(path)
    if not sidecar.is_file():
        return None
    sidecar_target = sidecar_path_for(target)
    if sidecar_target.exists():
        logger.debug("Leaving sidecar %s: target already exists: %s", sidecar, sidecar_target)
        return None
    if dry_run:
        logger.info("[DRY RUN] Would retire sidecar %s -> %s", sidecar, sidecar_target)
        return sidecar_target
    git_move(sidecar, sidecar_target, stories_root, repo_root)
    logger.info("Retired sidecar %s -> %s", sidecar, sidecar_target)
    return sidecar_target


_JIRA_KEY_RE = re.compile(r"^\s*jira_key:\s*[\"']?([A-Z][A-Z0-9]*-\d+)", re.MULTILINE)


def _jira_key_from_content(content: str) -> str | None:
    match = _JIRA_KEY_RE.search(content)
    return match.group(1) if match else None


# ---------------------------------------------------------------------------
# Epic close (sync-owned)
# ---------------------------------------------------------------------------


def epic_stragglers(
    member_stories: Iterable[tuple[str, str | None]],
    is_terminal: Callable[[str], bool | None],
) -> list[str]:
    """Return the slugs of member stories whose tickets are not terminal.

    *member_stories* is an iterable of ``(slug, jira_key)`` pairs. A story with
    no ``jira_key``, or one whose status cannot be read, counts as a straggler:
    the guard defends a locked assumption (an epic is never closed with
    incomplete stories), so its failure direction is conservative.
    """
    stragglers: list[str] = []
    for slug, key in member_stories:
        if not key:
            stragglers.append(f"{slug} (no jira_key)")
            continue
        terminal = is_terminal(key)
        if terminal is not True:
            stragglers.append(f"{slug} ({key})")
    return stragglers


def _refuse_unless_epic_dir(epic_dir: Path, stories_root: Path) -> None:
    """Refuse a move whose source is not an epic directory of its own.

    Two reads, both fail-loud and both naming the path: the source is never the
    stories root itself, and it directly carries an epic marker (so a tier
    directory such as ``stories/`` or ``done/`` can never be a move source).
    """
    resolved = epic_dir.resolve(strict=False)
    root = stories_root.resolve(strict=False)
    if resolved == root:
        raise DoneMoveRefused(
            f"refusing to retire the stories root itself: {resolved} — "
            "the move source must be an epic directory beneath the root"
        )
    if not any(is_epic_marker(child) for child in sorted(resolved.glob("*.md"))):
        raise DoneMoveRefused(
            f"refusing to retire directory '{epic_dir.name}': {resolved} carries no "
            "epic marker of its own (expected epic.md or <JIRA-KEY>.md)"
        )


def move_epic_dir_to_done(
    epic_dir: Path,
    stories_root: Path,
    member_stories: Iterable[tuple[str, str | None]],
    is_terminal: Callable[[str], bool | None],
    *,
    repo_root: Path | None = None,
    dry_run: bool = False,
) -> Path | None:
    """Rename a terminal epic's directory to ``done/<epic-slug>/``.

    One git rename carries the marker and every story it groups. Returns the new
    directory, or None when there is nothing to do (already retired). Raises
    :class:`DoneMoveRefused` naming the stragglers when a member story's ticket
    is not terminal — the epic-close rule says that state should not exist, so
    the guard is defense for the locked assumption, not a workflow.

    The source directory is checked first: it must not be the stories root and
    must itself carry an epic marker. That invariant makes the METH-72 off-by-one
    class (a derived path resolving to the library root or a tier directory)
    structurally impossible rather than merely fixed.
    """
    _refuse_unless_epic_dir(epic_dir, stories_root)
    if is_in_done_tier(epic_dir, stories_root):
        logger.debug("Epic dir %s is already in the done tier.", epic_dir)
        return None
    stragglers = epic_stragglers(member_stories, is_terminal)
    if stragglers:
        raise DoneMoveRefused(
            f"refusing to retire epic directory '{epic_dir.name}': "
            f"{len(stragglers)} member story ticket(s) are not terminal: "
            f"{', '.join(stragglers)}"
        )
    target = epic_done_target(epic_dir, stories_root)
    if target.exists():
        raise DoneMoveRefused(
            f"refusing to retire epic directory '{epic_dir.name}': target {target} already exists"
        )
    if dry_run:
        logger.info("[DRY RUN] Would retire epic dir %s -> %s", epic_dir, target)
        return target
    git_move(epic_dir, target, stories_root, repo_root)
    logger.info("Retired epic dir %s -> %s", epic_dir, target)
    return target
