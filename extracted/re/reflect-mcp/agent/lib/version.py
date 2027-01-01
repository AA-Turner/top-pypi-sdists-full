# <!-- @scry.entry
# id: code.running-version~faf3ab6f
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:version-stamps"
#   - "version-stamps"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "S-BMK4"
# summary: >
#   running_version(): the one source for the version of the reflect code
#   that is running. A source checkout (pyproject.toml for reflect-mcp at
#   the root of the tree this module was imported from) wins; otherwise
#   the installed package metadata; otherwise "unknown". Bare X.Y.Z, no
#   "v" prefix, read once per process, never raises. Used by the planner
#   estimate stamp (estimate_reflect_version), the wakes.tsv version
#   column, telemetry and the dashboard session. Also: reflect version,
#   running version, version stamp, estimate_reflect_version,
#   reflect_version_tag, importlib.metadata stale, git describe stale tag,
#   editable install version, pyproject version.
# rationale: >
#   The planner stamped every deliverable with the stale installed
#   metadata version (0.8.2) and wakes.tsv stamped the last git tag
#   (v0.9.33) while 0.10.x was running, so benchmark records could not be
#   compared by version. One function with one rule fixes both.
# applies: >
#   stamping a record with the reflect version, reading the reflect
#   version, adding a version column, comparing benchmark records by
#   version
# seeded_questions:
#   - "How do I get the running reflect version?"
#   - "Why is estimate_reflect_version 0.8.2?"
#   - "running_version reflect pyproject metadata"
#   - "Which version does wakes.tsv record?"
# @scry.entry.end -->
"""The version of the reflect code that is running.

Rule (architect unit H, 2026-12-17):

1. If this module was imported from a source checkout — a
   ``pyproject.toml`` at the root of the code tree whose project name is
   ``reflect-mcp`` — return that file's ``version``. Package metadata in an
   editable install is written at install time and does not move when the
   checkout does, so the file is the truth.
2. Otherwise return the installed package's metadata version.
3. If neither can be read, return ``"unknown"``.

The result is bare ``X.Y.Z`` (a leading ``v`` is stripped), is read once
per process, and the function never raises.

The code root is found from this file's location on purpose: the
question is "which code is running", not "which project is reflect
operating on" (that is ``resolve_project_root``).
"""
from __future__ import annotations

import functools
from pathlib import Path

DIST_NAME = "reflect-mcp"
UNKNOWN = "unknown"

# agent/lib/version.py -> parents[2] is the root of the code tree.
_CODE_ROOT = Path(__file__).resolve().parents[2]


def _normalize(v: str) -> str:
    v = (v or "").strip()
    if v[:1] in ("v", "V") and v[1:2].isdigit():
        v = v[1:]
    return v


def _from_pyproject(code_root: Path) -> str | None:
    try:
        import tomllib

        path = code_root / "pyproject.toml"
        if not path.is_file():
            return None
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        project = data.get("project") or {}
        if project.get("name") != DIST_NAME:
            return None
        v = _normalize(str(project.get("version") or ""))
        return v or None
    except Exception:  # noqa: BLE001 — must never raise
        return None


def _from_metadata() -> str | None:
    try:
        import importlib.metadata as _md

        v = _normalize(_md.version(DIST_NAME))
        return v or None
    except Exception:  # noqa: BLE001
        return None


def _compute(code_root: Path) -> str:
    return _from_pyproject(code_root) or _from_metadata() or UNKNOWN


@functools.lru_cache(maxsize=1)
def running_version() -> str:
    """Return the running reflect version as bare ``X.Y.Z`` or ``"unknown"``."""
    try:
        return _compute(_CODE_ROOT)
    except Exception:  # noqa: BLE001
        return UNKNOWN
