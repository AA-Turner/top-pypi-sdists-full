"""Purge search-index docs whose vault file no longer exists on disk.

`index_vault()` only walks files that EXIST, so a vault file deleted through
any path that isn't ``POST /api/privacy/forget/date-range`` — a manual delete,
a move, a rename, a retired KB, a migration cleanup — leaves its rows behind
FOREVER in ``vault_fts.content`` / ``vault_embeddings.chunk_text``: still
FTS-MATCHable, still vector-ranked, still injectable into the agent's
``# Relevant Memories`` block. 1,675 such docs on the live vault (2026-07-15),
8.3% of 20,178 indexed FILE docs.

Third layer of the same defense as ``purge_orphan_message_docs``: the delete
path purges what it knows about, this repairs everything else.

WHY THIS IS GATED, AND WHY THE GATES ARE THE FEATURE
----------------------------------------------------
``Path.is_file() == False`` is NOT proof of deletion. It is equally what a
transient mount failure, a permission error, a half-initialised VaultPaths, or
a mis-set ``root_dir`` looks like — and under those, EVERY file looks gone. An
ungated sweep would wipe the whole index, unrecoverable without a full
re-index AND a full re-embed (~2.5h on this vault). So absence never authorizes
a delete here; only positive confirmation that the directory is READABLE and
the file is genuinely not in it does.

The tempting gate — "refuse to prune a root that's mostly orphaned" — is
WRONG, and the live vault proves it: ``career`` is 67% orphaned (a migration
cleaned up duplicate ``-2.md``/``-3.md`` items) and ``inbox`` is 100% orphaned
(a drop-zone; files are copied out by design). Both legitimate. That gate would
have refused exactly the two roots that most needed pruning. Readability is the
honest signal; orphan share is not.

Strategy (thresholds, switches, empty-root allowlist) lives in
``defaults/skills/_meta/index-orphan-prune/config/prune.yaml`` per Rule 12.
"""

from __future__ import annotations

import asyncio
import logging
import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

_SKILL = "index-orphan-prune"
_CONFIG_FILE = "prune.yaml"

# Fallbacks used only when the skill YAML is unreadable. Deliberately
# CONSERVATIVE: a missing config must never widen the blast radius. Mirrors
# prune.yaml — keep in sync.
_FALLBACK: dict[str, Any] = {  # arch:deterministic — degraded-mode safety floor
    "enabled": True,
    "dry_run": False,
    "max_prune_fraction": 0.35,
    "max_prune_per_pass": 5000,
    "min_prune_floor": 50,
    "roots_allowed_empty": ["inbox"],
}


@dataclass
class PruneReport:
    """What the sweep did, and — as importantly — what it refused to do.

    Rule 20: a sweep that silently skipped half the vault while reporting a
    tidy number is exactly the lie this project forbids. Every skip is counted
    and named.
    """

    candidates: int = 0
    pruned_keyword: int = 0
    pruned_semantic: int = 0
    skipped_unreadable_root: int = 0
    skipped_unreadable_parent: int = 0
    skipped_roots: list[str] = field(default_factory=list)
    aborted_reason: str = ""
    dry_run: bool = False

    def to_dict(self) -> dict:
        return {
            "candidates": self.candidates,
            "pruned_keyword": self.pruned_keyword,
            "pruned_semantic": self.pruned_semantic,
            "skipped_unreadable_root": self.skipped_unreadable_root,
            "skipped_unreadable_parent": self.skipped_unreadable_parent,
            "skipped_roots": sorted(self.skipped_roots),
            "aborted_reason": self.aborted_reason,
            "dry_run": self.dry_run,
        }


def _load_config(skill_loader) -> dict[str, Any]:
    if skill_loader is None:
        return dict(_FALLBACK)
    try:
        loaded = skill_loader.load_skill_config_file(_SKILL, _CONFIG_FILE)
    except Exception:
        log.warning(
            "index-orphan-prune: config unreadable — falling back to the "
            "conservative built-in defaults", exc_info=True,
        )
        return dict(_FALLBACK)
    if not isinstance(loaded, dict):
        return dict(_FALLBACK)
    cfg = dict(_FALLBACK)
    cfg.update(loaded)
    return cfg


def _is_file_doc(doc_id: str) -> bool:
    """FILE docs only. ``messages:{id}`` is not a file and has its own sweep.

    Checked on the FIRST segment: a real path can contain a colon on POSIX,
    but a doc-id namespace prefix always sits ahead of the first slash.
    """
    return ":" not in doc_id.split("/", 1)[0]


def _dir_listing(d: Path) -> set[str] | None:
    """Names in ``d``, or None if it cannot be listed.

    None means "cannot determine" — never "empty". Collapsing those two is the
    bug this whole module exists to avoid.
    """
    try:
        with os.scandir(d) as it:
            return {e.name for e in it}
    except OSError:
        return None


def find_orphans(
    indexed_paths: list[str],
    paths,
    cfg: dict[str, Any],
    report: PruneReport,
    *,
    stop: threading.Event | None = None,
) -> list[str]:
    """Return doc-ids that are CONFIRMED absent, never merely un-stat-able.

    Two gates, in order — the root gate is first because it is the one that
    catches a whole vault going away, which is the failure that actually
    matters. A per-doc check alone would happily prune 20,000 docs one at a
    time while the drive was unplugged.

    Pure synchronous filesystem work — one ``realpath`` per doc plus one
    listing per folder, minutes on a 30,000-doc vault — so it runs in a worker
    thread, never on the event loop. ``stop`` lets the awaiting task end it
    early at shutdown: a thread cannot be cancelled, and an executor thread
    still walking the vault keeps the interpreter from exiting.
    """
    allowed_empty = set(cfg.get("roots_allowed_empty") or [])
    file_docs = [p for p in indexed_paths if _is_file_doc(p)]

    # ── Gate 1: root readability, decided ONCE per root ──
    root_ok: dict[str, bool] = {}
    for doc in file_docs:
        root = doc.split("/", 1)[0]
        if root in root_ok:
            continue
        try:
            root_dir = paths.resolve(root)
        except Exception:
            root_ok[root] = False
            continue
        listing = _dir_listing(root_dir)
        if listing is None:
            # Missing or unreadable: could be unmounted, could be a permission
            # blip. Either way we cannot tell deletion from unavailability.
            root_ok[root] = False
            continue
        if not listing and root not in allowed_empty:
            # Present but empty, and not a root that's empty by design. A vault
            # root that lost every file is far more likely a mount/sync fault
            # than a user deleting everything, so fail closed.
            root_ok[root] = False
            continue
        root_ok[root] = True

    for root, ok in root_ok.items():
        if not ok:
            report.skipped_roots.append(root)

    # ── Gate 2: per-doc positive confirmation ──
    orphans: list[str] = []
    parent_cache: dict[Path, set[str] | None] = {}
    for doc in file_docs:
        if stop is not None and stop.is_set():
            return []  # the caller was cancelled; its await already raised
        root = doc.split("/", 1)[0]
        if not root_ok.get(root, False):
            report.skipped_unreadable_root += 1
            continue
        try:
            phys = paths.resolve(doc)
        except Exception:
            report.skipped_unreadable_parent += 1
            continue

        parent = phys.parent
        if parent not in parent_cache:
            parent_cache[parent] = _dir_listing(parent)
        listing = parent_cache[parent]

        if listing is None:
            # The parent is gone or unreadable. The root gate already proved
            # the ROOT is healthy, so a missing subfolder here is a real
            # deletion — but an unreadable one is not, and scandir cannot tell
            # us which. Distinguish by asking the parent whether it exists.
            try:
                if parent.exists():
                    # Exists but unlistable ⇒ permissions ⇒ cannot determine.
                    report.skipped_unreadable_parent += 1
                    continue
            except OSError:
                report.skipped_unreadable_parent += 1
                continue
            # Root healthy + parent genuinely absent ⇒ the folder was deleted.
            orphans.append(doc)
            continue

        if phys.name not in listing:
            orphans.append(doc)

    return orphans


async def prune_orphan_file_docs(
    *,
    vault_search,
    vault_embeddings,
    paths,
    skill_loader=None,
    dry_run: bool | None = None,
) -> PruneReport:
    """Purge every index tier of docs whose file is confirmed gone.

    Fail-soft and never raises into the caller: this runs at boot, and an
    index-maintenance sweep must not be able to take the server down.
    """
    cfg = _load_config(skill_loader)
    effective_dry = cfg.get("dry_run", False) if dry_run is None else dry_run
    report = PruneReport(dry_run=bool(effective_dry))

    if not cfg.get("enabled", True):
        report.aborted_reason = "disabled by config"
        return report
    if vault_search is None or paths is None:
        report.aborted_reason = "search tier or vault paths unavailable"
        return report

    try:
        indexed = await vault_search.list_indexed_paths()
    except Exception:
        log.warning("index-orphan-prune: could not read the index", exc_info=True)
        report.aborted_reason = "index unreadable"
        return report

    total_file_docs = sum(1 for p in indexed if _is_file_doc(p))
    stop = threading.Event()
    try:
        orphans = await asyncio.to_thread(find_orphans, indexed, paths, cfg, report, stop=stop)
    except asyncio.CancelledError:
        stop.set()  # end the walk too, or the executor keeps the process alive
        raise
    report.candidates = len(orphans)

    if not orphans:
        return report

    # ── Gate 3: blast radius. Whichever limit binds first wins. ──
    #
    # The FRACTION is meaningless on a small denominator: on a 2-doc vault a
    # single legitimate deletion is 50%, so a fraction-only cap would refuse to
    # ever prune a small vault — the gate would be permanently stuck on exactly
    # the vaults where a wipe is least catastrophic. `min_prune_floor` is the
    # absolute count below which the fraction is not consulted, because N docs
    # is not a mass wipe at any denominator. The root + parent gates remain in
    # force underneath it; this is a backstop, not the primary defense.
    max_frac = float(cfg.get("max_prune_fraction", 0.35))
    max_abs = int(cfg.get("max_prune_per_pass", 5000))
    floor = int(cfg.get("min_prune_floor", 50))
    frac = (len(orphans) / total_file_docs) if total_file_docs else 1.0
    over_fraction = frac > max_frac and len(orphans) > floor
    if over_fraction or len(orphans) > max_abs:
        report.aborted_reason = (
            f"blast-radius cap: {len(orphans)} candidates = {frac:.1%} of "
            f"{total_file_docs} indexed file docs (caps: {max_frac:.0%} / "
            f"{max_abs}). Pruned nothing."
        )
        # WARNING, not debug: a tripped circuit breaker is a finding about the
        # engine or the vault, and it must not scroll past unread.
        log.warning("index-orphan-prune aborted — %s", report.aborted_reason)
        return report

    if effective_dry:
        return report

    for tier, sink, attr in (
        ("keyword", vault_search, "pruned_keyword"),
        ("semantic", vault_embeddings, "pruned_semantic"),
    ):
        if sink is None:
            continue
        try:
            setattr(report, attr, await sink.remove_paths(orphans))
        except Exception:
            log.warning(
                "index-orphan-prune: %s-tier purge failed — %d orphaned doc(s) "
                "may remain searchable until the next sweep",
                tier, len(orphans), exc_info=True,
            )

    log.info(
        "index-orphan-prune: purged %d orphaned doc(s) (keyword=%d semantic=%d) "
        "of %d indexed file docs; skipped %d under %d unreadable root(s)",
        len(orphans), report.pruned_keyword, report.pruned_semantic,
        total_file_docs, report.skipped_unreadable_root, len(report.skipped_roots),
    )
    return report


async def run_boot_orphan_prune(
    *,
    vault_search,
    vault_embeddings,
    paths,
    skill_loader=None,
) -> PruneReport | None:
    """The boot-time sweep, as a background task (2026-10-03).

    It used to be awaited inside the lifespan, before the server could bind its
    port, in every process: on a 30,584-doc vault the web port stayed closed
    15+ minutes. ``main.py`` now schedules this in the ONE owning process
    (``process_mode.should_own_index_maintenance``) after ``index_vault()`` has
    run, and never waits for it. Fail-soft: it logs and returns, it never
    raises into the task. Cancellation (shutdown) propagates.
    """
    started = time.monotonic()
    try:
        report = await prune_orphan_file_docs(
            vault_search=vault_search,
            vault_embeddings=vault_embeddings,
            paths=paths,
            skill_loader=skill_loader,
        )
    except asyncio.CancelledError:
        raise
    except Exception:
        log.warning(
            "index-orphan-prune failed — deleted vault files may remain "
            "searchable until the next boot", exc_info=True,
        )
        return None
    if report.aborted_reason:
        log.warning("index-orphan-prune did not run: %s", report.aborted_reason)
    else:
        log.info(
            "index-orphan-prune finished in %.1fs: %d candidate(s), %d skipped under "
            "unreadable roots", time.monotonic() - started, report.candidates,
            report.skipped_unreadable_root,
        )
    return report
