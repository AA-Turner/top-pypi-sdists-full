"""Boot-time sweep: relocate doubled ``<root>/agntspace/agntspace/`` litter.

Root cause (2026-07-02 vault audit): ``settings.vault_dir`` is already the
agent-internals dir (``<root>/agntspace``), but several newer modules joined
``"agntspace"`` onto it again before writing — research stores
(``plans.db`` / ``proposals.db`` / ``cache.db``), the stable-prefix cache
(``system/_cache/stable_prefix.json``), and the insights state file. Every
install that ran those releases carries a nested
``<root>/agntspace/agntspace/`` tree holding REAL data the fixed code paths
now expect one level up.

Three-layer defense (per tasks/lessons.md pattern for lossy migrations):

1. **Construction-site fixes** — ``vault.paths.resolve_internals_dir()``
   normalizes at every consumer, so the doubled path can't be created again.
2. **This boot-time sweep** — idempotent, runs on every boot before any of
   the affected stores open their SQLite files. Moves each nested file to
   its correct location (same-volume atomic ``Path.replace``), skips (and
   leaves in place) anything whose destination already exists, then prunes
   the emptied nested tree. Cost when clean: one ``is_dir()`` stat.
3. **Unit tests** — ``tests/unit/setup/test_nested_internals_migration.py``
   locks the move/skip/prune/no-op contracts.

Never raises: a partially-broken vault must not block boot. Failures log
and leave the affected file where it was.
"""

from __future__ import annotations

import logging
from pathlib import Path

log = logging.getLogger(__name__)


def migrate_nested_internals(internals_dir: Path) -> dict[str, int]:
    """Move files out of ``<internals_dir>/agntspace/`` up into
    ``<internals_dir>/``, preserving relative paths, then prune the
    emptied nested tree.

    ``internals_dir`` is ``settings.vault_dir`` (``<root>/agntspace``).
    A nested ``agntspace/`` inside it is never legitimate — it only ever
    comes from the doubled-join bug this module exists to clean up.

    Returns counters: ``moved`` / ``skipped`` (destination existed or move
    failed) / ``pruned_dirs``. All-zero when there is nothing to do.
    """
    result = {"moved": 0, "skipped": 0, "pruned_dirs": 0}
    try:
        internals_dir = Path(internals_dir)
        nested = internals_dir / "agntspace"
        if not nested.is_dir():
            return result

        for src in sorted(p for p in nested.rglob("*") if p.is_file()):
            rel = src.relative_to(nested)
            dst = internals_dir / rel
            if dst.exists():
                # Both locations have data — leave the nested copy for a
                # human to reconcile rather than clobber either side.
                log.warning(
                    "nested-internals sweep: destination exists, leaving %s in place",
                    src,
                )
                result["skipped"] += 1
                continue
            try:
                dst.parent.mkdir(parents=True, exist_ok=True)
                src.replace(dst)  # same volume — atomic rename
                result["moved"] += 1
                log.info("nested-internals sweep: moved %s -> %s", src, dst)
            except OSError:
                log.exception("nested-internals sweep: failed to move %s", src)
                result["skipped"] += 1

        # Prune emptied directories bottom-up (rmdir refuses non-empty).
        dirs = sorted(
            (p for p in nested.rglob("*") if p.is_dir()),
            key=lambda p: len(p.parts),
            reverse=True,
        )
        for d in [*dirs, nested]:
            try:
                d.rmdir()
                result["pruned_dirs"] += 1
            except OSError:
                pass  # non-empty (skipped files remain) — leave it

        if result["moved"] or result["skipped"]:
            log.warning(
                "nested-internals sweep: moved=%d skipped=%d pruned_dirs=%d under %s",
                result["moved"],
                result["skipped"],
                result["pruned_dirs"],
                internals_dir,
            )
    except Exception:
        # Never block boot on cleanup.
        log.exception("nested-internals sweep: unexpected failure (boot continues)")
    return result
