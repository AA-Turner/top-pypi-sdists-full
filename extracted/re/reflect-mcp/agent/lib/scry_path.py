# @scry.entry id=internal.scry-path-resolver~3ffa8dcc — see marker block below.
"""Canonical scry directory and path resolution for reflect-mcp.

scry 0.20.1+ creates ``<project>/.scry/`` with ``data/project.db`` and
``runtime/heartbeat.log`` inside it.  Older reflect setups used
``<project>/agent/drivers/@local/scry/`` for the same layout.

This module is the single place that knows both paths and picks the
right one.  Every other reflect-mcp module that needs a scry path must
call a function from here rather than constructing the path by hand.

Resolution order (applied by ``resolve_scry_dir``):
  1. ``<root>/.scry/`` — preferred; where ``scry init`` puts the data.
  2. ``<root>/agent/drivers/@local/scry/`` — legacy; kept as a fallback
     so old projects (or the reflection repo itself, where ``.scry`` is a
     symlink to this path) continue to work without migration.

If neither directory contains a readable ``data/project.db``, we return
the preferred (``.scry/``) path anyway so callers that create the DB on
first use write to the right place.
"""
# <!-- @scry.entry
# id: internal.scry-path-resolver~3ffa8dcc
# kind: internal
# status: active
# weight: 0.9
# tags:
#   - "topic:scry"
#   - "scry"
#   - "scope:reflect-mcp"
#   - "reflect-mcp"
#   - "topic:scry-path"
#   - "scry-path"
#   - "topic:path-resolution"
#   - "path-resolution"
# summary: >
#   Single source of truth for scry directory and file paths in reflect-mcp.
#   Prefers .scry/ (where scry init puts the DB), falls back to
#   agent/drivers/@local/scry/ (legacy reflect path). Provides
#   resolve_scry_dir, resolve_project_db, resolve_heartbeat_log, and
#   resolve_scry_data_dir helpers. All reflect-mcp modules that need a
#   scry path use these functions — none build the path by hand.
#   Also: scry path resolution, .scry directory, agent/drivers/@local/scry,
#   project.db path, heartbeat.log path, scry-path.py, resolve_scry_dir,
#   resolve_project_db, resolve_heartbeat_log, scry-init path, legacy path.
# rationale: >
#   Before this module, the scry path was spelled out by hand in at least
#   12 files, all pointing to agent/drivers/@local/scry/. scry init creates
#   .scry/ instead, so reflect doctor warned "scry DB not readable" on any
#   project set up with scry init. Centralising the resolution here fixes
#   doctor and future-proofs all callers against further layout changes.
# applies: >
#   any reflect-mcp code that needs project.db or heartbeat.log,
#   adding a new caller that reads scry data, debugging scry-db doctor
#   warning, understanding scry path layout
# seeded_questions:
#   - "Where does reflect-mcp look for project.db?"
#   - "Why does reflect doctor say scry DB not readable?"
#   - "resolve_scry_dir reflect-mcp"
#   - "scry path agent drivers @local vs .scry"
#   - "heartbeat.log path reflect-mcp"
# @scry.entry.end -->
from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------------------
# Path constants (relative to a project root)
# ---------------------------------------------------------------------------

#: Preferred path: where ``scry init`` (scry 0.20.1+) writes its data.
_SCRY_PREFERRED_REL = Path(".scry")

#: Legacy path: reflect's historic scry driver location.
_SCRY_LEGACY_REL = Path("agent") / "drivers" / "@local" / "scry"

#: Sub-paths within either scry directory.
_DATA_REL = Path("data")
_DB_NAME = "project.db"
_HEARTBEAT_REL = Path("runtime") / "heartbeat.log"


# ---------------------------------------------------------------------------
# Public resolution helpers
# ---------------------------------------------------------------------------


def resolve_scry_dir(root: Path) -> Path:
    """Return the scry driver directory for *root*, preferring ``.scry/``.

    Resolution order:
      1. ``<root>/.scry/``        — has ``data/project.db``  → preferred
      2. ``<root>/agent/drivers/@local/scry/`` — has ``data/project.db`` → legacy
      3. ``<root>/.scry/``        — neither has the DB → return preferred anyway

    The returned path is the driver *directory* (not the data subdir or db).
    """
    preferred = root / _SCRY_PREFERRED_REL
    legacy = root / _SCRY_LEGACY_REL

    if (preferred / _DATA_REL / _DB_NAME).exists():
        return preferred
    if (legacy / _DATA_REL / _DB_NAME).exists():
        return legacy
    # Neither has the DB yet — return the preferred new location.
    return preferred


def resolve_project_db(root: Path) -> Path:
    """Return the path to ``project.db`` for *root*."""
    return resolve_scry_dir(root) / _DATA_REL / _DB_NAME


def resolve_scry_data_dir(root: Path) -> Path:
    """Return the path to the scry data directory for *root*."""
    return resolve_scry_dir(root) / _DATA_REL


def resolve_heartbeat_log(root: Path) -> Path:
    """Return the path to ``heartbeat.log`` for *root*.

    The heartbeat log lives in the *runtime/* subdirectory of the scry
    driver, but it is written by reflect (not scry).  When only the legacy
    directory exists (no DB in ``.scry/``), use the legacy path so existing
    projects keep the same log location.  For new projects (or projects
    where the DB is in ``.scry/``), write the heartbeat log into
    ``.scry/runtime/heartbeat.log``.
    """
    return resolve_scry_dir(root) / _HEARTBEAT_REL
