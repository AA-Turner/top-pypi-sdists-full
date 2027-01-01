# <!-- @scry.entry
# id: code.moved-doc-locate~317bf2ce
# kind: code
# status: active
# weight: 0.75
# tags: ["topic:code-instance-split", "code-instance-split",
#        "topic:moved-docs", "moved-docs", "topic:dashboard", "dashboard",
#        "topic:file-explorer", "file-explorer", "scope:reflect-mcp",
#        "reflect-mcp"]
# summary: >
#   Finds a file that an old path names after it moved from the instance
#   to reflect's code repo. locate() tries the instance root, then the code
#   root, then the linked repo agent/projects/reflect, and then does the
#   same for the new path that agent/runtime/state/moved-docs.tsv records
#   (old path, new path, scry id, date, tab separated). Records paths
#   (tracks, state, reports) are never looked for outside the instance.
#   Used by the dashboard's /fs and /scry, by doc_routes and by
#   `reflect docs where`. Also: doc_locate, moved-docs.tsv, moved docs
#   map, two roots, code root fallback, dead link after the split, moved
#   lesson, agent/lessons, CS6, redirect map.
# rationale: >
#   About 3,000 tracked files cite the moving docs by path and are kept as
#   written (the audit trail), so the tools resolve the old paths.
# applies: >
#   opening a path that no longer exists in the instance, writing the
#   moved-docs map at the cutover or stage two, adding a reader of doc
#   paths, debugging a /fs link to a moved doc
# seeded_questions:
#   - "How does an old doc path open after the code split?"
#   - "What is the format of moved-docs.tsv?"
#   - "reflect docs where moved path"
#   - "/fs falls back to the code root"
# @scry.entry.end -->
# @scry.bind cs6 design.reflect-code-instance-split~f307097c CS6, section 3.4.4
"""Find a file that moved from the instance to reflect's code repo.

A doc about reflect keeps its path relative to the root when it moves, so
the same string names it under the instance root or under the code root.
The exceptions (lessons move to ``agent/lessons/``) are rows of the map
``agent/runtime/state/moved-docs.tsv`` in the instance.

Before the cutover the code root is the instance root and there is no
map, so every function here answers as a plain look under the root.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from agent.lib.roots import code_root as _code_root

MOVED_MAP_REL = "agent/runtime/state/moved-docs.tsv"
# Where the instance links the code repo (design 3.4.4).
LINKED_REL = "agent/projects/reflect"
# Folders of agent/ that hold the docs that move.
DOC_DIRS = ("design", "specs", "lessons", "patterns", "docs", "research", "content")
# Records belong to the instance alone: a path under one of these that the
# instance lacks is missing, whatever the code tree holds.
_RECORD_PREFIXES = (
    "agent/runtime/tracks/", "agent/runtime/state/", "agent/runtime/wakes/",
    "agent/runtime/events/", "agent/reports/", "agent/inbox/", "agent/drops/",
    "agent/secrets/",
)


@dataclass(frozen=True)
class Moved:
    """One row of the map: a file that left the instance."""

    old: str
    new: str
    scry_id: str
    date: str


@dataclass(frozen=True)
class Located:
    """Where a path's file is now."""

    path: Path          # the file or folder to read: root / rel
    rel: str            # under agent/projects/reflect when the instance
                        # reaches it there, else relative to the code root
    root: Path          # the tree `rel` is relative to
    moved: Moved | None = None


# map file -> ((mtime_ns, size), {old: Moved})
_maps: dict[str, tuple[tuple[int, int], dict[str, Moved]]] = {}


def load_moved(instance_root: Path) -> dict[str, Moved]:
    """The map as {old path: row}; empty when there is no map.

    A row needs an old and a new path; the id and date may be missing.
    Lines that start with "#" and the column header are skipped.
    """
    path = instance_root / MOVED_MAP_REL
    try:
        st = path.stat()
        key, stamp = str(path), (st.st_mtime_ns, st.st_size)
        hit = _maps.get(key)
        if hit is not None and hit[0] == stamp:
            return hit[1]
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    rows: dict[str, Moved] = {}
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        cells = [c.strip() for c in line.split("\t")] + ["", ""]
        old, new, scry_id, date = cells[:4]
        if "/" not in old or "/" not in new:   # header or damaged row
            continue
        rows[old] = Moved(old, new, scry_id, date)
    _maps[key] = (stamp, rows)
    return rows


def moved_to(instance_root: Path, rel: str) -> Moved | None:
    """The map's answer for `rel`, followed to its last path, or None."""
    rows = load_moved(instance_root)
    first = rows.get(rel)
    if first is None:
        return None
    last, seen = first, {rel}
    while last.new in rows and rows[last.new].new not in seen:
        seen.add(last.new)
        last = rows[last.new]
    return Moved(rel, last.new, last.scry_id or first.scry_id, last.date)


def other_roots(instance_root: Path, code_root: Path | None = None) -> list[Path]:
    """The code root and the linked code repo, where they are not the
    instance root itself or each other. The code root counts only when it
    is a source checkout: an installed wheel's is site-packages."""
    code = _code_root() if code_root is None else code_root
    seen = {os.path.realpath(instance_root)}
    out: list[Path] = []
    linked = instance_root / LINKED_REL
    for root, ok in ((code, (code / "pyproject.toml").is_file()),
                     (linked, linked.is_dir())):
        real = os.path.realpath(root)
        if ok and real not in seen:
            seen.add(real)
            out.append(root)
    return out


def tree_of(instance_root: Path, path: Path, code_root: Path | None = None) -> Path:
    """The root `path` is written under: the instance, or one of the others."""
    if path.is_relative_to(instance_root):
        return instance_root
    for root in other_roots(instance_root, code_root):
        if path.is_relative_to(root):
            return root
    return instance_root


def rel_for(instance_root: Path, path: Path, code_root: Path | None = None) -> str | None:
    """How the instance names `path`, a file under one of the other roots:
    through agent/projects/reflect when the link holds the same file, else
    relative to the root that holds it. None when no other root does."""
    try:
        real = path.resolve()
    except OSError:
        return None
    for root in other_roots(instance_root, code_root):
        try:
            inside = real.relative_to(root.resolve())
        except (OSError, ValueError):
            continue
        linked = instance_root / LINKED_REL / inside
        try:
            if linked.exists() and linked.resolve() == real:
                return f"{LINKED_REL}/{inside.as_posix()}"
        except OSError:
            pass
        return inside.as_posix()
    return None


def _clean(rel: str) -> str | None:
    rel = (rel or "").strip("/")
    parts = rel.split("/")
    if not rel or "\x00" in rel or ".." in parts:
        return None
    return "/".join(p for p in parts if p not in ("", "."))


def _find(instance_root: Path, rel: str, code_root: Path | None) -> Located | None:
    here = instance_root / rel
    if here.exists():
        return Located(here, rel, instance_root)
    if f"{rel}/".startswith(_RECORD_PREFIXES):
        return None
    for root in other_roots(instance_root, code_root):
        there = root / rel
        if not there.exists():
            continue
        named = rel_for(instance_root, there, code_root) or rel
        if named.startswith(f"{LINKED_REL}/"):
            return Located(instance_root / named, named, instance_root)
        return Located(there, named, root)
    return None


def locate(instance_root: Path, rel: str, code_root: Path | None = None) -> Located | None:
    """Where the file or folder `rel` names is now, or None.

    The instance's own file wins. Then the same path under the code root
    and the linked repo, then the path the map gives for `rel`.
    """
    clean = _clean(rel)
    if clean is None:
        return None
    found = _find(instance_root, clean, code_root)
    if found is not None:
        return found
    row = moved_to(instance_root, clean)
    if row is None or _clean(row.new) is None:
        return None
    found = _find(instance_root, _clean(row.new), code_root)
    if found is None:
        return None
    return Located(found.path, found.rel, found.root, row)
