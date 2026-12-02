"""One-time guarded cleanup for `.history/` version-snapshot bloat.

The live writer now caps `.history` snapshots per article (see
``vault/writer.py`` — ``_MAX_VERSIONS_PER_ARTICLE`` + the ``_scope_snapshot``
cap + recursion guard, 2026-06-07). That stops NEW bloat. This module
reclaims the EXISTING backlog a vault accumulated before the cap existed
(a live vault hit 4.4M snapshots / 745 articles, ~290x over cap, with
nested ``.history/.history`` recursion artifacts).

Two operations, both bounded per top-level ``.history`` directory:

  1. Remove nested ``.history/.history`` subtrees entirely — they are
     pure recursion artifacts (snapshots of snapshots) with no value.
  2. Cap each ``{article_stem}`` group to the newest ``cap`` files,
     separately for scope snapshots (``_scope-`` infix) and regular
     versions, matching how the live writer caps them.

``dry_run=True`` (the default) deletes NOTHING — it walks and reports
what WOULD be reclaimed. This is the safe, read-only mode. Pruning old
snapshots is safe because scope-revert already degrades gracefully on a
missing snapshot (``snapshot_missing`` skip).

The outer walk only traverses the live article tree and stops at each
top-level ``.history`` (it does NOT descend into the millions of snapshot
files via the walk) — each ``.history`` is then handled with a single
``os.scandir`` plus a bounded nested-subtree pass.
"""

from __future__ import annotations

import logging
import os
import re
import shutil
from pathlib import Path

log = logging.getLogger(__name__)

_HISTORY_DIRNAME = ".history"
_SCOPE_INFIX = "_scope-"
# Regular version filename stem: ``{article_stem}_{YYYYmmddTHHMMSS}{microseconds}``.
_TIMESTAMP_RE = re.compile(r"^(.+)_\d{8}T\d{6}\d*$")

# Default per-(stem, kind) retention, matching writer._MAX_VERSIONS_PER_ARTICLE.
DEFAULT_CAP = 20


def classify_history_file(name: str) -> tuple[str | None, str | None]:
    """Map a ``.history`` filename to ``(article_stem, kind)``.

    kind is ``"scope"`` (scope-revert snapshot), ``"regular"`` (version
    history), or ``None`` (not a recognised version file — left untouched).
    """
    if not name.endswith(".md"):
        return (None, None)
    stem = name[:-3]  # strip .md
    if _SCOPE_INFIX in stem:
        article = stem.split(_SCOPE_INFIX, 1)[0]
        return (article, "scope") if article else (None, None)
    m = _TIMESTAMP_RE.match(stem)
    if m and m.group(1):
        return (m.group(1), "regular")
    return (None, None)


def _empty_stats(*, cap: int, dry_run: bool) -> dict:
    return {
        "history_dirs": 0,
        "nested_history_removed": 0,
        "files_pruned": 0,
        "bytes_freed": 0,
        "groups_capped": 0,
        "cap": cap,
        "dry_run": dry_run,
    }


def _count_subtree(root: Path) -> tuple[int, int]:
    """(file_count, byte_total) for everything under ``root``. Best-effort."""
    files = 0
    total = 0
    for dirpath, _dirs, names in os.walk(root):
        for name in names:
            files += 1
            try:
                total += (Path(dirpath) / name).stat().st_size
            except OSError:
                pass
    return files, total


def _remove_nested_history(nested: Path, dry_run: bool, stats: dict) -> None:
    files, total = _count_subtree(nested)
    stats["nested_history_removed"] += 1
    stats["files_pruned"] += files
    stats["bytes_freed"] += total
    if not dry_run:
        shutil.rmtree(nested, ignore_errors=True)


def _process_top_level_history(hist_dir: Path, cap: int, dry_run: bool, stats: dict) -> None:
    groups: dict[tuple[str, str], list[Path]] = {}
    try:
        entries = list(os.scandir(hist_dir))
    except OSError:
        return
    for entry in entries:
        try:
            is_dir = entry.is_dir()
        except OSError:
            continue
        if is_dir:
            if entry.name == _HISTORY_DIRNAME:
                # Nested .history/.history — a recursion artifact. Remove whole.
                _remove_nested_history(Path(entry.path), dry_run, stats)
            # Any other subdir under .history is unexpected; leave it alone.
            continue
        stem, kind = classify_history_file(entry.name)
        if kind is None:
            continue
        groups.setdefault((stem, kind), []).append(Path(entry.path))

    for files in groups.values():
        if len(files) <= cap:
            continue
        # Newest-first: timestamp-suffixed names sort chronologically by name.
        files.sort(key=lambda f: f.name, reverse=True)
        stats["groups_capped"] += 1
        for stale in files[cap:]:
            try:
                size = stale.stat().st_size
            except OSError:
                size = 0
            stats["bytes_freed"] += size
            stats["files_pruned"] += 1
            if not dry_run:
                try:
                    stale.unlink()
                except OSError:
                    pass


def prune_history(vault_root: str | Path, *, cap: int = DEFAULT_CAP, dry_run: bool = True) -> dict:
    """Walk ``vault_root``, capping/cleaning every top-level ``.history`` dir.

    Returns a stats dict: ``history_dirs``, ``nested_history_removed``,
    ``files_pruned``, ``bytes_freed``, ``groups_capped``, ``cap``, ``dry_run``.
    ``dry_run=True`` deletes nothing. ``cap`` is clamped to ``>= 1``.
    """
    root = Path(vault_root)
    cap = max(1, int(cap))
    stats = _empty_stats(cap=cap, dry_run=dry_run)
    if not root.is_dir():
        return stats

    for dirpath, dirnames, _filenames in os.walk(root, topdown=True):
        p = Path(dirpath)
        if p.name != _HISTORY_DIRNAME:
            continue
        rel_parts = p.relative_to(root).parts
        if rel_parts.count(_HISTORY_DIRNAME) > 1:
            # A nested .history reached before its top-level parent was
            # processed (top-level processing prunes dirnames, so this is
            # only a defensive guard). Don't double-handle.
            dirnames[:] = []
            continue
        stats["history_dirs"] += 1
        _process_top_level_history(p, cap, dry_run, stats)
        # We handled everything beneath this .history ourselves.
        dirnames[:] = []

    return stats
