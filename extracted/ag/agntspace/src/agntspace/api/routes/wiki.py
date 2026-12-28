"""Personal Wiki API — unified access to all knowledge bases.

Unified view across all KBs: articles, people, categories, search, recent changes.
The wiki is maintained by the agent — user reads, agent writes.
"""

from __future__ import annotations

import asyncio
import logging
import re
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel

from agntspace.infra.path_security import confine_or_403
from agntspace.infra.sync_offload import run_sync_service
from agntspace.kb.stub_detect import is_stub_article
from agntspace.text.excerpt import article_excerpt
from agntspace.vault.reader import set_frontmatter_field

log = logging.getLogger(__name__)

router = APIRouter(prefix="/wiki", tags=["wiki"])


def _to_logical(vault, physical_path: Path) -> str:
    """Convert a physical path to a logical vault-relative path."""
    if hasattr(vault, "paths") and vault.paths:
        return vault.paths.to_logical(physical_path)
    vault_dir = vault.vault_dir if hasattr(vault, "vault_dir") else vault._vault_dir
    return str(physical_path.relative_to(vault_dir)).replace("\\", "/")

# In-memory article cache (avoids re-reading 700+ files on every request)
_article_cache: dict = {
    # Per-KB raw records — the partition that makes single-KB writes cheap
    # (2026-07-15). kb_slug -> list[(record, [(target, snippet)])], exactly
    # what _build_raw_records returns for that KB's files.
    #
    # The problem it solves: invalidate_article_cache() empties "articles"
    # to force the next read to be FRESH rather than stale — deliberate,
    # and preserved. But that sent the next request down the blocking
    # cold path, re-reading EVERY KB's files (~5-7 s on a 1700-article
    # vault) because one KB changed. Now the untouched KBs' records
    # survive here, so the rebuild re-reads only the invalidated KB and
    # re-derives from the union.
    #
    # Only the EXPENSIVE half (disk read + frontmatter parse) is
    # partitioned. "articles" and "backlinks_index" below stay whole-vault
    # and are re-derived from the union of every KB's records on each
    # rebuild — so their contents are byte-identical to the
    # pre-partitioning behaviour. See _derive_articles_and_backlinks for
    # why the index must not be partitioned.
    "records_by_kb": {},
    # Identity of the vault "records_by_kb" was read from. KB slugs are not
    # unique across vaults ("main" exists in most), so records must never
    # be reused for a different vault — see _build_article_list_partitioned.
    "records_vault_id": None,
    # Per-KB (count, max mtime, mtime sum) stamp of the files each partition
    # was built from. A partition is reused only while its stamp still
    # matches disk — the cross-process freshness signal, since explicit
    # invalidation only ever reaches the process that made the write.
    "fingerprint_by_kb": {},
    "articles": [],
    "built_at": 0.0,
    "ttl": 60.0,
    "rebuilding": False,
    # Inverted index: { target_key -> [{slug, title, kb, snippet, source_path}, ...] }
    # target_key is one of: lowercased title, slug, kebab-normalised title.
    # All three are populated so a [[Display Name]] / [[slug]] / [[slug|alias]]
    # match in another article's content lands the same article on lookup.
    # Built once per cache rebuild — turns the previous O(N) per-click vault
    # walk in /article/{slug}/backlinks into O(1) dict lookup.
    "backlinks_index": {},
    # Vault handle stashed by warm_article_cache() so invalidate_article_cache()
    # can ALSO drop the VaultReader's 300 s list-files cache. Without this,
    # a freshly created article stayed invisible to GET/DELETE/search/list
    # for up to ~6 min (reader 300 s glob cache + wiki 60 s SWR compounded)
    # — found live 2026-06-11 (Anders Björk case). The 2026-05-13 TTL-only
    # list-cache design explicitly delegated freshness to explicit
    # invalidation; this stash is that wire.
    "vault": None,
}

# Single-flight lock for the cold-cache build path. Without it, a startup
# warm thread + a concurrent /api/wiki/article click both see articles==[]
# and EACH run the full _build_article_list independently — under the GIL
# that doubles the wall-clock build time (measured 7.6 s instead of ~3 s
# for the warm-thread-alone case). With this lock, the second caller waits
# on the first, then returns immediately seeing the populated cache.
import threading as _threading  # noqa: E402, PLC0415

_article_cache_build_lock: _threading.Lock = _threading.Lock()

# Belt-and-braces GIL yield cadence for _build_article_list's read loop.
# The walk-pruning fix in VaultReader removed the 120 s glob, but reading +
# frontmatter-parsing ~hundreds of live wiki files still holds the GIL on
# the build thread (warm thread or asyncio.to_thread worker). A periodic
# time.sleep(0) lets the main event-loop thread acquire the GIL between
# files, so /api/health stays responsive while the cache (re)builds. Same
# idiom as the graph-scan GIL yield (memory/graph.py).
_BUILD_ARTICLE_GIL_YIELD_EVERY: int = 50  # arch:deterministic — GIL-yield cadence; bounds event-loop starvation during the cache read loop


def _try_open_obsidian(path: Path) -> bool:
    """If *path* lives inside an Obsidian vault, open it via the
    ``obsidian://`` URI scheme. Works on Windows, macOS and Linux because
    the Obsidian desktop app registers the scheme on every platform it
    ships for. Returns True on success, False otherwise.

    **Refuses files inside dot-prefixed segments** (``.quarantine/``,
    ``.unsupported/``, ``.history/``, ``.archives/``, ``.obsidian/``) —
    Obsidian excludes hidden directories from its vault index, so firing
    an ``obsidian://open`` URI for such a file would land on Obsidian's
    own "File not found" error even though the file exists on disk.
    Returning False here lets the caller fall through to the OS default
    editor, which will actually open the file.
    """
    import subprocess
    import sys

    check = path.parent
    for _ in range(10):
        if (check / ".obsidian").is_dir():
            try:
                from urllib.parse import quote

                rel = path.relative_to(check)
                # If any segment between the vault root and the file starts
                # with a dot, Obsidian won't have indexed it. Skip and let
                # the OS default editor handle it.
                if any(part.startswith(".") for part in rel.parts):
                    return False
                rel_posix = str(rel).replace("\\", "/")
                obsidian_uri = (
                    f"obsidian://open?vault={quote(check.name)}&file={quote(rel_posix)}"
                )
                if sys.platform == "win32":
                    import os

                    os.startfile(obsidian_uri)  # type: ignore[attr-defined]
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", obsidian_uri])
                else:
                    subprocess.Popen(["xdg-open", obsidian_uri])
                return True
            except Exception:
                return False
        if check.parent == check:
            break
        check = check.parent
    return False


def _group_wiki_files_by_kb(vault) -> dict[str, list[Path]]:
    """Group every wiki file by its KB slug. One glob, then path math.

    The glob itself is cheap and already TTL-cached by the VaultReader;
    the cost this module cares about is reading + frontmatter-parsing the
    files, which is what the per-KB record cache avoids.
    """
    grouped: dict[str, list[Path]] = {}
    for f in _list_wiki_files(vault):
        kb = _extract_kb_slug(_kb_relative_path(f, vault))
        grouped.setdefault(kb, []).append(f)
    return grouped


def _vault_identity(vault) -> str:
    """Stable identity for *vault*, used to scope the per-KB record cache.

    The path, NOT ``id(vault)`` — a fresh VaultReader over the same vault
    must reuse the records, while a genuinely different vault must not.
    """
    paths = getattr(vault, "paths", None)
    root = getattr(paths, "root_dir", None) if paths else None
    if root is None:
        root = getattr(vault, "vault_dir", None) or getattr(vault, "_vault_dir", None)
    return str(root) if root is not None else ""


def _kb_fingerprint(files: list[Path]) -> tuple[int, float, float]:
    """A cheap "has this KB changed on disk" stamp: (count, max mtime, mtime sum).

    Stat only — no reads, no frontmatter parse. Measured on the owner's vault
    2026-09-20: 10,463 wiki files stat in 0.22 s warm, and this runs at most
    once per 60 s SWR tick on a background thread, so it costs far less than
    the one thing it prevents — serving a stale partition forever.

    All three terms are load-bearing. ``count`` alone misses an in-place edit;
    ``max`` alone misses a delete; a delete plus a create inside the same
    filesystem timestamp tick moves neither, which is what ``sum`` catches.
    """
    import os  # noqa: PLC0415

    count = 0
    newest = 0.0
    total = 0.0
    for f in files:
        try:
            m = os.stat(f).st_mtime
        except OSError:
            continue
        count += 1
        newest = max(newest, m)
        total += m
    return (count, newest, total)


def _build_article_list_partitioned(vault) -> tuple[list[dict], dict[str, list[dict]]]:
    """Rebuild the article list, re-reading only KBs that are stale or absent.

    The single build entry point for all three cache paths (cold,
    background-refresh, startup warm). A KB present in
    ``_article_cache["records_by_kb"]`` is reused without touching its files,
    but only while its ``_kb_fingerprint`` still matches disk; the rest are
    read fresh. ``invalidate_article_cache(kb_slug=...)`` drops exactly one
    KB's entry, so a write in THIS process re-reads one KB immediately instead
    of waiting for the next stat sweep to notice.

    Rebuilding the partition dict from the CURRENT grouping (rather than
    mutating in place) also prunes records for deleted/renamed KBs for
    free — a KB that no longer has files simply isn't in ``grouped``.

    Returns whole-vault (articles, backlinks_index) derived from the union
    of all partitions, so callers and consumers see no behavioural change.
    """
    grouped = _group_wiki_files_by_kb(vault)
    cached = _article_cache.get("records_by_kb") or {}

    # Records are scoped to the vault they were read from. KB slugs are
    # not globally unique — every vault tends to have a "main" — so
    # reusing records across vaults would serve one vault's articles for
    # another. Reachable in production (the user can switch vaults) and
    # in tests (each tmp_path vault reuses the same slugs), so this is a
    # correctness guard, not a tidiness one.
    vault_id = _vault_identity(vault)
    if _article_cache.get("records_vault_id") != vault_id:
        cached = {}
        _article_cache["fingerprint_by_kb"] = {}
        _article_cache["records_vault_id"] = vault_id

    # A cached partition is reused only while the KB's files are UNCHANGED on
    # disk (2026-09-20). Before this check, `kb in cached` alone was the whole
    # test, and `invalidate_article_cache` — the only thing that ever dropped a
    # partition — runs in the process that made the write. So an article the
    # WORKER ingested was never re-read by the web process: the 60 s SWR tick
    # rebuilt from the same stale records every time, and the article stayed
    # invisible to `/article/{slug}` for the life of the process. Stat'ing is
    # the cheapest cross-process freshness signal there is; it needs no IPC and
    # cannot go out of sync with the thing it describes.
    #
    # What this bounds, honestly: forever -> the VaultReader's 300 s list-files
    # TTL plus this cache's 60 s one, because a brand-new file is not in
    # `grouped` until that glob cache lapses (the TTL-only design is a
    # deliberate architectural commitment — see the long note in
    # `VaultReader.list_files`). Eventually-consistent, not instant. The
    # user-visible click is instant regardless, because under the read-flip it
    # resolves through articles.db, which the ingesting process wrote.
    stamps: dict[str, tuple[int, float, float]] = dict(
        _article_cache.get("fingerprint_by_kb") or {}
    )
    fresh: dict[str, list[tuple[dict, list[tuple[str, str]]]]] = {}
    fresh_stamps: dict[str, tuple[int, float, float]] = {}
    reread: list[str] = []
    for kb, files in grouped.items():
        stamp = _kb_fingerprint(files)
        fresh_stamps[kb] = stamp
        # `in` not `.get(...) or` — a KB with zero articles caches an
        # empty list, which is falsy and would re-read on every rebuild.
        if kb in cached and stamps.get(kb) == stamp:
            fresh[kb] = cached[kb]
        else:
            fresh[kb] = _build_raw_records(vault, files)
            reread.append(kb)
    _article_cache["records_by_kb"] = fresh
    _article_cache["fingerprint_by_kb"] = fresh_stamps

    union: list[tuple[dict, list[tuple[str, str]]]] = []
    for recs in fresh.values():
        union.extend(recs)
    log.debug(
        "Wiki cache rebuild: re-read %d/%d KB(s) %s, reused %d cached",
        len(reread), len(grouped), reread or "-", len(grouped) - len(reread),
    )
    return _derive_articles_and_backlinks(union)


def _build_article_list(vault) -> tuple[list[dict], dict[str, list[dict]]]:
    """Read all wiki files and build the article list + backlinks index.

    CPU-bound, runs in thread. Returns ``(articles, backlinks_index)``.

    The backlinks index is the inverted view of wikilinks: for every
    ``[[X]]`` we find inside an article's body, the SOURCE article is
    recorded under multiple lookup keys for X — slug (when resolvable
    via the title-map), lowercased raw text, and kebab-normalised text —
    so a click on any article finds its backlinks via O(1) dict lookup.
    The previous backlinks endpoint re-walked the whole wiki tree per
    click; on a 1700-article vault that was 2.7-4.8 s every time.

    Snippets (~160 chars around the first ``[[X]]`` match per source)
    are captured here once, not per-click, so the response is free.
    """
    raw_records = _build_raw_records(vault, _list_wiki_files(vault))
    return _derive_articles_and_backlinks(raw_records)


def _build_raw_records(
    vault, files: list[Path]
) -> list[tuple[dict, list[tuple[str, str]]]]:
    """Pass 1 — read *files* and capture (record, [(target, snippet)]) pairs.

    This is the EXPENSIVE half: it touches the disk once per file and
    parses frontmatter. Split out from ``_build_article_list`` so the
    per-KB cache can re-read exactly one KB's files instead of all
    ~1700 (2026-07-15). CPU-bound — call from a thread.

    Deliberately returns raw records rather than finished articles: the
    backlinks index needs a title-map spanning EVERY KB, so the derive
    step (pass 2) must run over the union of all KBs' records. Keeping
    the two halves separate is what lets the cache partition the costly
    half without partitioning the index (see ``_article_cache``).
    """
    import os
    import time

    raw_records: list[tuple[dict, list[tuple[str, str]]]] = []
    for _i, f in enumerate(files):
        # Cede the GIL periodically so the main event loop ticks while this
        # CPU-bound read+parse loop runs on the build thread.
        if _i and _i % _BUILD_ARTICLE_GIL_YIELD_EVERY == 0:
            time.sleep(0)
        result = _read_article_safe(vault, f)
        if not result:
            continue
        rel, meta, content = result
        content_text = content.strip()
        excerpt = article_excerpt(content_text)
        raw_links = re.findall(r"\[\[([^\]]+)\]\]", content_text)
        links = [lnk.split("|")[0].strip() for lnk in raw_links]

        # First-occurrence snippet per unique link target. Cap at 160 chars
        # (80 on each side) — same shape the original endpoint produced.
        per_target: dict[str, str] = {}
        for raw_link in raw_links:
            target_raw = raw_link.split("|")[0].strip()
            if not target_raw or target_raw in per_target:
                continue
            for needle in (f"[[{target_raw}]]", f"[[{raw_link}]]"):
                idx = content_text.find(needle)
                if idx >= 0:
                    start = max(0, idx - 80)
                    end = min(len(content_text), idx + len(needle) + 80)
                    per_target[target_raw] = (
                        content_text[start:end].replace("\n", " ").strip()
                    )
                    break

        try:
            mtime = os.path.getmtime(f)
        except OSError:
            mtime = 0.0

        record = {
            "slug": meta.get("slug") or re.sub(r"[^a-z0-9]+", "-", f.stem.lower()).strip("-"),
            "title": meta.get("title", f.stem),
            "category": meta.get("category", ""),
            "taxonomy_path": meta.get("taxonomy_path", ""),
            "entity_type": meta.get("entity_type", ""),
            "provenance": meta.get("provenance", ""),
            "status": meta.get("status", ""),
            "excerpt": excerpt,
            "links": links[:10],
            "sources": meta.get("sources", []),
            "path": rel,
            "kb": _extract_kb_slug(rel),
            "mtime": mtime,
            # Both fields exist for the pseudo-entity detector (Rule 21),
            # which needs "is this still an unfilled stub" AND "how long has
            # it been one". Computed HERE because this loop has already
            # parsed the frontmatter and body — a detector-side scan would
            # re-read every article in the vault to learn the same thing.
            "date_created": meta.get("date_created", meta.get("date", "")),
            "is_stub": is_stub_article(content),
        }
        raw_records.append((record, list(per_target.items())))

    return raw_records


def _derive_articles_and_backlinks(
    raw_records: list[tuple[dict, list[tuple[str, str]]]],
) -> tuple[list[dict], dict[str, list[dict]]]:
    """Pass 2 — derive the sorted article list + backlinks index.

    Pure in-memory over records pass 1 already read; touches no disk.
    That is what makes per-KB caching safe: this runs over the UNION of
    every KB's records on every rebuild, so the title-map and the
    backlinks index are always globally consistent — identical to the
    pre-partitioning behaviour. Cheap enough (~ms on 1700 articles) that
    re-deriving after a single-KB re-read costs nothing next to the 5-7 s
    of file I/O it avoids.

    Why global, not per-KB: a ``[[Display Name]]`` in KB-A routinely
    targets an article in KB-B, and resolving it needs B's titles. An
    index partitioned by source-KB would go stale whenever an article in
    ANOTHER KB is renamed; deriving from the union cannot.
    """
    articles = [rec for rec, _ in raw_records]
    articles.sort(key=lambda a: a["title"])

    # Title-map for resolving "[[Display Name]]" → canonical slug.
    title_to_slug: dict[str, str] = {}
    for a in articles:
        title_to_slug[a["title"].lower()] = a["slug"]
        derived = re.sub(r"[^a-z0-9]+", "-", a["title"].lower()).strip("-")
        if derived:
            title_to_slug[derived] = a["slug"]

    # Pass 2 — build the inverted index from raw_records (which preserve
    # the source/target snippet pairs we collected in pass 1, so we don't
    # re-read any files).
    backlinks_index: dict[str, list[dict]] = {}
    for source, target_snippets in raw_records:
        for target_raw, snippet in target_snippets:
            target_lc = target_raw.lower()
            target_kebab = re.sub(r"[^a-z0-9]+", "-", target_lc).strip("-")
            target_slug = (
                title_to_slug.get(target_lc)
                or title_to_slug.get(target_kebab)
                or target_kebab
            )
            entry = {
                "slug": source["slug"],
                "title": source["title"],
                "kb": source["kb"],
                "snippet": snippet,
                "source_path": source["path"],
            }
            # Index under every lookup key so /backlinks?slug=foo,
            # /backlinks?slug=Foo Bar, and /backlinks?slug=foo-bar all hit.
            # Dedup at lookup time, not here.
            for key in {target_slug, target_lc, target_kebab}:
                if key:
                    backlinks_index.setdefault(key, []).append(entry)

    return articles, backlinks_index


def _get_cached_articles(vault) -> list[dict]:
    """Return cached article list. Stale cache triggers background rebuild — never blocks."""
    import threading  # noqa: PLC0415
    import time  # noqa: PLC0415

    now = time.time()
    if _article_cache["articles"] and (now - _article_cache["built_at"]) < _article_cache["ttl"]:
        return _article_cache["articles"]

    # Stale — if we have old data, return it and rebuild in background
    if _article_cache["articles"] and not _article_cache["rebuilding"]:
        _article_cache["rebuilding"] = True

        def _rebuild():
            try:
                articles, backlinks_index = _build_article_list_partitioned(vault)
                _article_cache["articles"] = articles
                _article_cache["backlinks_index"] = backlinks_index
                _article_cache["built_at"] = time.time()
            finally:
                _article_cache["rebuilding"] = False

        threading.Thread(target=_rebuild, daemon=True).start()
        return _article_cache["articles"]  # return stale while rebuilding

    # No cached data — single-flight rebuild. The lock prevents the
    # startup warm thread + a concurrent first-click from both running
    # _build_article_list in parallel (GIL contention doubles wall time).
    # The first caller acquires the lock and builds; subsequent callers
    # wait on the lock, then re-check the cache and return the freshly
    # built result without redoing the work.
    with _article_cache_build_lock:
        # Re-check after acquiring the lock — another thread may have
        # populated the cache while we were waiting.
        if _article_cache["articles"]:
            return _article_cache["articles"]
        articles, backlinks_index = _build_article_list_partitioned(vault)
        _article_cache["articles"] = articles
        _article_cache["backlinks_index"] = backlinks_index
        _article_cache["built_at"] = time.time()
        return articles


def _get_cached_backlinks_index(vault) -> dict[str, list[dict]]:
    """Return the backlinks inverted index. Triggers article-cache build
    if needed (the index is built alongside articles in the same pass).
    """
    # Force-touch the article cache to ensure the index is populated.
    _get_cached_articles(vault)
    return _article_cache.get("backlinks_index") or {}


def warm_article_cache(vault) -> None:
    """Pre-warm the article cache at server startup. Call from lifespan.

    Uses the same single-flight lock as the cold-cache fast path so an
    early-arriving request that hits the cache while warming is in
    flight doesn't kick off a duplicate parallel build (which would
    double wall-clock time under GIL contention — measured 7.6 s vs
    3 s on a 1700-article vault).
    """
    import threading
    import time

    # Stash the vault so invalidate_article_cache() can cascade to the
    # reader's list-files cache (see _article_cache["vault"] comment).
    _article_cache["vault"] = vault

    def _warm():
        with _article_cache_build_lock:
            # If a request beat us to the build, skip — cache is fresh.
            if _article_cache["articles"]:
                return
            articles, backlinks_index = _build_article_list_partitioned(vault)
            _article_cache["articles"] = articles
            _article_cache["backlinks_index"] = backlinks_index
            _article_cache["built_at"] = time.time()
            log.debug(
                "Wiki article cache warmed: %d articles, %d backlink keys",
                len(articles),
                len(backlinks_index),
            )

    threading.Thread(target=_warm, daemon=True).start()


def invalidate_article_cache(kb_slug: str | None = None):
    """Call after any write operation that changes wiki articles.

    Clears cached articles + backlinks index so the next request rebuilds
    synchronously instead of returning stale data. ALSO drops the
    VaultReader's TTL list-files cache (when a vault was stashed by
    ``warm_article_cache``) — otherwise the rebuild re-globs through a
    stale 300 s listing and the "fresh" wiki cache still excludes files
    written in the last 5 minutes (2026-06-11 Anders Björk case).

    Pass ``kb_slug`` when the caller knows which KB it just wrote to: only
    that KB's cached file-reads are dropped, so the rebuild re-reads one
    KB instead of all of them (~5-7 s on a 1700-article vault). The user
    still sees fresh data — this changes only HOW MUCH is re-read, never
    WHETHER the next read is fresh.

    Omit ``kb_slug`` (the default, and what every legacy call site does)
    to drop every KB's records — identical to the pre-2026-07-15
    behaviour. When in doubt, omit it: a needless full re-read is slow but
    correct, whereas naming the WRONG KB would leave the changed KB's
    stale records cached and the write invisible until its 60 s TTL
    lapses. Correctness is the default; the fast path is opt-in.
    """
    if kb_slug:
        # Drop just this KB's file-reads; every other KB's survive and get
        # reused by _build_article_list_partitioned on the next rebuild.
        (_article_cache.get("records_by_kb") or {}).pop(kb_slug, None)
        (_article_cache.get("fingerprint_by_kb") or {}).pop(kb_slug, None)
    else:
        _article_cache["records_by_kb"] = {}
        _article_cache["fingerprint_by_kb"] = {}
    _article_cache["built_at"] = 0.0
    _article_cache["articles"] = []
    _article_cache["backlinks_index"] = {}
    vault = _article_cache.get("vault")
    if vault is not None:
        try:
            vault.invalidate_list_cache()
        except Exception:  # noqa: BLE001 — invalidation must never break the write path
            log.debug("invalidate_list_cache failed during article-cache invalidation", exc_info=True)
    # Phase 0.2 (2026-05-04) — `wiki_stats` aggregates over the article
    # cache (via `list_kbs`); when articles change, stats change too.
    invalidate_wiki_stats_cache()


# arch:short-ttl-cache — Phase 0.2 (2026-05-04). The `wiki_stats`
# endpoint is hit by every dashboard tile + every wiki page nav. With
# Phase 0.1's `list_kbs()` cache the underlying cost is already cheap,
# but a dedicated 30 s response cache (a) saves the sum + dict-build
# per call, (b) gives us a single response-level invalidation hook the
# UI can rely on, (c) protects against a future change that would make
# the aggregate compute heavier. The TTL is short and explicit
# invalidation wins immediately on any ingest/compile completion.
_wiki_stats_cache: dict = {
    "value": None,  # cached response dict, or None when invalidated
    "built_at": 0.0,
    "ttl": 30.0,
}


def invalidate_wiki_stats_cache():
    """Drop the cached wiki_stats response.

    Called from `invalidate_article_cache` automatically (article changes
    → stats change), and explicitly from kb_service mutation paths via
    `invalidate_kb_list_cache()` which fires this through the article-
    cache invalidation chain.
    """
    _wiki_stats_cache["value"] = None
    _wiki_stats_cache["built_at"] = 0.0


def _classify_and_enrich_articles(all_articles: list[dict], flat_nodes: list) -> list[dict]:
    """Shared helper: auto-classify every article that lacks a taxonomy_path,
    then project the subset of fields the tree + article endpoints need."""
    from agntspace.kb.taxonomy import classify_article

    out: list[dict] = []
    for a in all_articles:
        tp = a.get("taxonomy_path", "")
        if not tp:
            tp = classify_article(
                entity_type=a.get("entity_type", ""),
                category=a.get("category", ""),
                title=a.get("title", ""),
                flat_nodes=flat_nodes,
            )
        out.append({
            "slug": a["slug"],
            "title": a["title"],
            "taxonomy_path": tp,
            "category": a.get("category", ""),
            "entity_type": a.get("entity_type", ""),
            "provenance": a.get("provenance", ""),
            "kb": a.get("kb", ""),
        })
    return out


def _sql_articles_db(request: Request):
    """Return the live articles.db connection when the wiki read-flip is opted
    in (``[storage] articles_backend = "sqlite"``), else ``None``.

    The single shared gate for every Phase-3 wiki read-flip — replaces the
    inline ``settings + state + backend`` check duplicated at each call site so
    the opt-in condition lives in exactly one place.
    """
    settings = getattr(request.app.state, "settings", None)
    db = getattr(request.app.state, "articles_db", None)
    if db is not None and getattr(settings, "articles_backend", "files") == "sqlite":
        return db
    return None


def _rank_popular(articles: list[dict], limit: int, offset: int) -> dict:
    """Rank articles by inbound ``[[link]]`` count → ``{items, total, has_more}``.

    Pure function shared by the file path (over ``_get_cached_articles``) AND the
    articles.db read-flip (over ``sql_article_projection(with_links=True)``), so
    both produce byte-identical output. Each source article contributes its first
    10 raw link targets (the cap both inputs already apply); ``source_summary``
    pages and meta-slugs are excluded as both link sources and ranked targets.
    """
    # Index/catalog filenames, not real articles. `sources` is the legacy alias
    # kept through the 2026-04-27 sources→digests L1 rename. Local (not module-
    # level): these are structural slug identifiers, and keeping the set inside
    # the one shared ranker is still a single source of truth.
    meta_slugs = {"digests", "sources", "links", "index", "concepts", "catalog", "decisions"}
    link_counts: dict[str, int] = {}
    slug_titles: dict[str, str] = {}
    for a in articles:
        slug = a["slug"]
        if a.get("entity_type", "") == "source_summary" or slug in meta_slugs:
            continue
        slug_titles[slug] = a["title"]
        for link in a.get("links", []):
            link_slug = link.split("/")[-1].lower().replace(" ", "-")
            if link_slug not in meta_slugs:
                link_counts[link_slug] = link_counts.get(link_slug, 0) + 1
    ranked = [
        (slug, count)
        for slug, count in sorted(link_counts.items(), key=lambda x: x[1], reverse=True)
        if slug not in meta_slugs
    ]
    materialised = [
        {"slug": slug, "title": slug_titles.get(slug, slug.replace("-", " ").title()),
         "link_count": count}
        for slug, count in ranked
    ]
    total = len(materialised)
    safe_offset = max(0, offset)
    safe_limit = max(1, limit)
    sliced = materialised[safe_offset : safe_offset + safe_limit]
    return {"items": sliced, "total": total, "has_more": safe_offset + len(sliced) < total}


@router.get("/taxonomy")
async def get_taxonomy(request: Request, lite: bool = False) -> dict:
    """Return the knowledge taxonomy tree annotated with article counts.

    Query params:
        lite: when true, omit the inline ``articles`` list per node. The
            response still carries ``letter_counts`` so the client can
            render letter folders without fetching article payloads. The
            client is expected to lazy-fetch articles via
            ``/api/wiki/taxonomy/articles`` on demand. Cuts the payload
            dramatically at large article counts.

    Lite is the recommended mode for the UI tree at scale (10k+ articles);
    full mode is preserved for backward compatibility with any caller
    that still reads ``node.articles`` directly.
    """
    from agntspace.kb.taxonomy import (
        build_taxonomy_tree_with_counts,
        flatten_taxonomy,
        load_taxonomy,
    )

    skills_dir: Path | None = getattr(request.app.state, "skills_dir", None)
    if not skills_dir:
        return {"tree": [], "flat": []}

    vault = request.app.state.vault
    vault_dir = getattr(vault, "vault_dir", None) if vault else None

    tree = load_taxonomy(skills_dir, vault_dir=vault_dir)
    flat_nodes = flatten_taxonomy(tree)

    # SQL-primary slice 3.3-tail read-flip: annotate the (static, YAML-sourced)
    # tree from articles.db when opted in + live. The stored taxonomy_path is the
    # 3.3c effective-enriched column, so build_taxonomy_tree_with_counts over the
    # SQL projection is byte-identical to the file path below — without the FS walk.
    _articles_db = _sql_articles_db(request)
    if _articles_db is not None:
        from agntspace.infra.articles_db import sql_article_projection
        proj = await sql_article_projection(_articles_db)
        if proj is not None:
            return {
                "tree": build_taxonomy_tree_with_counts(tree, proj, lite=lite),
                "lite": lite,
            }

    # Phase 0.3 (2026-05-04) — off-loop. _get_cached_articles holds a
    # lock and runs _build_article_list synchronously on cold cache (the
    # 5-7 s FS walk on a 1700-article vault). Without to_thread it
    # starves the event loop and every concurrent request stalls.
    import asyncio  # noqa: PLC0415
    all_articles = await asyncio.to_thread(_get_cached_articles, vault)

    articles = _classify_and_enrich_articles(all_articles, flat_nodes)
    annotated_tree = build_taxonomy_tree_with_counts(tree, articles, lite=lite)
    return {"tree": annotated_tree, "lite": lite}


@router.get("/taxonomy/articles")
async def get_taxonomy_articles(
    request: Request,
    path: str,
    letter: str | None = None,
    offset: int = 0,
    limit: int = 200,
) -> dict:
    """Paginated article list for a single taxonomy path.

    Matches ``article.taxonomy_path == path`` EXACTLY. For descendant-
    inclusive filtering, the existing ``/api/wiki/articles?taxonomy_path=``
    endpoint is the right tool.

    Query params:
        path: exact taxonomy_path. ``"unclassified"`` matches articles
            with no taxonomy_path AND no category.
        letter: optional first-letter bucket (``"A"``-``"Z"`` or ``"#"``
            for non-letters). Mirror of the ``letter_counts`` keys on the
            taxonomy tree response.
        offset: pagination offset, 0-based.
        limit: max rows. Hard cap at 1000.

    Pairs with ``/taxonomy?lite=true`` — the client renders the letter
    folders from ``letter_counts`` and fetches each bucket's articles
    from this endpoint on demand.
    """
    from agntspace.kb.taxonomy import (
        articles_for_path,
        flatten_taxonomy,
        load_taxonomy,
    )

    skills_dir: Path | None = getattr(request.app.state, "skills_dir", None)
    if not skills_dir:
        return {"articles": [], "total": 0, "offset": offset, "limit": limit, "has_more": False}

    vault = request.app.state.vault

    # SQL-primary slice 3.3-tail read-flip: serve from the (3.3c effective-
    # enriched) articles.db projection when opted in + live. articles_for_path
    # over the SQL projection is byte-identical to the file path — no FS walk,
    # no per-read classification.
    _articles_db = _sql_articles_db(request)
    if _articles_db is not None:
        from agntspace.infra.articles_db import sql_article_projection
        proj = await sql_article_projection(_articles_db)
        if proj is not None:
            return articles_for_path(
                proj, path=path, letter=letter, offset=offset, limit=limit,
            )

    # Phase 0.3 (2026-05-04) — off-loop, see /taxonomy handler comment.
    import asyncio  # noqa: PLC0415
    all_articles = await asyncio.to_thread(_get_cached_articles, vault)

    tree = load_taxonomy(skills_dir)
    flat_nodes = flatten_taxonomy(tree)
    articles = _classify_and_enrich_articles(all_articles, flat_nodes)

    return articles_for_path(
        articles,
        path=path,
        letter=letter,
        offset=offset,
        limit=limit,
    )


@router.get("/taxonomy/slugs")
async def get_taxonomy_slugs(
    request: Request, path: str,
) -> dict:
    """Return every article slug under a taxonomy path (node + descendants).

    Replaces the client-side ``_collectTaxonomySlugs`` helper that used to
    walk the inline ``articles`` list of the full-mode tree. In lite mode
    the client no longer has that list, so this endpoint owns the
    prefix-match walk.

    Returns ``{slugs: [...], count: N}``.
    """
    from agntspace.kb.taxonomy import (
        flatten_taxonomy,
        load_taxonomy,
    )

    # SQL-primary slice 3.3d read-flip — articles.db when opted in + live.
    _articles_db = _sql_articles_db(request)
    if _articles_db is not None:
        from agntspace.infra.articles_db import sql_taxonomy_slugs
        sql_res = await sql_taxonomy_slugs(_articles_db, path)
        if sql_res is not None:
            return sql_res

    skills_dir: Path | None = getattr(request.app.state, "skills_dir", None)
    if not skills_dir:
        return {"slugs": [], "count": 0}

    vault = request.app.state.vault
    # Phase 0.3 (2026-05-04) — off-loop, see /taxonomy handler comment.
    import asyncio  # noqa: PLC0415
    all_articles = await asyncio.to_thread(_get_cached_articles, vault)

    vault_dir = getattr(vault, "vault_dir", None) if vault else None
    tree = load_taxonomy(skills_dir, vault_dir=vault_dir)
    flat_nodes = flatten_taxonomy(tree)
    articles = _classify_and_enrich_articles(all_articles, flat_nodes)

    slugs: list[str] = []
    path = path.strip()
    for art in articles:
        tp = art.get("taxonomy_path") or art.get("category") or ""
        if path == "unclassified":
            if tp == "":
                slugs.append(art.get("slug", ""))
        elif tp == path or tp.startswith(path + "/"):
            slugs.append(art.get("slug", ""))

    return {"slugs": [s for s in slugs if s], "count": len([s for s in slugs if s])}


# ── Taxonomy customization: pending proposals ────────────────────────


class _TaxonomyProposalRequest(BaseModel):
    path: str
    name: str
    description: str
    rationale: str = ""
    examples: list[str] | None = None


@router.get("/taxonomy/proposals")
async def list_taxonomy_proposals(request: Request) -> dict:
    """Return every pending agent-proposed taxonomy node, newest-first."""
    from agntspace.kb.taxonomy_proposals import list_pending, proposal_stats

    vault = request.app.state.vault
    vault_dir = getattr(vault, "vault_dir", None) if vault else None
    if not vault_dir:
        return {"proposals": [], "stats": {"pending_count": 0, "by_l1": {}, "newest": None}}
    return {
        "proposals": [p.to_dict() for p in list_pending(Path(vault_dir))],
        "stats": proposal_stats(Path(vault_dir)),
    }


@router.post("/taxonomy/proposals")
async def create_taxonomy_proposal(
    request: Request, body: _TaxonomyProposalRequest,
) -> dict:
    """Create a new pending taxonomy proposal (user-initiated path).

    Mirrors the agent tool's ``propose_node`` action so the user can submit
    proposals from the UI without going through chat. Always lands as
    ``proposed_by="user"`` so the audit trail is honest.
    """
    from agntspace.kb.taxonomy import flatten_taxonomy, is_valid_path, load_taxonomy
    from agntspace.kb.taxonomy_proposals import write_proposal

    vault = request.app.state.vault
    vault_dir = getattr(vault, "vault_dir", None) if vault else None
    if not vault_dir:
        raise HTTPException(status_code=503, detail="vault unavailable")

    skills_dir: Path | None = getattr(request.app.state, "skills_dir", None)
    if skills_dir:
        try:
            tree = load_taxonomy(skills_dir, vault_dir=Path(vault_dir))
            if is_valid_path(body.path, flatten_taxonomy(tree)):
                raise HTTPException(
                    status_code=409,
                    detail=f"node already exists: {body.path}",
                )
        except HTTPException:
            raise
        except Exception:
            log.exception("taxonomy validation failed")

    proposal, err = write_proposal(
        Path(vault_dir),
        path=body.path,
        name=body.name,
        description=body.description,
        rationale=body.rationale,
        proposed_by="user",
        examples=list(body.examples or []),
    )
    if err or proposal is None:
        raise HTTPException(status_code=400, detail=err or "failed to write proposal")
    return {"proposal": proposal.to_dict()}


@router.post("/taxonomy/proposals/{proposal_id}/approve")
async def approve_taxonomy_proposal(request: Request, proposal_id: str) -> dict:
    """Merge a pending proposal into the vault override file."""
    from agntspace.kb.taxonomy_proposals import approve_proposal

    vault = request.app.state.vault
    vault_dir = getattr(vault, "vault_dir", None) if vault else None
    if not vault_dir:
        raise HTTPException(status_code=503, detail="vault unavailable")

    ok, msg = approve_proposal(Path(vault_dir), proposal_id)
    if not ok:
        if msg == "not_found":
            raise HTTPException(status_code=404, detail="proposal not found")
        raise HTTPException(status_code=400, detail=msg)
    return {"approved": proposal_id, "message": msg}


@router.post("/taxonomy/proposals/{proposal_id}/reject")
async def reject_taxonomy_proposal(request: Request, proposal_id: str) -> dict:
    """Reject and remove a pending proposal."""
    from agntspace.kb.taxonomy_proposals import reject_proposal

    vault = request.app.state.vault
    vault_dir = getattr(vault, "vault_dir", None) if vault else None
    if not vault_dir:
        raise HTTPException(status_code=503, detail="vault unavailable")

    if not reject_proposal(Path(vault_dir), proposal_id):
        raise HTTPException(status_code=404, detail="proposal not found")
    return {"rejected": proposal_id}


# ── Taxonomy v1 → v2 migration (read-only preview) ───────────────────


@router.get("/taxonomy/migration/preview")
async def preview_taxonomy_migration(request: Request) -> dict:
    """Dry-run report — what every wiki article's taxonomy_path would become
    under the v1 → v2 migration. **Read-only**. No frontmatter is rewritten;
    no files are touched. Used by the UI / CLI to show the user what the
    apply step would do before they consent.

    Response shape:
        {total, changed, by_confidence: {deterministic, ambiguous,
         unclassified, unmapped}, by_old_path: {old: {new_path, confidence,
         reason, count, sample_slugs, changed}}}
    """
    from agntspace.kb.taxonomy_migration import plan_migration

    vault = request.app.state.vault
    if not vault:
        return {"total": 0, "changed": 0, "by_confidence": {}, "by_old_path": {}}

    # Phase 0.3 (2026-05-04) — off-loop, see /taxonomy handler comment.
    import asyncio  # noqa: PLC0415
    all_articles = await asyncio.to_thread(_get_cached_articles, vault)

    # plan_migration only needs slug + taxonomy_path, so the cached projection
    # is sufficient — no extra reads.
    return plan_migration(all_articles)


class _ApplyTaxonomyMigrationBody(BaseModel):
    confirm: bool = False
    confidence_filter: list[str] | None = None


@router.post("/taxonomy/migration/apply")
async def apply_taxonomy_migration(
    request: Request, body: _ApplyTaxonomyMigrationBody,
) -> dict:
    """**Destructive** — rewrites ``taxonomy_path`` frontmatter on every
    changed wiki article using the v1 → v2 mapping table.

    Requires ``confirm=true`` in the body. Use the preview endpoint first.
    Optional ``confidence_filter`` restricts which mappings apply (e.g.
    ``["deterministic"]`` skips ambiguous + unclassified).

    Per-article failures are collected and returned, never abort the batch.
    The wiki article cache is invalidated once at the end so the UI sees
    fresh paths on the next request.
    """
    from agntspace.kb.taxonomy_migration import apply_migration

    if not body.confirm:
        raise HTTPException(
            status_code=400,
            detail="set confirm=true to apply (destructive — rewrites article frontmatter)",
        )

    vault = request.app.state.vault
    kb_service = getattr(request.app.state, "kb_service", None)
    if not vault or not kb_service:
        raise HTTPException(status_code=503, detail="vault unavailable")

    # Don't trust the cache for a destructive op — read fresh from disk.
    # Phase 0.3 (2026-05-04) — off-loop so the migration's prep doesn't
    # starve the event loop for the 5-7 s the FS walk takes on a 1700-
    # article vault. The destructive part downstream is what actually
    # writes; the prep is read-only.
    import asyncio  # noqa: PLC0415
    all_articles, _ = await asyncio.to_thread(_build_article_list, vault)

    confidence_filter: set[str] | None = None
    if body.confidence_filter:
        confidence_filter = {c.strip() for c in body.confidence_filter if c.strip()}

    def _update(slug: str, new_path: str) -> None:
        # Pass content=None + metadata-only so kb_service.update_article
        # preserves the body and only rewrites frontmatter.
        kb_service.update_article(slug, None, {"taxonomy_path": new_path})

    result = await run_sync_service(apply_migration, 
        all_articles, _update, confidence_filter=confidence_filter,
    )
    invalidate_article_cache()
    return result


@router.get("/articles")
async def list_articles(
    request: Request,
    category: str | None = None,
    taxonomy_path: str | None = None,
    sort: str = "title",
    limit: int = 500,
    offset: int = 0,
) -> dict:
    """List wiki articles across all KBs (paginated).

    Returns ``{articles, total, has_more}``. ``total`` is the post-filter count;
    ``has_more`` is True when ``offset + len(articles) < total``. Callers that
    need every article should loop with ``offset += limit`` until ``has_more``
    flips to False (or use the safety cap of 50 pages = 25k articles by default).

    Filter by category (legacy) or taxonomy_path (hierarchical).
    taxonomy_path matches prefix — "science-technology" includes all children.
    Auto-classifies articles that lack taxonomy_path in frontmatter.
    """
    from agntspace.kb.taxonomy import classify_article, flatten_taxonomy, load_taxonomy

    vault = request.app.state.vault

    # SQL-primary slice 3.3b read-flip: serve from articles.db when opted in +
    # live. sql_list_articles returns None (→ file path below) for the cases it
    # can't reproduce faithfully (taxonomy_path filter needs auto-classification;
    # sort=links needs the capped-count quirk).
    _articles_db = _sql_articles_db(request)
    if _articles_db is not None:
        from agntspace.infra.articles_db import sql_list_articles
        sql_res = await sql_list_articles(
            _articles_db, category=category or "", taxonomy_path=taxonomy_path or "",
            sort=sort, limit=limit, offset=offset,
        )
        if sql_res is not None:
            return sql_res

    # Phase 0.3 (2026-05-04) — off-loop, see /taxonomy handler comment.
    import asyncio  # noqa: PLC0415
    all_articles = await asyncio.to_thread(_get_cached_articles, vault)

    # Apply taxonomy auto-classification if filtering by taxonomy
    flat_nodes: list | None = None
    if taxonomy_path:
        skills_dir: Path | None = getattr(request.app.state, "skills_dir", None)
        if skills_dir:
            tree = load_taxonomy(skills_dir)
            flat_nodes = flatten_taxonomy(tree)

    # Filter
    filtered = []
    for a in all_articles:
        tp = a.get("taxonomy_path", "")
        if not tp and flat_nodes:
            tp = classify_article(
                entity_type=a.get("entity_type", ""),
                category=a.get("category", ""),
                title=a.get("title", ""),
                flat_nodes=flat_nodes,
            )
        if category and a.get("category", "") != category:
            continue
        if taxonomy_path and not (tp == taxonomy_path or tp.startswith(taxonomy_path + "/")):
            continue
        filtered.append(a)

    # Sort
    if sort == "recent":
        filtered.sort(key=lambda a: a.get("mtime", 0), reverse=True)
    elif sort == "links":
        filtered.sort(key=lambda a: len(a.get("links", [])), reverse=True)
    # default: already sorted by title from cache

    total = len(filtered)
    safe_offset = max(0, offset)
    safe_limit = max(1, limit)
    sliced = filtered[safe_offset : safe_offset + safe_limit]
    return {
        "articles": sliced,
        "total": total,
        "has_more": safe_offset + len(sliced) < total,
    }


async def _named_article_path(request: Request, slug: str, path: str) -> str:
    """``path`` when it is the path of an article whose slug is ``slug``.

    AN ARTICLE'S ADDRESS IS ITS PATH; ITS SLUG IS ITS NAME (2026-11-23). A slug
    can be held by several articles: the same subject in two bases, two source
    pages for two files of one name, and pages created under a slug that was
    taken. Resolving a slug alone returns the first of them, so on the owner's
    wiki 198 listed articles could not be opened at all, and the reader sent
    ``?path=`` to a route that did not take it.

    A caller that names a file and misses gets a 404, never a namesake. The
    path is accepted only when the article index (the cache, else articles.db)
    lists it under this slug, so it cannot name an arbitrary vault file.
    """
    vault = request.app.state.vault
    articles = await asyncio.to_thread(_get_cached_articles, vault)
    if any(a.get("path") == path and a.get("slug") == slug for a in articles):
        return path
    db = _sql_articles_db(request)
    if db is not None:
        from agntspace.infra.articles_db import sql_article_slug_at

        if await sql_article_slug_at(db, path) == slug:
            return path
    raise HTTPException(
        status_code=404,
        detail={"code": "article_not_found", "message": f"No wiki article '{slug}' at {path}"},
    )


@router.get("/article/{slug}")
async def get_article(request: Request, slug: str, path: str = "") -> dict:
    """Get a single wiki article. ``path`` names the exact file (every list
    row carries it); without it the slug is resolved across all bases and the
    first article holding it is returned, as links and old addresses expect.

    The body runs in a worker thread (``asyncio.to_thread``) because every
    step underneath is synchronous filesystem I/O — disk reads, frontmatter
    parses, library globs, bibliography lookups. Without the thread hop,
    one slow article (cache miss → kb_service fallback that re-globs the
    whole vault) blocks the asyncio event loop for 5-10 seconds, starving
    every concurrent request behind it. Symptom in the UI: clicking
    article B while article A is still loading freezes the WHOLE wiki page.
    """
    import asyncio  # noqa: PLC0415

    # INDEX MISS FALLBACK (2026-09-20). The in-process article cache is
    # invalidated only by writes made in THIS process, so an article the
    # worker ingests is absent from it until the web process restarts — while
    # `/articles`, `/recent` and `/popular` already read it from articles.db
    # (slice 3.3b). The list showed a row this endpoint 404'd on, and the wiki
    # page's click did nothing at all. Ask the same index the lists use for the
    # path, and hand it to the sync body; the markdown is still what gets read.
    vault = request.app.state.vault
    if path:
        article_path = await _named_article_path(request, slug, path)
        return await asyncio.to_thread(_get_article_sync, request, slug, article_path)
    articles = await asyncio.to_thread(_get_cached_articles, vault)
    cached = next((a for a in articles if a["slug"] == slug), None)
    article_path = cached["path"] if cached else ""
    if not article_path:
        _articles_db = _sql_articles_db(request)
        if _articles_db is not None:
            from agntspace.infra.articles_db import sql_article_path
            article_path = await sql_article_path(_articles_db, slug) or ""

    if not article_path:
        from agntspace.kb.article_redirects import redirect_target

        article_path = await asyncio.to_thread(redirect_target, vault, slug)

    return await asyncio.to_thread(_get_article_sync, request, slug, article_path)


def _get_article_sync(request: Request, slug: str, article_path: str) -> dict:
    """Synchronous body of get_article. See get_article for the threading
    rationale. All filesystem I/O lives here.

    *article_path* is the logical vault path the caller resolved for *slug* —
    from the in-process cache, else from articles.db. Empty means neither index
    knows the slug, which is the only 404 this endpoint raises by lookup.
    """
    vault = request.app.state.vault

    # The slug was resolved by the caller, through the in-process article
    # cache and then articles.db. Neither index knowing it is a 404 — we do
    # NOT fall back to a wide glob. Both previous fallbacks (wiki-route
    # wide-glob AND ``kb_svc._find_article_by_slug``) globbed every wiki file
    # and read frontmatter from each, costing 5-15 s per miss on large vaults
    # AND blocking every concurrent request behind them: effectively a
    # self-DoS at vault scale.
    if not article_path:
        raise HTTPException(status_code=404, detail=f"Article not found: {slug}")

    # Still needed below for the [[link]] display-name -> slug map.
    articles = _get_cached_articles(vault)

    f = vault.vault_dir / article_path
    result = _read_article_safe(vault, f)
    if not result:
        # File listed in cache but no longer readable on disk (deleted
        # since the cache was built). Treat as 404 — caller should retry
        # after the cache TTL expires.
        raise HTTPException(status_code=404, detail=f"Article not readable: {slug}")
    rel, meta, content = result

    raw_links = re.findall(r"\[\[([^\]]+)\]\]", content)
    links = [lnk.split("|")[0].strip() for lnk in raw_links]

    # Resolve display-name links to canonical wiki slugs.
    # Build a case-insensitive title→slug map from the article cache.
    link_slugs: dict[str, str] = {}
    if links:
        _title_to_slug: dict[str, str] = {}
        for a in articles:
            _title_to_slug[a["title"].lower()] = a["slug"]
            # Also map slug-derived form (lowercase, spaces→hyphens)
            derived = re.sub(r"[^a-z0-9]+", "-", a["title"].lower()).strip("-")
            _title_to_slug[derived] = a["slug"]
        for display_name in links:
            key = display_name.lower()
            resolved = _title_to_slug.get(key)
            if not resolved:
                # Try kebab-case form
                derived_key = re.sub(r"[^a-z0-9]+", "-", key).strip("-")
                resolved = _title_to_slug.get(derived_key)
            link_slugs[display_name] = resolved or re.sub(r"[^a-z0-9]+", "-", key).strip("-")

    source_file = meta.get("source_file", "")
    library_path = meta.get("library_path", "")
    kb_slug = _extract_kb_slug(rel)

    # Derive source_url — web URL from frontmatter, or local library path
    source_url = meta.get("source_url", "")
    image_url = ""
    # Local file path for vault/library sources
    local_source = ""
    if source_file:
        if library_path:
            clean = library_path.replace("../../", "")
            local_source = f"knowledge/{kb_slug}/{clean}" if not clean.startswith("knowledge/") else clean
        else:
            try:
                found = vault.list_files(f"knowledge/{kb_slug}/library", f"**/{source_file}")
                if found:
                    local_source = _kb_relative_path(found[0], vault)
            except Exception:
                pass

        file_path = local_source or source_url
        if file_path and re.search(r"\.(png|jpg|jpeg|gif|webp|svg)$", source_file, re.I):
            image_url = file_path

    # Scan content for inline image references
    content_images: list[str] = []
    for img_match in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)", content):
        img_path = img_match.group(1)
        if img_path.startswith("../../"):
            img_path = f"knowledge/{kb_slug}/{img_path[6:]}"
        elif img_path.startswith("library/"):
            img_path = f"knowledge/{kb_slug}/{img_path}"
        if re.search(r"\.(png|jpg|jpeg|gif|webp|svg)$", img_path, re.I):
            content_images.append(img_path)

    if not image_url and content_images:
        image_url = content_images[0]

    # Resolve vault paths for all source files
    source_paths = _resolve_source_paths(request, meta.get("sources", []), kb_slug)
    vault_source = _resolve_vault_source(request, meta, kb_slug)

    # Build structured references from bibliography (proper data, no regex needed on client)
    _FAKE_DOMAINS = {"example.com", "localhost", "placeholder", "fake.com", "test.test"}

    def _is_fake(url: str) -> bool:
        return any(d in url.lower() for d in _FAKE_DOMAINS) if url else False

    references: list[dict] = []
    bib_svc = getattr(request.app.state, "bibliography_service", None)
    source_list = meta.get("sources", [])
    if bib_svc and source_list:
        for fname in source_list:
            bib = bib_svc.find_by_source(fname, kb_slug)
            ref: dict = {"source_file": fname}
            if bib:
                ref["title"] = bib.get("title", fname)
                ref["authors"] = bib.get("authors", [])
                ref["date"] = bib.get("date", "")
                ref["publisher"] = bib.get("publisher", "") if not _is_fake(bib.get("publisher", "")) else ""
                url = bib.get("url", "")
                ref["url"] = url if not _is_fake(url) else ""
            else:
                ref["title"] = fname
                ref["authors"] = []
                ref["date"] = ""
                ref["publisher"] = ""
                ref["url"] = ""
            # Resolve local vault path for the source file
            ref["local_path"] = ""
            vault_path = source_paths.get(fname, "")
            if vault_path:
                m = vault_path.replace("\\", "/")
                idx = m.find("agntspace-knowledge/")
                if idx >= 0:
                    ref["local_path"] = "knowledge/" + m[idx + len("agntspace-knowledge/"):]
            ref["is_local"] = bool(not ref["url"])
            references.append(ref)

    return {
        "slug": str(meta.get("slug") or slug),
        "title": meta.get("title", slug.replace("-", " ").title()),
        "category": meta.get("category", ""),
        "taxonomy_path": meta.get("taxonomy_path", ""),
        "entity_type": meta.get("entity_type", ""),
        "provenance": meta.get("provenance", ""),
        "content": content,
        "links": links,
        "link_slugs": link_slugs,
        "related": meta.get("related", []),
        "sources": meta.get("sources", []),
        "source_paths": source_paths,
        "references": references,
        "source_file": source_file,
        "library_path": library_path,
        "vault_source": vault_source,
        # The same files as paths the dock's file viewer can read (relative to
        # the vault root), so a click shows the file beside the article. Empty
        # when the file sits outside the vault; the UI then opens it on the
        # computer instead.
        "source_doc_paths": {
            name: doc for name, raw in source_paths.items() if (doc := dock_path(request, raw))
        },
        "vault_source_doc": dock_path(request, vault_source),
        "created_reason": meta.get("created_reason", ""),
        "source_url": source_url,
        "image_url": image_url,
        "images": content_images,
        # Files attached to this article (knowledge/<kb>/attachments/<slug>/),
        # newest first; bounded by what one person attaches to one page.
        "attachments": _article_attachments(vault, kb_slug, str(meta.get("slug") or slug)),
        "path": rel,
        "kb": kb_slug,
        "date_created": meta.get("date_created", meta.get("date", "")),
        "date_updated": meta.get("date_updated", ""),
        # Review status — the UI needs it to know whether to offer the
        # verify/reject verdict buttons. Defaults to "draft" to match how
        # the list endpoints already read this field.
        "status": meta.get("status", "draft"),
        "author": meta.get("author", ""),
        "agent": meta.get("agent", ""),
        # Three-language architecture v1.1 audit fields (source_summary pages)
        "content_language": meta.get("content_language", ""),
        "output_language": meta.get("output_language", ""),
        "language_policy": meta.get("language_policy", ""),
        "language_policy_source": meta.get("language_policy_source", ""),
        "language_adherence": meta.get("language_adherence", ""),
        "secondary_output_language": meta.get("secondary_output_language", ""),
        # Phase 4.5 — extractor provenance (source_summary pages). Empty
        # on legacy pre-4.5 sources; the UI uses presence to decide
        # whether to offer a "re-ingest with {tier}" button.
        "type_name": meta.get("type_name", ""),
        "extractor_id": meta.get("extractor_id", ""),
        "extractor_version": meta.get("extractor_version", ""),
    }


@router.get("/categories")
async def list_categories(request: Request) -> list[dict]:
    """List all categories with article counts.

    One ``GROUP BY`` over articles.db when the read-flip is on; otherwise a
    count over the cached article list (built in a thread, never on the event
    loop). It used to read every wiki file synchronously here: 57 s with the
    whole process stalled on a 7,880-article vault (audit 2026-12-13).
    """
    from agntspace.infra.articles_db import sql_category_counts

    categories = await sql_category_counts(_sql_articles_db(request))
    if categories is None:
        articles = await asyncio.to_thread(_get_cached_articles, request.app.state.vault)
        categories = {}
        for a in articles:
            cat = a.get("category") or ""
            categories[cat] = categories.get(cat, 0) + 1
    named: dict[str, int] = {}
    for cat, count in categories.items():
        name = cat or "uncategorized"
        named[name] = named.get(name, 0) + count
    return [{"name": name, "count": count} for name, count in sorted(named.items())]


@router.get("/people")
async def list_people(request: Request) -> list[dict]:
    """List all person entities in the wiki (articles with entity_type: person)."""
    vault = request.app.state.vault
    articles = await asyncio.to_thread(_get_cached_articles, vault)
    people = []
    for a in articles:
        if a.get("entity_type") == "person":
            people.append({
                "name": a["title"],
                "slug": a["slug"],
                "excerpt": a.get("excerpt", ""),
                "kb": a.get("kb", ""),
                "links": len(a.get("links", [])),
            })
    return sorted(people, key=lambda p: p["name"])


_RESOLVE_MAX_NAMES = 50


def match_wiki_names(names: list[str], rows: list[tuple[str, str]]) -> dict[str, str]:
    """Map each name to the slug of the article it names.

    A name matches, in this order: a slug exactly, a title exactly, a slug
    ignoring case, a title ignoring case (Unicode ``casefold``, so "Örebro"
    and "örebro" agree). ``rows`` are ``(slug, title)``; on a tie the first
    row wins, so callers pass them in a stable order. Names that match
    nothing are left out.
    """
    by_slug: dict[str, str] = {}
    by_title: dict[str, str] = {}
    by_slug_cf: dict[str, str] = {}
    by_title_cf: dict[str, str] = {}
    for slug, title in rows:
        if not slug:
            continue
        by_slug.setdefault(slug, slug)
        by_slug_cf.setdefault(slug.casefold(), slug)
        if title:
            by_title.setdefault(title, slug)
            by_title_cf.setdefault(title.casefold(), slug)
    out: dict[str, str] = {}
    for name in names:
        if not name:
            continue
        cf = name.casefold()
        hit = by_slug.get(name) or by_title.get(name) or by_slug_cf.get(cf) or by_title_cf.get(cf)
        if hit:
            out[name] = hit
    return out


@router.get("/resolve")
async def resolve_wiki_names(
    request: Request, names: list[str] = Query(default_factory=list),  # noqa: B008
) -> dict:
    """Resolve names (graph node labels, file names) to wiki article slugs.

    ``?names=A&names=B`` (at most 50) → ``{"resolved": {name: slug}}``; a name
    with no article is absent. The graph page asks for the node the user
    opens instead of downloading the whole article list to build a map (it
    fetched ``limit=5000`` and silently missed every article past 5,000,
    audit 2026-12-13).
    """
    wanted = [n for n in dict.fromkeys(names) if n][:_RESOLVE_MAX_NAMES]
    if not wanted:
        return {"resolved": {}}
    from agntspace.infra.articles_db import sql_slug_titles

    rows = await sql_slug_titles(_sql_articles_db(request))
    if rows is None:
        articles = await asyncio.to_thread(_get_cached_articles, request.app.state.vault)
        rows = sorted(
            (str(a.get("slug") or ""), str(a.get("title") or "")) for a in articles
        )
    return {"resolved": match_wiki_names(wanted, rows)}


def _query_tokens(q: str) -> list[str]:
    """Lowercase Unicode word tokens. Matches FTS5's tokenizer."""
    return [t.lower() for t in re.findall(r"\w+", q, re.UNICODE)]


def _title_word_match(title: str, query_tokens: list[str]) -> bool:
    """True iff every query token appears as a WHOLE WORD in the title.

    Critical for relevance: substring match would boost "Damascus" for query
    "dam". Word-boundary match means "dam" boosts "Teton Dam Failure" only.
    """
    if not query_tokens:
        return False
    title_tokens = {t.lower() for t in re.findall(r"\w+", title, re.UNICODE)}
    return all(t in title_tokens for t in query_tokens)


def _is_wiki_article_path(path_str: str) -> bool:
    """True iff the path is a real wiki article (not history / archive / hidden)."""
    norm = path_str.replace("\\", "/")
    if "/wiki/" not in norm:
        return False
    # Exclude any dot-prefixed segment (.history/, .archives/, .pytest_cache/, etc.).
    if any(part.startswith(".") for part in norm.split("/") if part):
        return False
    # Exclude index/catalog files.
    base = norm.rsplit("/", 1)[-1]
    if base.startswith("_") or base in {"_index.md", "_concepts.md"}:
        return False
    return True


@router.get("/search")
async def search_wiki(request: Request, q: str, limit: int = 20, offset: int = 0) -> dict:
    """Full-text search across all wiki articles.

    Two-tier engine:

    1. **FTS5 via VaultSearch** — proper word-boundary tokenization + BM25
       ranking. Restricted to wiki paths via post-filter. Title matches get
       a word-boundary boost so "dam" prefers "Teton Dam Failure" over
       "Damascus" or "damaged".
    2. **Substring fallback** — when FTS5 is unavailable (vault_search not
       wired), returns 0 hits, OR raises, the legacy substring scan keeps
       working. Same behavior as before for fresh vaults.

    Returns ``{items, total, has_more}`` per CLAUDE.md Rule 20 — counts never
    silently cap. ``total`` is the post-filter, post-sort count.
    """
    vault = request.app.state.vault
    vault_search = getattr(request.app.state, "vault_search", None)

    q_stripped = q.strip()
    query_tokens = _query_tokens(q_stripped)
    if not q_stripped or not query_tokens:
        return {"items": [], "total": 0, "has_more": False}

    # Tier 1: FTS5 with BM25 + word-boundary title boost.
    fts_items: list[dict] = []
    if vault_search is not None:
        try:
            # Over-fetch — wiki articles are a subset of all vault files,
            # so we filter post-hoc and need headroom.
            raw = await vault_search.search(q_stripped, limit=max(200, (limit + offset) * 4))
        except Exception:
            log.exception("Wiki FTS5 search failed; falling back to substring")
            raw = []

        articles = await asyncio.to_thread(_get_cached_articles, vault)
        articles_by_path = {a["path"]: a for a in articles}

        for r in raw:
            path = r.get("path") or ""
            if not _is_wiki_article_path(path):
                continue
            cached = articles_by_path.get(path)
            if not cached:
                continue
            title = cached.get("title", r.get("title", ""))
            # FTS5 BM25 ranks are negative (lower = better match). Convert
            # to a positive score so the rest of the pipeline can rank
            # uniformly: higher = better.
            base_score = -float(r.get("score", 0.0) or 0.0)
            # Word-boundary title boost. Substring would mis-fire on
            # "Damascus" / "damaged"; tokenized match is precise.
            if _title_word_match(title, query_tokens):
                base_score += 10.0
            snippet = r.get("snippet") or cached.get("excerpt", "")[:200]
            fts_items.append({
                "slug": cached["slug"],
                "title": title,
                "category": cached.get("category", ""),
                "snippet": snippet,
                "score": base_score,
                "kb": cached.get("kb", ""),
            })

    if fts_items:
        fts_items.sort(key=lambda x: x["score"], reverse=True)
        total = len(fts_items)
        safe_offset = max(0, offset)
        safe_limit = max(1, limit)
        sliced = fts_items[safe_offset : safe_offset + safe_limit]
        return {
            "items": sliced,
            "total": total,
            "has_more": safe_offset + len(sliced) < total,
            "engine": "fts5",
        }

    # Tier 2: legacy substring fallback (fresh vault / FTS5 returned nothing).
    # Word-boundary tokenized so we don't regress to "Damascus" matching "dam".
    query_lower = q_stripped.lower()
    results: list[dict] = []
    articles = await asyncio.to_thread(_get_cached_articles, vault)

    for a in articles:
        path = a.get("path", "")
        if not _is_wiki_article_path(path):
            continue
        title = a.get("title", "")
        excerpt = a.get("excerpt", "")

        score = 0.0
        if _title_word_match(title, query_tokens):
            score += 10.0
        if query_lower in excerpt.lower():
            score += 3.0

        # Always read body for content occurrences — title/excerpt match
        # alone shouldn't suppress a deep body match's contribution.
        f = vault.vault_dir / path
        file_result = _read_article_safe(vault, f)
        content = file_result[2] if file_result else excerpt
        content_lower = content.lower()

        # Count whole-word occurrences of every query token in body.
        body_tokens = re.findall(r"\w+", content_lower, re.UNICODE)
        body_token_set = set(body_tokens)
        body_token_count = sum(1 for t in body_tokens if t in query_tokens)
        if all(t in body_token_set for t in query_tokens):
            score += min(body_token_count, 8)

        if score == 0:
            continue

        # Snippet from body match if present, else excerpt.
        first_token = query_tokens[0]
        idx = content_lower.find(first_token)
        if idx >= 0:
            start = max(0, idx - 80)
            end = min(len(content), idx + 120)
            snippet = content[start:end].strip()
            if start > 0:
                snippet = "..." + snippet
            if end < len(content):
                snippet += "..."
        else:
            snippet = excerpt

        results.append({
            "slug": a["slug"],
            "title": title,
            "category": a.get("category", ""),
            "snippet": snippet,
            "score": score,
            "kb": a.get("kb", ""),
        })

    results.sort(key=lambda r: r["score"], reverse=True)
    total = len(results)
    safe_offset = max(0, offset)
    safe_limit = max(1, limit)
    sliced = results[safe_offset : safe_offset + safe_limit]
    return {
        "items": sliced,
        "total": total,
        "has_more": safe_offset + len(sliced) < total,
        "engine": "substring",
    }


@router.get("/recent")
async def recent_changes(request: Request, limit: int = 20, offset: int = 0) -> dict:
    """Recently modified wiki articles. Returns ``{items, total, has_more}``."""
    vault = request.app.state.vault

    # SQL-primary slice 3.3b read-flip — articles.db when opted in + live.
    _articles_db = _sql_articles_db(request)
    if _articles_db is not None:
        from agntspace.infra.articles_db import sql_recent
        sql_res = await sql_recent(_articles_db, limit=limit, offset=offset)
        if sql_res is not None:
            return sql_res

    articles = await asyncio.to_thread(_get_cached_articles, vault)

    result = [
        {
            "slug": a["slug"],
            "title": a["title"],
            "modified": datetime.fromtimestamp(a.get("mtime", 0), tz=UTC).isoformat(),
            "kb": a.get("kb", ""),
        }
        for a in articles if a.get("mtime", 0) > 0 and a.get("entity_type") != "source_summary"
    ]
    result.sort(key=lambda a: a["modified"], reverse=True)
    total = len(result)
    safe_offset = max(0, offset)
    safe_limit = max(1, limit)
    sliced = result[safe_offset : safe_offset + safe_limit]
    return {
        "items": sliced,
        "total": total,
        "has_more": safe_offset + len(sliced) < total,
    }


@router.get("/popular")
async def popular_articles(request: Request, limit: int = 10, offset: int = 0) -> dict:
    """Most linked articles — articles that appear in the most [[links]] across the wiki.

    Returns ``{items, total, has_more}``.
    """
    vault = request.app.state.vault

    # SQL-primary slice 3.3-tail read-flip: rank from the articles.db projection
    # (links re-parsed from the stored body, same 10-link cap) when opted in +
    # live. _rank_popular is shared with the file path → byte-identical output.
    _articles_db = _sql_articles_db(request)
    if _articles_db is not None:
        from agntspace.infra.articles_db import sql_article_projection
        proj = await sql_article_projection(_articles_db, with_links=True)
        if proj is not None:
            return _rank_popular(proj, limit, offset)

    articles = await asyncio.to_thread(_get_cached_articles, vault)
    return _rank_popular(articles, limit, offset)


@router.get("/featured")
async def featured_article(request: Request) -> dict:
    """Featured article — the most recently compiled article with the most links."""

    vault = request.app.state.vault
    articles = await asyncio.to_thread(_get_cached_articles, vault)

    best = None
    best_score = -1.0
    for a in articles:
        link_count = len(a.get("links", []))
        excerpt_len = len(a.get("excerpt", ""))
        score = link_count + excerpt_len / 100
        if score > best_score and excerpt_len > 50:
            best_score = score
            best = {
                "slug": a["slug"],
                "title": a["title"],
                "category": a.get("category", ""),
                "excerpt": a.get("excerpt", ""),
                "link_count": link_count,
                "kb": a.get("kb", ""),
            }

    return {"article": best}


@router.get("/stats")
async def wiki_stats(request: Request) -> dict:
    """Overall wiki statistics.

    Body runs in a worker thread because ``kb_service.list_kbs()`` walks
    every KB folder and reads index frontmatter — synchronous filesystem
    I/O measured at ~1 s on a 3-KB / 1700-article vault. Without the
    thread hop this blocks the asyncio event loop for the whole call,
    starving every concurrent request behind it.

    arch:short-ttl-cache — Phase 0.2 (2026-05-04). Response is cached for
    `_wiki_stats_cache["ttl"]` (30 s) and invalidated by
    `invalidate_wiki_stats_cache()` (which is fired automatically by
    `invalidate_article_cache()` on every wiki write). Mutations win
    immediately; the TTL is the safety net for missed invalidations.
    """
    import asyncio  # noqa: PLC0415
    import time as _time  # noqa: PLC0415

    # Fast path — cached response within TTL.
    cached = _wiki_stats_cache["value"]
    if cached is not None and (_time.time() - _wiki_stats_cache["built_at"]) < _wiki_stats_cache["ttl"]:
        return cached

    kb_service = request.app.state.kb_service

    def _compute() -> dict:
        kbs = kb_service.list_kbs()
        total_articles = sum(kb.get("articles", 0) for kb in kbs)
        total_sources = sum(kb.get("sources", 0) for kb in kbs)
        return {
            "knowledge_bases": len(kbs),
            "total_articles": total_articles,
            "total_sources": total_sources,
            "kbs": kbs,
        }

    result = await asyncio.to_thread(_compute)
    _wiki_stats_cache["value"] = result
    _wiki_stats_cache["built_at"] = _time.time()
    return result


@router.get("/ingested")
async def recent_ingestions(request: Request, limit: int = 15, offset: int = 0) -> dict:
    """Recently ingested sources — shows what the agent has processed.

    Body runs in a worker thread because the underlying step (glob the
    wiki/digests + wiki/sources subtrees + read frontmatter from every
    matching file) is synchronous filesystem I/O measured at ~6.7 s on a
    1700-article vault. Without the thread hop this blocks the asyncio
    event loop for the whole call, starving every concurrent request
    behind it — exactly the "I clicked an article and it took 3 s"
    symptom on the wiki page bootstrap.

    Returns ``{items, total, has_more}``.
    """
    import asyncio  # noqa: PLC0415

    return await asyncio.to_thread(_recent_ingestions_sync, request, limit, offset)


def _recent_ingestions_sync(request: Request, limit: int, offset: int) -> dict:
    """Synchronous body of ``recent_ingestions``. All filesystem I/O lives here."""
    vault = request.app.state.vault
    items: list[dict] = []

    try:
        # Glob covers both the new `wiki/digests/` (post-rename, 2026-04-27)
        # and legacy `wiki/sources/` paths during the transition. Either
        # subdir layout is accepted; deduplicated via the slug check below.
        files = vault.list_files("knowledge", "**/wiki/digests/**/*.md")
        legacy = vault.list_files("knowledge", "**/wiki/sources/*.md")
        files = list(files) + list(legacy)
        files = [f for f in files if "/.archives/" not in str(f).replace("\\", "/")]
    except Exception:
        log.exception("Failed to list ingested sources")
        return {"items": [], "total": 0, "has_more": False}

    for f in files:
        if f.name.startswith(("_", ".")):
            continue
        result = _read_article_safe(vault, f)
        if not result:
            continue
        rel, meta, content = result
        date_created = meta.get("date_created", "")
        excerpt = ""
        for line in content.split("\n"):
            line = line.strip()
            if line and not line.startswith("#") and not line.startswith("-") and not line.startswith(">"):
                excerpt = line[:200]
                break
        items.append({
            "slug": meta.get("slug") or re.sub(r"[^a-z0-9]+", "-", f.stem.lower()).strip("-"),
            "title": meta.get("source_file", f.stem.replace("-", " ").title()),
            "category": meta.get("category", ""),
            "date": date_created,
            "excerpt": excerpt,
            "kb": _extract_kb_slug(rel),
        })

    items.sort(key=lambda a: a.get("date", ""), reverse=True)
    total = len(items)
    safe_offset = max(0, offset)
    safe_limit = max(1, limit)
    sliced = items[safe_offset : safe_offset + safe_limit]
    return {
        "items": sliced,
        "total": total,
        "has_more": safe_offset + len(sliced) < total,
    }


@router.get("/stale")
async def list_stale_articles(request: Request) -> list[dict]:
    """List all stale articles (source was deleted)."""
    vault = request.app.state.vault
    articles = await asyncio.to_thread(_get_cached_articles, vault)
    return [
        {"slug": a["slug"], "title": a["title"], "path": a.get("path", ""), "kb": a.get("kb", "")}
        for a in articles if a.get("status") == "stale"
    ]


class CreateArticleBody(BaseModel):
    kb_slug: str
    title: str
    content: str = ""
    entity_type: str = "concept"
    subdir: str | None = None


class UpdateArticleBody(BaseModel):
    content: str | None = None
    metadata: dict | None = None


class RenameArticleBody(BaseModel):
    new_title: str


@router.post("/article")
async def create_article(request: Request, body: CreateArticleBody) -> dict:
    """Create a new wiki article in a specific KB."""
    kb_service = request.app.state.kb_service
    try:
        result = await run_sync_service(kb_service.create_article, 
            body.kb_slug, body.title, body.content, body.entity_type, body.subdir,
        )
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e

    invalidate_article_cache()
    return result


@router.put("/article/{slug}")
async def update_article(
    request: Request, slug: str, body: UpdateArticleBody, path: str = "",
) -> dict:
    """Update a wiki article's content and/or metadata.

    ``path`` names the exact file, the same disambiguation as verify, reject
    and delete. Slugs are not unique, and a slug-only save writes into
    whichever namesake the scan reaches first.
    """
    if body.content is None and body.metadata is None:
        raise HTTPException(status_code=400, detail="Provide content and/or metadata to update")

    kb_service = request.app.state.kb_service
    try:
        result = await run_sync_service(
            kb_service.update_article, slug, body.content, body.metadata, path=path,
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e

    invalidate_article_cache()
    return result


# ── Stage E2 — inline AI actions in the wiki editor ────────────────────


class AiActionBody(BaseModel):
    """Payload for the inline ``/ai`` slash-menu commands. Caller sends:

      action:    one of the actions declared in
                 `wiki-ai-actions/config/actions.yaml` (summarize / extend /
                 translate / extract-actions / rephrase or any user-added
                 entry)
      selection: the text the user has highlighted in the editor
      context:   the surrounding article body (truncated server-side)
      params:    action-specific dict — e.g. `{target_lang: "Spanish"}`
                 for translate; ignored when the action declares no
                 `requires_param`.

    The endpoint is read-only — it returns the LLM output but does NOT
    write to the article. The frontend decides whether to insert.
    """
    action: str
    selection: str = ""
    context: str = ""
    params: dict | None = None


@router.post("/article/{slug}/ai-action")
async def ai_action(request: Request, slug: str, body: AiActionBody) -> dict:
    """Run a wiki inline AI action against a piece of selected text.

    Reads the action's prompt template + model tier + max_tokens from
    ``wiki-ai-actions/config/actions.yaml``. Substitutes ``{selection}``,
    ``{context}``, and any required params, dispatches via
    ``agent.process_task(model_tier=...)``, returns the result.

    Returns 400 if the action is not declared, 422 if a required param
    is missing. Truncates selection / context per the YAML limits with
    a ``truncated`` flag.
    """
    if not body.action.strip():
        raise HTTPException(status_code=400, detail="action is required")
    if not body.selection.strip():
        raise HTTPException(status_code=400, detail="selection is required")

    # `state.skills` is the name main.py assigns. Reading `skill_loader`
    # made this endpoint 503 on EVERY call, in every deployment.
    skill_loader = getattr(request.app.state, "skills", None)
    agent = getattr(request.app.state, "agent", None)
    if skill_loader is None or agent is None:
        raise HTTPException(status_code=503, detail="Agent not configured")

    # Verify article exists (don't proceed if slug is bogus).
    kb_service = request.app.state.kb_service
    try:
        article = kb_service.get_article(slug) if hasattr(kb_service, "get_article") else None
    except Exception:
        article = None
    # Don't fail-hard on missing article — the action is read-only and
    # the caller may have a stale slug. Just don't load context.
    article_metadata = (article or {}).get("metadata", {}) if article else {}

    # Load the action definitions from skill YAML.
    try:
        cfg = skill_loader.load_skill_config_file(
            "wiki-ai-actions", "actions.yaml",
        ) or {}
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to load wiki-ai-actions config: {e}",
        ) from e

    actions = (cfg.get("actions") or {})
    action_def = actions.get(body.action)
    if action_def is None:
        available = sorted(actions.keys())
        raise HTTPException(
            status_code=400,
            detail=f"Unknown action '{body.action}'. Available: {available}",
        )

    # Required params validation.
    requires_param = action_def.get("requires_param")
    params = body.params or {}
    required_list = (
        [requires_param] if isinstance(requires_param, str)
        else list(requires_param) if isinstance(requires_param, list)
        else []
    )
    missing = [p for p in required_list if not (params.get(p) or "").strip()]
    if missing:
        raise HTTPException(
            status_code=422,
            detail=f"Missing required params for {body.action}: {missing}",
        )

    # Truncation per YAML limits.
    max_sel = int(cfg.get("max_selection_chars", 16000))
    max_ctx = int(cfg.get("max_context_chars", 4000))
    selection = body.selection
    context_text = body.context
    truncated = False
    if len(selection) > max_sel:
        selection = selection[:max_sel]
        truncated = True
    if len(context_text) > max_ctx:
        context_text = context_text[:max_ctx]
        truncated = True

    # Resolve template + model tier with global defaults.
    defaults = cfg.get("defaults") or {}
    model_tier = action_def.get("model_tier") or defaults.get("model_tier", "fast")
    max_tokens = int(action_def.get("max_tokens") or defaults.get("max_tokens", 400))

    template = action_def.get("prompt_template") or ""
    if not template.strip():
        raise HTTPException(
            status_code=500,
            detail=f"Action '{body.action}' has no prompt_template",
        )

    # Format the prompt — defensive .format_map so missing placeholders
    # don't crash with a KeyError on the LLM call.
    try:
        format_args = {
            "selection": selection,
            "context": context_text,
            **{k: str(v) for k, v in params.items()},
        }
        prompt = template.format_map(_DefaultFormatDict(format_args))
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Template format failed: {e}",
        ) from e

    # Dispatch via process_task. max_tokens is informational — most
    # tiers honor LLM-side max_tokens via the provider config; we don't
    # thread it directly but the prompt asks for brevity.
    try:
        result_text = await agent.process_task(
            task=prompt,
            context="",
            model_tier=model_tier,
        )
    except Exception as e:  # noqa: BLE001
        log.exception("wiki ai-action %s failed: %s", body.action, e)
        raise HTTPException(
            status_code=500,
            detail=f"AI action failed: {e}",
        ) from e

    # Activity event so the agent sees inline-AI usage in its world model.
    try:
        activity = getattr(request.app.state, "activity_logger", None)
        if activity is not None:
            activity.log(
                category="user",
                action="wiki_ai_action",
                summary=f"User ran /{body.action} on '{slug}'",
                details={
                    "slug": slug,
                    "action": body.action,
                    "selection_length": len(selection),
                    "context_length": len(context_text),
                    "truncated": truncated,
                    "result_length": len(result_text or ""),
                    "model_tier": model_tier,
                },
                importance="low",
            )
    except Exception:
        pass

    return {
        "action": body.action,
        "result": result_text or "",
        "model_tier": model_tier,
        "max_tokens": max_tokens,
        "truncated": truncated,
        "article_title": article_metadata.get("title", slug),
    }


class _DefaultFormatDict(dict):
    """``str.format_map`` variant that returns ``{key}`` for missing keys
    instead of raising KeyError — makes templates robust to extra
    placeholders the YAML defines but the caller didn't supply."""
    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


@router.post("/article/{slug}/rename")
async def rename_article(request: Request, slug: str, body: RenameArticleBody) -> dict:
    """Rename a wiki article — updates file, slug, and all backlinks."""
    if not body.new_title.strip():
        raise HTTPException(status_code=400, detail="new_title is required")

    kb_service = request.app.state.kb_service
    try:
        result = await run_sync_service(kb_service.rename_article, slug, body.new_title.strip())
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e

    invalidate_article_cache()
    return result


@router.get("/article/{slug}/backlinks")
async def get_backlinks(request: Request, slug: str, include_list: bool = False, path: str = "") -> dict:
    """Count how many articles link to this slug/title. O(1) via cached
    inverted index built alongside the article cache.

    Pass ?include_list=true to also return the list of backlinking articles.

    The previous implementation re-walked the entire wiki tree per click
    (~1700 file reads on this vault) and took 2.7-4.8 s every time the
    user opened an article. The cached index is built once per article-
    cache TTL window and hit in <1 ms.
    """
    vault = request.app.state.vault

    from agntspace.kb.article_redirects import redirect_aliases, redirect_target

    articles = await asyncio.to_thread(_get_cached_articles, vault)
    cached = next((a for a in articles if a["path"] == path), None) if path else next(
        (a for a in articles if a["slug"] == slug), None,
    )
    target_path = cached["path"] if cached else path or await asyncio.to_thread(redirect_target, vault, slug)
    if cached is None and target_path:
        cached = next((a for a in articles if a["path"] == target_path), None)
    aliases = await asyncio.to_thread(redirect_aliases, vault, target_path)
    canonical_slug = cached["slug"] if cached else slug

    # SQL-primary storage slice 3.3 read-flip: serve backlinks from articles.db's
    # article_links edges when opted in (`[storage] articles_backend = "sqlite"`)
    # AND the substrate is live. Returns None → fall through to the file/cache
    # path below, so a fresh/absent articles.db degrades cleanly.
    _articles_db = _sql_articles_db(request)
    if _articles_db is not None:
        from agntspace.infra.articles_db import sql_backlinks
        sql_items = await sql_backlinks(_articles_db, canonical_slug, target_path=target_path, aliases=aliases)
        if sql_items is not None:
            sql_result = {"slug": slug, "backlink_count": len(sql_items)}
            if include_list:
                sql_result["backlinks"] = sql_items
            return sql_result

    title = cached["title"] if cached else slug.replace("-", " ").title()

    # Phase 0.3 (2026-05-04) — also off-loop. _get_cached_backlinks_index
    # touches _get_cached_articles internally; if that's cold-cache it
    # blocks the event loop. The to_thread above primes the cache so
    # this call hits the warm path, but the wrap is defensive (in case
    # of a TTL boundary or invalidation racing in between).
    index = await asyncio.to_thread(_get_cached_backlinks_index, vault)

    # Look up under every possible key shape: slug, title-lowercased,
    # kebab-of-title. The index was populated under all three. Dedup by
    # source_path because a single article can link to a target via
    # multiple keys (e.g. one [[Title]] AND one [[slug]] in the same body).
    keys = {
        slug,
        canonical_slug,
        slug.lower(),
        title.lower(),
        re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"),
    }
    keys.update(aliases)
    seen_paths: set[str] = set()
    items: list[dict] = []
    cached_path = cached.get("path") if cached else None
    for key in keys:
        for entry in index.get(key, ()):
            sp = entry.get("source_path", "")
            if sp == cached_path:  # ignore self-links
                continue
            if sp in seen_paths:
                continue
            seen_paths.add(sp)
            # Strip the index-only `source_path` field from the response
            # shape so the wire contract stays identical to the previous
            # implementation.
            items.append({
                "slug": entry["slug"],
                "title": entry["title"],
                "kb": entry["kb"],
                "snippet": entry.get("snippet", ""),
            })

    result: dict = {"slug": slug, "backlink_count": len(items)}
    if include_list:
        result["backlinks"] = items
    return result


@router.get("/article/{slug}/mentions")
async def get_article_mentions(
    request: Request,
    slug: str,
    context_type: str = "",
    limit: int = 100,
    offset: int = 0,
) -> dict:
    """Return narrative-source mentions of this entity.

    Phase 1 second-brain integration. Reads the SPO graph for triples
    where ``predicate=references`` and ``object=<entity_slug>``. Each
    triple's ``situational_context`` carries a snippet, the source-side
    context type (``journal_user``, ``eod_report``, ``decision``, etc.),
    and the offset of the match — the UI groups by ``context_type`` and
    renders snippets with deep links back to the source.

    Optional filters:

    - ``context_type`` — return only mentions tagged with this label
      (case-sensitive). Empty = all types.
    - ``limit`` / ``offset`` — paginate by recency (newest first).

    Returns ``{slug, total, has_more, items: [...], by_type: {...}}``
    where ``by_type`` is a count map for the panel badge UI.
    """
    graph = getattr(request.app.state, "knowledge_graph", None)
    if graph is None:
        return {
            "slug": slug,
            "total": 0,
            "has_more": False,
            "items": [],
            "by_type": {},
            "aggregate_totals": {},
        }

    # The article slug is the canonical entity slug for wiki articles —
    # references triples are keyed on that. The query is straightforward
    # because we only care about object=<slug>.
    triples_for_obj: list = []
    try:
        for triple in graph._triples:  # noqa: SLF001 — read-only snapshot
            if not isinstance(triple, dict):
                continue
            if triple.get("predicate") != "references":
                continue
            if triple.get("object") != slug:
                continue
            # Skip retracted/superseded — those shouldn't surface.
            if triple.get("epistemic_status") in {"retracted", "superseded"}:
                continue
            sc = triple.get("situational_context") or {}
            if not isinstance(sc, dict):
                sc = {}
            ctx = sc.get("context_type", "")
            if context_type and ctx != context_type:
                continue
            triples_for_obj.append({
                "source_path": triple.get("subject", ""),
                "context_type": ctx,
                "snippet": sc.get("snippet", ""),
                "matched_text": sc.get("matched_text", ""),
                "offset": int(sc.get("offset", 0) or 0),
                "when": sc.get("when") or triple.get("source_date") or triple.get("first_seen") or "",
                "pass_name": sc.get("pass_name", ""),
                "confidence": float(triple.get("confidence", 0.0) or 0.0),
                "epistemic_status": triple.get("epistemic_status", ""),
            })
    except Exception:  # noqa: BLE001
        log.debug("graph triple scan failed in get_article_mentions", exc_info=True)
        triples_for_obj = []

    # Aggregated mentions (structural fix 2026-06-11): high-volume
    # contexts (chat) are recorded as per-entity aggregates on the
    # registry instead of per-source triples. Surface the bounded
    # recent-source list as regular items so the panel renders them
    # uniformly; the aggregate's TRUE total (which may exceed the
    # capped recent list) is reported separately in `aggregate_totals`
    # so no displayed count lies about a capped list (Rule 20).
    aggregate_totals: dict[str, dict] = {}
    try:
        registry = getattr(graph, "registry", None) or getattr(graph, "_registry", None)
        agg = registry.get_aggregated_mentions(slug) if registry is not None else {}
        for ctx_name, rec in (agg or {}).items():
            if context_type and ctx_name != context_type:
                continue
            recent = rec.get("recent") or []
            aggregate_totals[ctx_name] = {
                "count": int(rec.get("count", 0) or 0),
                "last_seen": rec.get("last_seen", ""),
                "recent_shown": len(recent),
            }
            for entry in recent:
                triples_for_obj.append({
                    "source_path": str(entry.get("source", "")),
                    "context_type": ctx_name,
                    "snippet": str(entry.get("snippet", "")),
                    "matched_text": str(entry.get("matched_text", "")),
                    "offset": 0,
                    "when": str(entry.get("last_seen") or rec.get("last_seen") or ""),
                    "pass_name": "aggregate",
                    "confidence": 0.7,
                    "epistemic_status": "believed",
                })
    except Exception:  # noqa: BLE001
        log.debug("aggregate mention read failed in get_article_mentions", exc_info=True)

    # Newest first.
    triples_for_obj.sort(key=lambda x: x.get("when", ""), reverse=True)

    # Build by_type counts BEFORE pagination so the UI badges reflect
    # totals, not just the current page (Rule 20 — counts never lie).
    # For aggregated contexts the per-item count covers the RECENT list;
    # the true event total lives in `aggregate_totals[ctx].count`.
    by_type: dict[str, int] = {}
    for entry in triples_for_obj:
        ctx = entry.get("context_type", "") or "(unknown)"
        by_type[ctx] = by_type.get(ctx, 0) + 1

    total = len(triples_for_obj)
    if offset < 0:
        offset = 0
    if limit < 0:
        limit = 100
    page = triples_for_obj[offset : offset + limit]
    has_more = (offset + limit) < total

    return {
        "slug": slug,
        "total": total,
        "has_more": has_more,
        "items": page,
        "by_type": by_type,
        "aggregate_totals": aggregate_totals,
    }


@router.delete("/article/{slug}")
async def delete_article(request: Request, slug: str, path: str = "") -> dict:
    """Delete a wiki article across all KBs.

    Idempotent on the file axis: if the underlying ``.md`` was already
    removed out-of-band (manual delete in Obsidian / file explorer / git
    checkout), still scrub stale ``_index.md`` references and retract
    matching graph triples instead of returning a confusing 404. The
    user's intent is "make this article go away" — honour it by cleaning
    every trace we can find. Only return 404 when there are NO traces
    anywhere (real wrong slug).

    ``path`` narrows the delete to ONE file. Without it this resolves by a
    ``**/wiki/**/{slug}.md`` filename glob and then by first-match-on-frontmatter
    slug — and slugs are not unique (measured: 66 collide across this vault,
    ``elon-musk`` four ways). For an article whose filename does not equal its
    slug, the glob misses entirely and the fallback deletes an ARBITRARY
    namesake. Deletion is irreversible, so any caller that knows which file it
    means must say so. Same disambiguation as verify/reject.
    """
    vault = request.app.state.vault
    kb_service = request.app.state.kb_service
    knowledge_graph = getattr(request.app.state, "knowledge_graph", None)

    # Capture backlinks BEFORE we mutate so the caller can warn about broken links.
    # find_backlinks() already returns [] when the article file is gone, so it
    # stays cheap on the phantom path.
    broken_backlinks = kb_service.find_backlinks(slug)

    # Listed paths whose file is already gone (only when ``path`` names one).
    orphan_logical: list[str] = []

    # 1) Find on-disk files matching slug (filename or frontmatter).
    if path:
        # Exact file named by the caller. No glob, no first-match fallback: a
        # caller that named a path and missed wants a 404, not a namesake
        # deleted in its place.
        try:
            target = vault._resolve(path)  # noqa: SLF001 — same accessor the loop below uses
        except Exception:
            target = None
        files = [target] if target is not None and target.is_file() else []
        if not files:
            # The file is gone but the wiki still lists it (a delete that
            # never cleared articles.db and the cache). That listing is what
            # the user clicked, so clear it rather than answer 404 forever.
            if not _article_listed_at(path):
                raise HTTPException(status_code=404, detail=f"Article not found at path: {path}")
            orphan_logical.append(path.replace("\\", "/"))
    else:
        try:
            files = vault.list_files("knowledge", f"**/wiki/**/{slug}.md")
            files = [f for f in files if "/.archives/" not in str(f).replace("\\", "/")]
        except Exception:
            files = []

        if not files:
            found = kb_service._find_article_by_slug(slug)
            if found:
                _kb, _sd, fpath, _meta, _content = found
                files = [fpath]

    # 2) Delete the files we found. Track logical paths for graph cleanup.
    deleted: list[str] = []
    deleted_logical: list[str] = []
    for f in files:
        try:
            rel = _kb_relative_path(f, vault)
            full = f if f.is_absolute() else vault._resolve(rel)
            if full.exists():
                full.unlink()
                deleted.append(str(f.name))
                deleted_logical.append(rel.replace("\\", "/"))
        except Exception:
            log.exception("Failed to unlink wiki article file %s", f)
            continue

    # SQL-primary slice 3.2 — drop each deleted file's row from articles.db by
    # PATH (the PK), so a same-slug sibling in another KB/node is not also
    # removed. Best-effort.
    try:
        for _lp in [*deleted_logical, *orphan_logical]:
            await run_sync_service(kb_service.mirror_delete_article, slug, _lp)
    except Exception:
        log.debug("articles.db mirror_delete (route) failed (non-fatal)", exc_info=True)

    # 3) Discover phantom traces in the graph: triples whose only source is a
    # path that LOOKS like this slug's wiki file (slug derived from filename
    # stem matches). Catches the "user deleted the .md externally, graph still
    # has the entity + triples" case.
    slug_lower = slug.lower()
    phantom_paths: set[str] = set()
    if knowledge_graph is not None:
        try:
            for triple in getattr(knowledge_graph, "_triples", []):
                if triple.get("status") != "active":
                    continue
                for src in triple.get("source_files") or []:
                    src_norm = str(src).replace("\\", "/")
                    if "/wiki/" not in src_norm:
                        continue
                    stem = Path(src_norm).stem.lower()
                    derived = re.sub(r"[^a-z0-9]+", "-", stem).strip("-")
                    if derived == slug_lower and src_norm not in deleted_logical:
                        phantom_paths.add(src_norm)
        except Exception:
            log.exception("Failed scanning graph for phantom traces of %s", slug)

    # 4) Scrub `_index.md` references in every KB we touched (real or phantom).
    paths_for_scrub = list(deleted_logical) + sorted(phantom_paths)
    seen_kbs: set[str] = set()
    vault_writer = getattr(request.app.state, "vault_writer", None)
    for rel in paths_for_scrub:
        kb_slug_val = _extract_kb_slug(rel)
        if not kb_slug_val or kb_slug_val in seen_kbs:
            continue
        seen_kbs.add(kb_slug_val)
        idx_rel = f"knowledge/{kb_slug_val}/wiki/_index.md"
        try:
            doc = vault.read(idx_rel)
            new_lines = [
                line for line in doc.raw.split("\n")
                if f"[[{slug}]]" not in line and f"[{slug}]" not in line
            ]
            if vault_writer:
                await vault_writer.awrite(
                    idx_rel,
                    "\n".join(new_lines),
                    trust_reason="wiki_delete_index_scrub",
                )
        except Exception:
            # _index.md may not exist for some KBs — that's fine.
            pass

    # 5) Retract triples whose only source was a deleted/phantom file. Idempotent;
    # `_retract_file_contributions` is the same primitive the incremental graph
    # build uses for delete-deltas.
    retracted = 0
    if knowledge_graph is not None and (deleted_logical or phantom_paths or orphan_logical):
        try:
            for path in [*deleted_logical, *orphan_logical, *phantom_paths]:
                retracted += knowledge_graph._retract_file_contributions(path)
            if retracted:
                knowledge_graph.save()
        except Exception:
            log.exception("Failed to retract graph triples for %s", slug)

    # 6) Detect cache-only phantom: the article cache (TTL 60s) may still
    # list the slug even though no file or graph trace remains. The user's
    # browser is showing it; honour the delete by clearing the cache.
    cache_phantom = False
    try:
        cached = list(_article_cache.get("articles") or [])
        cache_phantom = any(a.get("slug") == slug for a in cached)
    except Exception:
        cache_phantom = False

    # 7) Always invalidate the article cache so the next read rebuilds.
    invalidate_article_cache()

    if deleted:
        return {
            "deleted": True,
            "slug": slug,
            "files": deleted,
            "phantom": False,
            "phantom_paths": sorted(phantom_paths),
            "broken_backlinks": [{"article": bl["slug"], "kb": bl["kb"]} for bl in broken_backlinks],
            "graph_triples_retracted": retracted,
        }

    if phantom_paths or retracted or cache_phantom or orphan_logical:
        # Article file was already gone but graph/index/cache still referenced
        # it. Idempotent cleanup succeeded — return 200 so the UI clears it
        # rather than showing a misleading 404 for something the user can see.
        return {
            "deleted": True,
            "slug": slug,
            "files": [],
            "phantom": True,
            "phantom_paths": sorted(phantom_paths),
            "cache_phantom": cache_phantom,
            "broken_backlinks": [{"article": bl["slug"], "kb": bl["kb"]} for bl in broken_backlinks],
            "graph_triples_retracted": retracted,
        }

    raise HTTPException(status_code=404, detail=f"Article not found: {slug}")


@router.get("/article/{slug}/history")
async def article_history(request: Request, slug: str) -> dict:
    """List version history for a wiki article."""
    vault = request.app.state.vault
    writer = getattr(request.app.state, "vault_writer", None)
    if not writer:
        return {"versions": [], "slug": slug}

    # Find the article file across all KBs
    try:
        files = vault.list_files("knowledge", f"**/wiki/**/{slug}.md")
        files = [f for f in files if "/.archives/" not in str(f).replace("\\", "/")
                 and "/.history/" not in str(f).replace("\\", "/")]
    except Exception:
        files = []

    if not files:
        # Fallback: search by frontmatter slug (display-name files)
        kb_svc = getattr(request.app.state, "kb_service", None)
        found = kb_svc._find_article_by_slug(slug) if kb_svc else None
        if found:
            files = [found[2]]  # filepath

    if not files:
        raise HTTPException(status_code=404, detail=f"Article not found: {slug}")

    # Get relative path
    relative = _to_logical(vault, files[0])
    versions = writer.list_versions(relative)

    return {"slug": slug, "path": relative, "versions": versions}


@router.get("/article/{slug}/version/{version}")
async def article_version(request: Request, slug: str, version: str) -> dict:
    """Read a specific version of a wiki article."""
    vault = request.app.state.vault
    writer = getattr(request.app.state, "vault_writer", None)
    if not writer:
        raise HTTPException(status_code=404, detail="No writer available")

    try:
        files = vault.list_files("knowledge", f"**/wiki/**/{slug}.md")
        files = [f for f in files if "/.archives/" not in str(f).replace("\\", "/")
                 and "/.history/" not in str(f).replace("\\", "/")]
    except Exception:
        files = []

    if not files:
        raise HTTPException(status_code=404, detail=f"Article not found: {slug}")

    relative = _to_logical(vault, files[0])
    content = writer.read_version(relative, version)

    if content is None:
        raise HTTPException(status_code=404, detail=f"Version not found: {version}")

    return {"slug": slug, "version": version, "content": content}


@router.post("/reclassify")
async def reclassify_all(request: Request) -> dict:
    """Re-run taxonomy classification on all articles. Call after taxonomy changes."""
    kb_service = request.app.state.kb_service
    return await run_sync_service(kb_service.reclassify_articles)


@router.post("/reclassify/{kb_slug}")
async def reclassify_kb(request: Request, kb_slug: str) -> dict:
    """Re-run taxonomy classification on a specific KB's articles."""
    kb_service = request.app.state.kb_service
    return await run_sync_service(kb_service.reclassify_articles, kb_slug)


@router.delete("/reset")
async def reset_all_wikis(request: Request) -> dict:
    """Reset ALL wiki articles across all KBs. Keeps library/inbox sources intact."""
    kb_service = request.app.state.kb_service
    return await run_sync_service(kb_service.reset_all_wikis)


@router.delete("/reset/{kb_slug}")
async def reset_kb_wiki(request: Request, kb_slug: str) -> dict:
    """Reset all wiki articles for a specific KB. Keeps library/inbox sources intact."""
    kb_service = request.app.state.kb_service
    return await run_sync_service(kb_service.reset_wiki, kb_slug)




def _article_listed_at(path: str) -> bool:
    """True when the cached article list holds an article at ``path``."""
    want = (path or "").replace("\\", "/")
    if not want:
        return False
    try:
        cached = list(_article_cache.get("articles") or [])
    except Exception:
        return False
    return any((a.get("path") or "").replace("\\", "/") == want for a in cached)


@router.delete("/stale")
async def delete_all_stale(request: Request) -> dict:
    """Delete every stale article: its file, its articles.db row, its graph facts.

    Each stale article counts as deleted once nothing lists it any more, so
    a file that is already gone still has its row and facts cleared. The
    first version only unlinked files and cleared nothing else: the rows
    stayed in articles.db, the cache kept listing them, and every later
    click deleted 0 of the same 172 rows while answering 200.
    """
    stale = await list_stale_articles(request)
    vault = request.app.state.vault
    kb_service = request.app.state.kb_service
    knowledge_graph = getattr(request.app.state, "knowledge_graph", None)
    deleted: list[str] = []
    failed: list[dict] = []
    retracted = 0
    for article in stale:
        slug = article.get("slug", "")
        rel = (article.get("path") or "").replace("\\", "/")
        try:
            full = vault._resolve(rel) if rel else None  # noqa: SLF001 — same accessor delete_article uses
            if full is not None and full.is_file():
                await asyncio.to_thread(full.unlink)
        except Exception as exc:
            log.exception("Failed to delete stale wiki article %s", rel)
            failed.append({"slug": slug, "path": rel, "error": f"{type(exc).__name__}: {exc}"})
            continue
        try:
            await run_sync_service(kb_service.mirror_delete_article, slug, rel or None)
        except Exception:
            log.debug("articles.db mirror_delete (stale) failed (non-fatal)", exc_info=True)
        if knowledge_graph is not None and rel:
            try:
                retracted += knowledge_graph._retract_file_contributions(rel)  # noqa: SLF001
            except Exception:
                log.exception("Failed to retract graph triples for %s", rel)
        deleted.append(slug)
    if retracted and knowledge_graph is not None:
        try:
            knowledge_graph.save()
        except Exception:
            log.exception("Failed to save graph after stale cleanup")
    invalidate_article_cache()
    return {
        "deleted": deleted,
        "count": len(deleted),
        "total": len(stale),
        "failed": failed,
        "graph_triples_retracted": retracted,
    }


@router.get("/file/{file_path:path}")
@router.get("/image/{file_path:path}")
async def serve_file(request: Request, file_path: str):
    """Serve a file from the vault (images, documents, any source file)."""
    from fastapi.responses import FileResponse

    return FileResponse(str(await _resolve_served_file(request, file_path)))


@router.get("/thumb/{file_path:path}")
async def serve_thumbnail(request: Request, file_path: str, w: int = 320):
    """A small copy of a vault image for a grid tile or a card, at most ``w``
    pixels wide (snapped to ``kb.thumbnails.THUMB_WIDTHS``). The same file
    rules as ``/file``. When no thumbnail can be made (not a picture Pillow
    reads, already small, Pillow not installed) the original is served, so a
    tile is slower, never broken."""
    from fastapi.responses import FileResponse, Response

    from agntspace.kb.thumbnails import thumbnail_for

    full_path = await _resolve_served_file(request, file_path)
    thumb = await asyncio.to_thread(thumbnail_for, full_path, w)
    if thumb is None:
        return FileResponse(str(full_path))
    # The tag changes when the file's size or modification time does, so a
    # browser may keep the copy and ask again cheaply.
    headers = {"ETag": thumb.etag, "Cache-Control": "private, max-age=86400"}
    if request.headers.get("if-none-match") == thumb.etag:
        return Response(status_code=304, headers=headers)
    return Response(content=thumb.data, media_type=thumb.media_type, headers=headers)


async def _resolve_served_file(request: Request, file_path: str) -> Path:
    """The on-disk file behind a served vault path: resolved, followed through
    an article redirect, and confined to the vault. 404 when there is none."""
    vault = request.app.state.vault
    full_path = vault._resolve(file_path)

    if not full_path.exists():
        from agntspace.kb.article_redirects import redirect_target

        target = await asyncio.to_thread(redirect_target, vault, file_path, kind="paths")
        if target:
            full_path = vault._resolve(target)

    if not full_path.exists() or not full_path.is_file():
        raise HTTPException(status_code=404, detail=f"Image not found: {file_path}")

    # Security: ensure path is within vault (check all content roots + internals)
    vault_dir = vault.vault_dir if hasattr(vault, "vault_dir") else vault._vault_dir
    root_dir = vault.paths.root_dir if (hasattr(vault, "paths") and vault.paths) else vault_dir
    confine_or_403(full_path, root_dir)

    return full_path


@router.post("/open-file")
async def open_local_file(request: Request) -> dict:
    """Open a local file with the OS default handler (like double-clicking it).

    This is a local-only app — this endpoint only works on the host machine.
    """
    import subprocess
    import sys

    try:
        body = await request.json()
    except Exception:
        raw = await request.body()
        import json as _json
        body = _json.loads(raw.decode("utf-8", errors="replace"))
    file_path = body.get("path", "")

    if not file_path:
        raise HTTPException(status_code=400, detail="No path provided")

    # Decode any URL-encoded characters (spaces, unicode, etc.)
    from urllib.parse import unquote
    file_path = unquote(file_path)

    from pathlib import Path as P
    path = P(file_path)
    # Resolve vault-relative logical paths (e.g., "knowledge/general/library/...")
    # through VaultPaths so short-form prefixes map to the real physical layout.
    if not path.is_absolute() and hasattr(request.app.state, "vault"):
        path = request.app.state.vault._resolve(file_path)
    from agntspace.api.private_access import require_visible_file
    require_visible_file(request, path)
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"File not found: {file_path}")

    try:
        import shutil

        method = "default"

        # 1. If the file is inside an Obsidian vault, jump straight there.
        #    Works on Windows (os.startfile), macOS (open) and Linux (xdg-open)
        #    because all three honour the obsidian:// URI scheme registered
        #    by the Obsidian desktop app.
        if _try_open_obsidian(path):
            return {"opened": True, "path": file_path, "method": "obsidian"}

        # 2. Platform-native open
        if sys.platform == "win32":
            import os
            import winreg

            ext = path.suffix.lower()
            has_association = False
            try:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, ext) as key:
                    val = winreg.QueryValueEx(key, "")[0]
                    has_association = bool(val)
            except OSError:
                pass

            if has_association:
                os.startfile(str(path))  # type: ignore[attr-defined]
                method = "os"
            else:
                code = shutil.which("code")
                if code:
                    subprocess.Popen([code, str(path)])
                    method = "vscode"
                else:
                    subprocess.Popen(["notepad.exe", str(path)])
                    method = "notepad"
        elif sys.platform == "darwin":
            # macOS: `open` honours LaunchServices for .md and every other
            # registered extension, so the user's preferred editor is used.
            subprocess.Popen(["open", str(path)])
            method = "os"
        else:
            # Linux: xdg-open is the standard. Fall back to a known editor
            # if xdg-utils is not installed (slim containers, minimal WMs).
            opener = shutil.which("xdg-open")
            if opener:
                subprocess.Popen([opener, str(path)])
                method = "os"
            else:
                editor = shutil.which("code") or shutil.which("gedit") or shutil.which("nano")
                if not editor:
                    raise HTTPException(
                        status_code=500,
                        detail="No file opener available. Install xdg-utils or set $EDITOR.",
                    )
                subprocess.Popen([editor, str(path)])
                method = Path(editor).name
        return {"opened": True, "path": file_path, "method": method}
    except Exception as e:
        log.exception("Failed to open file: %s", file_path)
        raise HTTPException(status_code=500, detail=f"Failed to open: {e}") from e


def _kb_relative_path(file_path: Path, vault) -> str:
    """Get vault-relative path for a KB file."""
    if hasattr(vault, "paths") and vault.paths:
        return vault.paths.to_logical(file_path)
    vault_dir = vault.vault_dir
    try:
        return str(file_path.relative_to(vault_dir)).replace("\\", "/")
    except ValueError:
        # Absolute path not under vault_dir — use as-is
        return str(file_path).replace("\\", "/")


def _extract_kb_slug(path: str) -> str:
    """The BASE ID for a wiki path.

    ``knowledge/ai-safety/wiki/x.md`` → ``"ai-safety"`` (bare = knowledge base)
    ``projects/boalife-felicia/wiki/x.md`` → ``"project:boalife-felicia"``

    Returns the same typed id ``kb/bases.py`` defines, so a slug taken from a
    path can be handed straight back to the service. Knowledge bases keep the
    bare form, which is what stops this from changing any existing caller,
    cache key or URL.
    """
    parts = path.replace("\\", "/").split("/")
    try:
        kb_idx = parts.index("knowledge")
        return parts[kb_idx + 1]
    except (ValueError, IndexError):
        pass
    try:
        p_idx = parts.index("projects")
        return f"project:{parts[p_idx + 1]}"
    except (ValueError, IndexError):
        return ""


def _resolve_vault_source(request: Request, meta: dict, kb_slug: str) -> str:
    """Resolve the original vault path for an article.

    Priority:
    1. Article's own vault_source frontmatter
    2. Compile state sources dict (fast lookup)
    3. Source summary page's vault_source frontmatter (fallback for pre-tracking data)
    """
    direct = meta.get("vault_source", "")
    if direct:
        return direct

    source_files = meta.get("sources", [])
    if not source_files or not kb_slug:
        return ""

    try:
        kb_service = request.app.state.kb_service
        vault = request.app.state.vault

        # Try compile state first
        state = kb_service._read_compile_state(kb_slug)
        sources = state.get("sources", {})
        for fname in source_files:
            if fname in sources:
                vs = sources[fname].get("vault_source", "")
                if vs:
                    return vs

        # Fallback: read the source summary page's frontmatter
        for fname in source_files:
            slug = fname.lower().replace(" ", "-").replace(".md", "")
            source_path = f"knowledge/{kb_slug}/wiki/sources/{slug}.md"
            if vault.exists(source_path):
                try:
                    doc = vault.read(source_path)
                    vs = doc.metadata.get("vault_source", "")
                    if vs:
                        return vs
                except Exception:
                    pass
    except Exception:
        pass

    return ""


def _resolve_source_paths(request: Request, source_files: list[str], kb_slug: str) -> dict[str, str]:
    """Resolve each source filename to its vault path (absolute on disk).

    Returns a dict mapping source filename → absolute file path.
    Sources live in the KB library folder; we also check compile state for vault_source.
    """
    if not source_files or not kb_slug:
        return {}

    result: dict[str, str] = {}
    try:
        vault = request.app.state.vault
        kb_service = request.app.state.kb_service

        # Load compile state once for all sources
        state = kb_service._read_compile_state(kb_slug)
        sources_state = state.get("sources", {})

        for fname in source_files:
            # 1. Check compile state for vault_source (original file outside vault)
            if fname in sources_state:
                vs = sources_state[fname].get("vault_source", "")
                if vs and Path(vs).is_file():
                    result[fname] = vs
                    continue

            # 2. Try to find in KB library folder
            try:
                found = vault.list_files(f"knowledge/{kb_slug}/library", f"**/{fname}")
                if found:
                    result[fname] = str(found[0])
                    continue
            except Exception:
                pass

            # 3. Try inbox
            try:
                found = vault.list_files(f"knowledge/{kb_slug}/inbox", f"**/{fname}")
                if found:
                    result[fname] = str(found[0])
            except Exception:
                pass
    except Exception:
        pass

    return result


def dock_path(request: Request, raw: str) -> str:
    """A path the dock's file viewer can read, or "" for a file outside the vault.

    ``source_paths`` and ``vault_source`` hold absolute paths on disk, which the
    browser cannot address. The file viewer reads through
    ``/api/vault/browse/read``, which takes a logical path (``knowledge/...``)
    or a path relative to the vault root. A relative input is returned as it
    is; an absolute one is mapped through ``VaultPaths``, then relative to the
    vault root. Anything that lands outside the vault returns "".
    """
    if not raw:
        return ""
    candidate = Path(raw)
    if not candidate.is_absolute():
        return raw.replace("\\", "/")
    vault = getattr(request.app.state, "vault", None)
    paths = getattr(vault, "paths", None) if vault is not None else None
    if paths is None:
        return ""
    logical = paths.to_logical(candidate)
    if logical and not Path(logical).is_absolute():
        return logical.replace("\\", "/")
    from agntspace.infra.path_security import PathEscape, confine

    try:
        root = Path(paths.root_dir).resolve()
        return confine(candidate, root, root_is_resolved=True).relative_to(root).as_posix()
    except (OSError, ValueError, PathEscape):
        return ""


def _list_wiki_files(vault) -> list[Path]:
    """List all wiki article .md files across all KBs.

    Filters out:
      * Files whose name starts with ``_`` or ``.`` (``_index.md``,
        ``.gitkeep``, ``.hidden.md``).
      * Any file whose path contains a dot-prefixed segment (``.history/``,
        ``.archives/``, ``.pytest_cache/``, ``.git/``, ``.venv/``,
        ``.obsidian/`` etc.). The dot-prefix convention for hidden / system
        directories is universal across Unix, Git, Python, Node, and editor
        toolchains — a generic rule is mechanically safer than chasing
        each new dot-dir one at a time. Mirrors the same predicate used in
        ``can_open_in_obsidian`` above and ``automation/fs_events.py``.
    """
    files: list[Path] = []
    # Both trees a base can live in. Project bases became ingestible on
    # 2026-08-10 and immediately started producing wiki articles that NOTHING
    # displayed — measured: 0 of 3391 indexed articles came from a project
    # base while `projects/*/wiki/sources/` held real pages. Same
    # producer-with-no-reader shape the ingest fix itself was closing.
    for root in ("knowledge", "projects"):
        try:
            files.extend(vault.list_files(root, "**/wiki/**/*.md"))
        except Exception:
            # A vault with no projects/ yet is normal, not an error worth a
            # traceback on every list — but a knowledge/ failure is real.
            log.log(
                logging.ERROR if root == "knowledge" else logging.DEBUG,
                "Failed to list wiki files under %s/", root, exc_info=True,
            )

    def _ok(f: Path) -> bool:
        if f.name.startswith(("_", ".")):
            return False
        norm = str(f).replace("\\", "/")
        return not any(part.startswith(".") for part in norm.split("/") if part)

    return [f for f in files if _ok(f)]


def _read_article_safe(vault, file_path: Path) -> tuple[str, dict, str] | None:
    """Read a wiki article, returning (rel_path, metadata, content) or None on error."""
    try:
        rel = _kb_relative_path(file_path, vault)
        doc = vault.read(rel)
        return rel, doc.metadata, doc.content
    except Exception as e:
        log.debug("Skipped article with bad frontmatter: %s (%s)", file_path.name, e.__class__.__name__)
        return None


# ── Gap 1: Curate — draft review queue + verify flow ──


@router.get("/drafts")
async def list_drafts(
    request: Request,
    kb: str = "",
    status: str = "",
    entity_type: str = "",
    offset: int = 0,
    limit: int = 100,
) -> dict:
    """Articles awaiting a human review verdict (status is neither verified nor active).

    Returns ``{items, total, has_more}`` (Rule 20). ``total`` is a true count of
    the FILTERED set, computed before the slice — never ``len(items)``. On a real
    vault this is four figures, so a bare list would have been both a large
    payload and a number nobody could trust.
    """
    articles = await asyncio.to_thread(_get_cached_articles, request.app.state.vault)

    matched: list[dict] = []
    for a in articles:
        art_status = a.get("status", "draft")
        if art_status in ("verified", "active"):
            continue
        if kb and a.get("kb", "") != kb:
            continue
        if status and art_status != status:
            continue
        if entity_type and a.get("entity_type", "") != entity_type:
            continue
        matched.append({
            "slug": a.get("slug", ""),
            "title": a.get("title", ""),
            "path": a.get("path", ""),
            "entity_type": a.get("entity_type", ""),
            "status": art_status,
            "kb": a.get("kb", ""),
            # Frontmatter yields datetime.date for unquoted dates and str
            # otherwise — normalize, or the mixed-type sort below raises
            # TypeError and the whole review queue 500s.
            "date_created": str(a.get("date_created", a.get("date", "")) or ""),
            "author": a.get("author", ""),
            "agent": a.get("agent", ""),
        })

    # Newest first — a review queue is worked from the top, and the freshest
    # compilations are the ones whose source is still in the user's head.
    matched.sort(key=lambda d: (d["date_created"], d["title"]), reverse=True)

    total = len(matched)  # the FULL filtered set, before the slice
    start = max(0, offset)
    page = matched[start : start + max(0, limit)]
    return {
        "items": page,
        "total": total,
        "has_more": start + len(page) < total,
        # Per-KB breakdown of the whole filtered set, so the UI can offer real
        # filter chips with real counts instead of guessing from one page.
        "by_kb": _count_by(matched, "kb"),
        "by_status": _count_by(matched, "status"),
    }


def _count_by(rows: list[dict], key: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for r in rows:
        counts[r.get(key, "") or "—"] = counts.get(r.get(key, "") or "—", 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: -kv[1]))


def _find_article_for_verdict(
    articles: list[dict], slug: str, path: str,
) -> dict | None:
    """Resolve the article a review verdict is about.

    ONE resolver for both verdict routes — two copies of "which article did the
    user mean" are free to disagree, and disagreement here means marking the
    wrong file.

    ``path`` wins when supplied, because it is the only unique identifier:
    slugs collide (measured live — 59 colliding slugs in the queue, `spacex`
    four ways within one KB). A supplied path that matches nothing returns None
    rather than falling back to the slug: a caller that named an exact article
    and missed wants a 404, not a different article silently marked.
    """
    if path:
        return next((a for a in articles if a.get("path") == path), None)
    return next((a for a in articles if a.get("slug") == slug), None)


@router.post("/article/{slug}/verify")
async def verify_article(request: Request, slug: str, path: str = "") -> dict:
    """Mark a draft article as verified (human-reviewed).

    ``path`` disambiguates. **Slugs are not unique** — measured on a live vault,
    59 slugs in the review queue collide, up to 4 ways, and `spacex` resolves to
    four different files in the SAME KB (`SpaceX.md`, `SpaceX (Space Exploration
    Technologies Corp.).md`, …). Verdict-by-slug alone silently marks whichever
    one the scan reaches first, so a caller that knows the exact article — the
    review queue, the article page — sends its `path` and gets the article it
    is looking at. Slug-only lookup is kept for back-compat and for callers that
    genuinely have nothing else.
    """
    vault = request.app.state.vault
    writer = request.app.state.vault_writer

    articles = await asyncio.to_thread(_get_cached_articles, vault)
    match = _find_article_for_verdict(articles, slug, path)
    if not match:
        raise HTTPException(status_code=404, detail=f"Article not found: {path or slug}")

    path = match["path"]
    doc = vault.read(path)

    # Frontmatter is EMITTED, never regex-substituted (CLAUDE.md Development
    # Notes). The previous `re.sub(r"status:\s*\S+", ...)` matched the FIRST
    # "status:" anywhere in the document — body prose included — and `\S+`
    # replaced only the first word of a multi-word value. set_frontmatter_field
    # parses, sets and re-emits, and upserts the key when the block lacks it.
    updated = set_frontmatter_field(doc.raw, "status", "verified")

    # A review verdict is bookkeeping on a user-initiated UI action — the same
    # exemption class as create/update/delete article, which is why the contract
    # middleware maps no action for it. The trust_reason is what carries the
    # write past the VaultWriter runtime guard; without it this route raised
    # ContractBypassError -> HTTP 500 on EVERY call (confirmed live 2026-07-28).
    await writer.awrite(path, updated, trust_reason="wiki_article_review")
    try:  # slice 3.2 dual-write
        await run_sync_service(request.app.state.kb_service.mirror_upsert_article, path)
    except Exception:
        log.debug("articles.db mirror_upsert (verify) failed (non-fatal)", exc_info=True)
    invalidate_article_cache()
    return {"slug": slug, "status": "verified"}


@router.post("/article/{slug}/reject")
async def reject_article(
    request: Request, slug: str, reason: str = "", path: str = "",
) -> dict:
    """Mark a draft article as rejected (needs rework or deletion).

    ``path`` disambiguates colliding slugs — see :func:`verify_article`.
    """
    vault = request.app.state.vault
    writer = request.app.state.vault_writer

    articles = await asyncio.to_thread(_get_cached_articles, vault)
    match = _find_article_for_verdict(articles, slug, path)
    if not match:
        raise HTTPException(status_code=404, detail=f"Article not found: {path or slug}")

    path = match["path"]
    doc = vault.read(path)

    # Emitted, not interpolated — see verify_article above.
    updated = set_frontmatter_field(doc.raw, "status", "rejected")

    # The reason goes in the BODY as a blockquote, not in frontmatter: it is
    # prose the reader should see, and it can contain anything the user typed.
    if reason:
        updated += f"\n\n> **Rejected**: {reason}\n"

    await writer.awrite(path, updated, trust_reason="wiki_article_review")
    try:  # slice 3.2 dual-write
        await run_sync_service(request.app.state.kb_service.mirror_upsert_article, path)
    except Exception:
        log.debug("articles.db mirror_upsert (reject) failed (non-fatal)", exc_info=True)
    invalidate_article_cache()
    return {"slug": slug, "status": "rejected", "reason": reason}


# ── Phase 8 (2026-04-30) — wiki feedback queue ─────────────────────
# Per-article structured feedback. User flags an article wrong with a
# kind + severity + note; agent reads the note on next regeneration via
# the LLM prompt. Coexists with existing verify/reject (sledgehammer
# status flips) AND VaultEditWatcher's manual-edit detection — three
# correction paths, none replaces the others.


class _FeedbackSubmitBody(BaseModel):
    """POST body for ``/api/wiki/article/{slug}/feedback``."""

    kind: str = "other"
    severity: str = "medium"
    note: str = ""
    kb: str = ""


@router.post("/article/{slug}/feedback")
async def submit_article_feedback(
    request: Request, slug: str, body: _FeedbackSubmitBody,
) -> dict:
    """Submit user feedback on a wiki article.

    The feedback is read into the LLM prompt the next time
    ``compile_wiki(slug)``, ``synthesize``, or ``research_kb`` regenerates
    this article — so the agent's regeneration ADDRESSES the user's note
    instead of producing the same wrong content.

    Validates ``kind`` and ``severity`` against closed enums (raises 422
    on invalid values via Pydantic) — see SKILL.md for the valid set.
    """
    svc = getattr(request.app.state, "wiki_feedback", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Wiki feedback service not initialized")

    # Verify the article exists (the slug must resolve to a real wiki
    # article — feedback on phantom slugs would be agent-noise).
    vault = request.app.state.vault
    articles = await asyncio.to_thread(_get_cached_articles, vault)
    match = next((a for a in articles if a.get("slug") == slug), None)
    if not match:
        raise HTTPException(status_code=404, detail=f"Article not found: {slug}")

    kb = body.kb or str(match.get("kb") or "")
    try:
        row = await svc.submit(
            slug,
            kind=body.kind,
            severity=body.severity,
            note=body.note,
            kb=kb,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"feedback": row.to_dict()}


@router.get("/article/{slug}/feedback")
async def list_article_feedback(
    request: Request, slug: str, status: str = "open",
) -> dict:
    """List feedback rows for an article. Default ``status=open``;
    pass ``status=all`` to include resolved + dismissed.

    Rule 20 shape: ``{items, total, has_more}`` — the open queue is
    bounded by domain (a single article is unlikely to accumulate many
    open items in practice) so ``has_more`` always False here, but the
    shape stays consistent with the rest of the wiki API."""
    svc = getattr(request.app.state, "wiki_feedback", None)
    if svc is None:
        return {"items": [], "total": 0, "has_more": False, "available": False}

    status_filter = None if status == "all" else status
    if status_filter is not None and status_filter not in ("open", "resolved", "dismissed"):
        raise HTTPException(
            status_code=422,
            detail="status must be one of: open / resolved / dismissed / all",
        )

    rows = await svc.list_for_article(slug, status_filter=status_filter)  # type: ignore[arg-type]
    items = [r.to_dict() for r in rows]
    return {
        "items": items,
        "total": len(items),
        "has_more": False,
        "available": True,
    }


@router.get("/feedback/open")
async def list_all_open_feedback(request: Request, limit: int = 100) -> dict:
    """Cross-article view of open feedback. Sorted by severity desc.

    Drives the ``/feedback`` browse page (future) + the fact-checker daily
    pass (which prioritizes open feedback as verification targets).
    """
    svc = getattr(request.app.state, "wiki_feedback", None)
    if svc is None:
        return {"items": [], "total": 0, "has_more": False, "available": False}

    rows = await svc.list_open(limit=max(1, min(500, int(limit))))
    items = [r.to_dict() for r in rows]
    total = await svc.count_open_total()
    return {
        "items": items,
        "total": total,
        "has_more": total > len(items),
        "available": True,
    }


class _FeedbackResolveBody(BaseModel):
    """POST body for ``/api/wiki/feedback/{id}/resolve``."""

    new_status: str = "resolved"  # or "dismissed"
    resolved_by: str = "user"


@router.post("/feedback/{feedback_id}/resolve")
async def resolve_feedback(
    request: Request, feedback_id: int, body: _FeedbackResolveBody | None = None,
) -> dict:
    """Close a feedback row.

    ``new_status``: ``resolved`` (default — agent fixed it OR user
    re-reviewed and is satisfied) or ``dismissed`` (user re-reviewed and
    decided their original feedback was wrong / out of scope).
    """
    svc = getattr(request.app.state, "wiki_feedback", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Wiki feedback service not initialized")

    body_obj = body or _FeedbackResolveBody()
    try:
        ok = await svc.resolve(
            feedback_id,
            new_status=body_obj.new_status,
            resolved_by=body_obj.resolved_by,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not ok:
        # Either the row doesn't exist OR it's already non-open.
        # Caller can distinguish via a follow-up GET; route stays simple.
        raise HTTPException(
            status_code=404,
            detail=f"Feedback {feedback_id} not found or already closed",
        )
    return {"resolved": True, "id": feedback_id, "status": body_obj.new_status}


# ── Gap 2: Export — wiki article export ──


@router.get("/export")
async def export_wiki(
    request: Request, kb: str = "", format: str = "markdown",
    limit: int = 200, offset: int = 0,
) -> dict:
    """Export wiki articles, one page at a time.

    Formats: markdown (default), json. Optional kb filter.

    Paged (``limit`` ≤ 1000, ``offset``) with a true ``total`` and
    ``has_more``: the unpaged export read every article on the event loop
    and answered 28.9 MB in one body (7.6 s, audit 2026-12-13). Walk the pages
    until ``has_more`` is false; ``next_offset`` is the offset to ask for next.
    A whole-vault markdown export to disk is ``agntspace export-wiki DEST``.
    ``count`` is the number of articles in this page; an article that cannot
    be read is skipped and listed under ``skipped``.
    """

    vault = request.app.state.vault
    articles = await asyncio.to_thread(_get_cached_articles, vault)

    if kb:
        articles = [a for a in articles if a.get("kb") == kb]

    total = len(articles)
    safe_limit = max(1, min(int(limit), 1000))
    safe_offset = max(0, int(offset))
    page = articles[safe_offset:safe_offset + safe_limit]
    as_json = format == "json"

    def _read_page() -> tuple[list[dict], list[str]]:
        export: list[dict] = []
        skipped: list[str] = []
        for a in page:
            try:
                doc = vault.read(a["path"])
            except Exception:
                skipped.append(a.get("path", ""))
                continue
            if as_json:
                export.append({
                    "slug": a.get("slug", ""),
                    "title": a.get("title", ""),
                    "entity_type": a.get("entity_type", ""),
                    "status": a.get("status", "draft"),
                    "kb": a.get("kb", ""),
                    "metadata": doc.metadata,
                    "content": doc.content,
                })
            else:
                export.append({
                    "path": a["path"],
                    "title": a.get("title", ""),
                    "raw": doc.raw,  # Full markdown with frontmatter
                })
        return export, skipped

    export, skipped = await asyncio.to_thread(_read_page)
    next_offset = safe_offset + len(page)
    return {
        "format": "json" if as_json else "markdown",
        "count": len(export),
        "articles": export,
        "skipped": skipped,
        "total": total,
        "offset": safe_offset,
        "next_offset": next_offset,
        "has_more": next_offset < total,
    }


# ── Gap 3: Wiki Health Metrics ──


@router.get("/health")
async def wiki_health(request: Request) -> dict:
    """Aggregate wiki health score and metrics across all KBs.

    Health score (0.0-1.0) based on:
    - Article quality (source coverage, TODO density, link density)
    - Freshness (recency of updates)
    - Structural integrity (orphans, broken links)
    - Source-to-article ratio

    Reads every content article, so the whole computation runs in a worker
    thread: on the event loop it stalled the process for 8.3 s on a
    7,880-article vault (audit 2026-12-13).
    """
    return await asyncio.to_thread(
        _compute_wiki_health, request.app.state.vault, request.app.state.kb_service,
    )


def _compute_wiki_health(vault, kb_service) -> dict:
    """The body of ``GET /api/wiki/health``; synchronous, file-reading."""
    articles = _get_cached_articles(vault)
    kbs = kb_service.list_kbs()

    total_articles = len(articles)
    total_sources = sum(kb.get("sources", 0) for kb in kbs)

    if total_articles == 0:
        return {
            "score": 0.0, "status": "empty",
            "metrics": {}, "issues": ["No articles in wiki"],
        }

    # Metrics collection
    draft_count = 0
    verified_count = 0
    rejected_count = 0
    stale_count = 0
    todo_articles = 0
    orphan_count = 0
    total_links = 0
    total_todos = 0
    source_summary_count = 0
    days_since_update: list[float] = []

    now = datetime.now(UTC)
    for a in articles:
        status = a.get("status", "draft")
        if status == "draft":
            draft_count += 1
        elif status == "verified":
            verified_count += 1
        elif status == "rejected":
            rejected_count += 1
        elif status == "stale":
            stale_count += 1

        etype = a.get("entity_type", "")
        if etype == "source_summary":
            source_summary_count += 1
            continue  # Don't count source summaries in quality metrics

        # Read content for quality checks
        try:
            doc = vault.read(a["path"])
            content = doc.content

            # TODO density
            todos = content.count("[TODO:")
            total_todos += todos
            if todos > 0:
                todo_articles += 1

            # Link density
            import re as _re
            links = len(_re.findall(r"\[\[.+?\]\]", content))
            total_links += links
            if links == 0:
                orphan_count += 1

            # Freshness
            date_str = doc.metadata.get("date_updated", doc.metadata.get("date_created", doc.metadata.get("date", "")))
            if date_str:
                try:
                    from datetime import datetime as _dt
                    # Aware, like ``now``: a naive date raised TypeError
                    # here, so freshness was never measured.
                    d = _dt.strptime(str(date_str)[:10], "%Y-%m-%d").replace(tzinfo=UTC)
                    days_since_update.append((now - d).days)
                except (ValueError, TypeError):
                    pass
        except Exception:
            continue

    # Content articles (excluding source summaries)
    content_articles = total_articles - source_summary_count

    # Calculate health score components (0-1 each)
    # 1. Verification coverage: what % are verified?
    verification_score = verified_count / max(content_articles, 1)

    # 2. TODO density: lower is better (0 TODOs = 1.0)
    todo_ratio = todo_articles / max(content_articles, 1)
    todo_score = max(0.0, 1.0 - todo_ratio)

    # 3. Link density: articles should have cross-references
    orphan_ratio = orphan_count / max(content_articles, 1)
    link_score = max(0.0, 1.0 - orphan_ratio)

    # 4. Freshness: median days since update (< 30 days = 1.0, > 365 = 0.0)
    if days_since_update:
        import statistics
        median_age = statistics.median(days_since_update)
        freshness_score = max(0.0, min(1.0, 1.0 - (median_age - 30) / 335))
    else:
        freshness_score = 0.5

    # 5. Source coverage: source-to-article ratio (>= 1.0 means well-sourced)
    source_ratio = total_sources / max(content_articles, 1)
    source_score = min(1.0, source_ratio)

    # 6. Staleness: stale articles drag down health
    stale_ratio = stale_count / max(content_articles, 1)
    stale_score = max(0.0, 1.0 - stale_ratio * 5)  # 20% stale = 0.0

    # Weighted aggregate
    score = (
        verification_score * 0.15
        + todo_score * 0.15
        + link_score * 0.20
        + freshness_score * 0.20
        + source_score * 0.15
        + stale_score * 0.15
    )

    status = "healthy" if score >= 0.7 else "degraded" if score >= 0.4 else "critical"

    # Build issues list
    issues: list[str] = []
    if draft_count > content_articles * 0.5:
        issues.append(f"{draft_count} articles still in draft (review needed)")
    if todo_articles > content_articles * 0.3:
        issues.append(f"{todo_articles} articles have [TODO:] gaps")
    if orphan_count > content_articles * 0.2:
        issues.append(f"{orphan_count} articles have no cross-references (orphans)")
    if stale_count > 0:
        issues.append(f"{stale_count} articles marked stale (source deleted)")
    if rejected_count > 0:
        issues.append(f"{rejected_count} articles rejected (need rework or deletion)")
    if total_sources == 0:
        issues.append("No sources ingested yet")

    return {
        "score": round(score, 3),
        "status": status,
        "metrics": {
            "total_articles": total_articles,
            "content_articles": content_articles,
            "source_summaries": source_summary_count,
            "total_sources": total_sources,
            "draft": draft_count,
            "verified": verified_count,
            "rejected": rejected_count,
            "stale": stale_count,
            "todo_articles": todo_articles,
            "total_todos": total_todos,
            "orphan_articles": orphan_count,
            "total_links": total_links,
            "avg_links_per_article": round(total_links / max(content_articles, 1), 1),
            "source_to_article_ratio": round(source_ratio, 2),
            "median_age_days": round(statistics.median(days_since_update), 0) if days_since_update else None,
            "verification_pct": round(verification_score * 100, 1),
        },
        "component_scores": {
            "verification": round(verification_score, 3),
            "completeness": round(todo_score, 3),
            "cross_references": round(link_score, 3),
            "freshness": round(freshness_score, 3),
            "source_coverage": round(source_score, 3),
            "staleness": round(stale_score, 3),
        },
        "issues": issues,
    }


# ── Article attachments and scope files (wiki browse redesign step 5) ──────
#
# Engine: kb/attachments.py. A file attached to an article is stored in the
# article's own folder AND copied to the base's inbox, where the watcher runs
# the normal ingest (owner decision 2026-11-22: "also ingest it").

_MAX_ATTACHMENT_BYTES = 50 * 1024 * 1024  # same ceiling as the /files upload


def _article_attachments(vault, kb: str, slug: str) -> list[dict]:
    paths = getattr(vault, "paths", None)
    if paths is None or not kb or not slug:
        return []
    from agntspace.kb.attachments import list_article_attachments

    try:
        return [f.as_dict() for f in list_article_attachments(paths, kb, slug)]
    except Exception:
        log.debug("listing attachments failed for %s/%s", kb, slug, exc_info=True)
        return []


async def _article_location(request: Request, slug: str) -> tuple[str, str]:
    """(kb, logical path) of the article named ``slug``; 404 when unknown."""
    vault = request.app.state.vault
    articles = await asyncio.to_thread(_get_cached_articles, vault)
    cached = next((a for a in articles if a["slug"] == slug), None)
    path = cached["path"] if cached else ""
    if not path:
        db = _sql_articles_db(request)
        if db is not None:
            from agntspace.infra.articles_db import sql_article_path

            path = await sql_article_path(db, slug) or ""
    kb = _extract_kb_slug(path) if path else ""
    if not kb:
        raise HTTPException(status_code=404, detail={"code": "article_not_found", "message": f"No wiki article named '{slug}'"})
    return kb, path


def _record(request: Request, action: str, summary: str, details: dict, importance: str = "medium") -> None:
    """Rule 13: the agent learns what the user attached or removed."""
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(category="wiki", action=action, summary=summary, details=details, importance=importance)
        except Exception:
            log.debug("wiki activity log failed", exc_info=True)
    request.state.activity_recorded = True


def _all_kb_slugs(paths) -> list[str]:
    knowledge = Path(paths.resolve("knowledge"))
    if not knowledge.is_dir():
        return []
    return sorted(p.name for p in knowledge.iterdir() if p.is_dir() and not p.name.startswith((".", "_")))


@router.get("/files")
async def list_wiki_files(
    request: Request,
    tax: str = "",
    kb: list[str] | None = Query(default=None),  # noqa: B008 — FastAPI query declaration
    kind: str = "",
    offset: int = 0,
    limit: int = 120,
) -> dict:
    """The files of a wiki scope: the bases' library sources and article
    attachments, newest first. ``kb`` (repeatable) names the bases (a
    project passes its linked bases); none means every base. ``tax`` keeps a
    taxonomy folder: the files its articles name as sources, the files filed
    under it, and its articles' attachments. ``counts`` are per kind over
    the whole scope, so a kind chip shows its true size while another is
    selected (Rule 20)."""
    from agntspace.kb.attachments import FILE_KINDS, list_scope_files

    vault = request.app.state.vault
    paths = vault.paths
    kbs = [k for k in (kb or []) if k] or _all_kb_slugs(paths)
    slugs = None
    source_names: dict[str, set[str]] = {}
    if tax:
        articles = await asyncio.to_thread(_get_cached_articles, vault)
        prefix = tax.strip("/")
        in_folder = [
            a for a in articles
            if (a.get("taxonomy_path") or "") == prefix or (a.get("taxonomy_path") or "").startswith(prefix + "/")
        ]
        slugs = [a["slug"] for a in in_folder]
        # What a folder holds is what its articles were made from. An
        # article's ``sources:`` are file names (some carry a path); the
        # name is matched inside the article's own base.
        for a in in_folder:
            for src in a.get("sources") or []:
                name = str(src).replace("\\", "/").rsplit("/", 1)[-1].strip()
                if name:
                    source_names.setdefault(str(a.get("kb") or ""), set()).add(name)
    files = await asyncio.to_thread(
        list_scope_files, paths, kbs=kbs, taxonomy_path=tax or None,
        article_slugs=slugs, source_names=source_names,
    )
    counts = {k: 0 for k in FILE_KINDS}
    for f in files:
        counts[f.kind] = counts.get(f.kind, 0) + 1
    if kind:
        files = [f for f in files if f.kind == kind]
    offset = max(0, offset)
    limit = max(1, min(limit, 500))
    page = files[offset:offset + limit]
    return {
        "items": [f.as_dict() for f in page],
        "total": len(files),
        "has_more": offset + len(page) < len(files),
        "counts": counts,
        "scope_total": sum(counts.values()),
    }


@router.post("/article/{slug}/attachments")
async def attach_to_article(
    request: Request,
    slug: str,
    file: UploadFile = File(...),  # noqa: B008 — FastAPI parameter declaration
    ingest: bool = Form(True),  # noqa: B008 — FastAPI parameter declaration
) -> dict:
    """Attach a file to an article and, when its type is readable, queue it
    for ingest by copying it to the base's inbox."""
    from agntspace.automation.raw_watcher import supported_extensions
    from agntspace.kb.attachments import attach_file
    from agntspace.vault import file_ops

    kb, _path = await _article_location(request, slug)
    data = await file.read()
    if len(data) > _MAX_ATTACHMENT_BYTES:
        raise HTTPException(
            status_code=413,
            detail={"code": "too_large", "message": f"Files over {_MAX_ATTACHMENT_BYTES // (1024 * 1024)} MB can't be attached"},
        )
    try:
        result = await asyncio.to_thread(
            attach_file, request.app.state.vault.paths,
            kb=kb, slug=slug, filename=file.filename or "file", data=data,
            ingest=ingest, supported=supported_extensions(),
        )
    except file_ops.FileOpError as exc:
        raise HTTPException(status_code=exc.status, detail={"code": exc.code, "message": exc.detail}) from exc
    _record(
        request, "wiki_file_attached",
        f"User attached {Path(result.path).name} to wiki article {slug}"
        + (" and queued it for ingest" if result.ingest_queued else ""),
        {"slug": slug, "kb": kb, "path": result.path, "size": len(data),
         "ingest": result.ingest_reason, "inbox_path": result.inbox_path},
    )
    return {
        "ok": True,
        "path": result.path,
        "size": len(data),
        "ingest": {"queued": result.ingest_queued, "reason": result.ingest_reason, "inbox_path": result.inbox_path},
    }


@router.delete("/article/{slug}/attachments")
async def remove_article_attachment(request: Request, slug: str, path: str) -> dict:
    """Move one attachment to the vault trash (restorable from /files)."""
    from agntspace.kb.attachments import remove_attachment
    from agntspace.vault import file_ops

    kb, _path = await _article_location(request, slug)
    try:
        entry = await asyncio.to_thread(remove_attachment, request.app.state.vault.paths, kb=kb, slug=slug, path=path)
    except file_ops.FileOpError as exc:
        raise HTTPException(status_code=exc.status, detail={"code": exc.code, "message": exc.detail}) from exc
    _record(
        request, "wiki_attachment_removed",
        f"User moved {entry.name} (attached to {slug}) to the trash",
        {"slug": slug, "kb": kb, "path": path, "trash_id": entry.trash_id},
    )
    return {"ok": True, "trash_id": entry.trash_id}
