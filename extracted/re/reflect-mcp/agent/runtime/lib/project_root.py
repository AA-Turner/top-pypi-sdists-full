# @scry.entry id: code.project-root-resolver~7ad21f93 kind: code status: draft weight: 0.8 tags: ["topic:project-root", "project-root", "scope:runtime", "runtime", "topic:multi-project", "multi-project", "phase-1"] summary: "Per-track project root resolver. Walk-up from a track directory to the project root, with REFLECT_PROJECT_ROOT env-var override. Replaces single-global resolve_project_root() for multi-project tracks. Also: per-track, walk-up, sibling-project, agent-projects-symlink, resolve_project_root, ctx.project_root, phase-1, design.per-project-agent-ownership" rationale: "wake.py crashes with ValueError: ... is not in the subpath of .../reflection when track_dir is a sibling project. This resolver lets each track resolve its own project root from its real path so paths anchor correctly." applies: "resolving project root for a track, plumbing ctx.project_root through wake.py, rewriting REFLECTION_ROOT-anchored path expressions, fixing relative_to ValueError on sibling-project tracks" seeded_questions: ["Why does wake.py crash on sibling-project tracks?", "How does per-track project_root resolution work?", "What is REFLECT_PROJECT_ROOT for?", "resolve_project_root track_dir argument"]
"""Per-track project root resolution (Phase 1 of multi-project agent ownership).

Walk-up resolution from a track directory to the project root. This
replaces the single-global ``agent/lib/root.py`` for code paths that
operate on a specific track — different tracks may live under
different project roots.

Resolution order (first match wins):

  1. ``REFLECT_PROJECT_ROOT`` env var — absolute path, explicit override.
  2. Walk-up from the track directory's REAL path (after resolving any
     ``agent/projects/<name>`` symlink) looking for the first ancestor
     that satisfies:

       a) contains a ``.git/`` directory, OR
       b) contains an ``agent/`` directory and one of
          ``pyproject.toml``, ``package.json``, or ``.acp/``.

That ancestor is the project root for this track.

A module-level cache keys results by resolved track_dir for the
lifetime of the wake process (short-lived; no invalidation needed).

Spec: design.per-project-agent-ownership~e130546a §4.1, §4.2.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict

_CACHE: Dict[Path, Path] = {}


def _has_project_markers(p: Path) -> bool:
    """True if p looks like a project root (agent/ + one of py/js/acp marker)."""
    if not (p / "agent").is_dir():
        return False
    return (
        (p / "pyproject.toml").is_file()
        or (p / "package.json").is_file()
        or (p / ".acp").is_dir()
    )


def resolve_project_root(track_dir: Path) -> Path:
    """Return the project root for a track, resolving from its real path.

    Args:
        track_dir: Path to the track's directory. May be an orchestrator
            symlink under ``agent/projects/<name>``; its real path is
            used for the walk.

    Returns:
        Absolute Path to the project root containing this track.

    Raises:
        FileNotFoundError: if no ancestor satisfies the marker condition
            and no env-var override is set.
    """
    # 1. Env-var override short-circuits everything.
    env_val = os.environ.get("REFLECT_PROJECT_ROOT", "").strip()
    if env_val:
        p = Path(env_val).resolve()
        if p.is_dir():
            return p

    # Resolve symlinks (agent/projects/<name>) so the walk is on the
    # true filesystem path, not the orchestrator alias.
    real = Path(track_dir).resolve()

    # Cache hit?
    if real in _CACHE:
        return _CACHE[real]

    # 2. Walk up from real path.
    for ancestor in (real, *real.parents):
        if (ancestor / ".git").is_dir():
            _CACHE[real] = ancestor
            return ancestor
        if _has_project_markers(ancestor):
            _CACHE[real] = ancestor
            return ancestor

    raise FileNotFoundError(
        f"resolve_project_root: no project root found walking up from {real!s}. "
        f"Set REFLECT_PROJECT_ROOT to override."
    )


def clear_cache() -> None:
    """Drop the per-wake resolution cache. Used by tests."""
    _CACHE.clear()
