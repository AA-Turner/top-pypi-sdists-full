"""Finance → knowledge-graph fold (layer c, merchant-relationship model).

Option 2 (owner decision 2026-07-03): register each merchant as an
``organization`` entity and link it to the expense categories it sells
(``sells_category``). Amounts stay AUTHORITATIVE in the ledger (reachable via
``finance_summary`` — Rule 20 single source of truth); the graph carries
RELATIONSHIPS, not numbers.

This makes merchants + their categories reachable by ``query_knowledge`` /
semantic recall ("what kind of place is ICA?", "grocery stores I use")
WITHOUT the ~5,476 per-transaction nodes Option 1 would have added —
merchants dedup to a few hundred organization nodes. The alternative
(per-transaction nodes carrying amount/date literals) was rejected because it
would bloat the user's graph and duplicate the ledger's authoritative
numbers, violating Rule 20's single-source principle.

Two entry points:
  - ``emit_merchant_facts`` — one transaction, called on commit
  - ``backfill_finance_graph`` — one-shot sweep over the verified ledger,
    sentinel-guarded from main.py boot
"""

from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)

_PREDICATE = "sells_category"

# Category slugs that mean "we don't actually know the category" — the ENTI
# import placeholder (`_Unspecified`), the engine's unknown fallbacks, and
# empties. Emitting `(merchant, sells_category, _Unspecified)` for these built a
# giant artificial star hub in the knowledge graph (106+ merchants all pointing
# at one meaningless `_Unspecified` node) — the biggest visual "parachute" in
# /graph. Per Rule 15 we skip the edge at the SOURCE instead of filtering it out
# in the UI. Matched on the normalized form (leading underscores stripped,
# lowercased) so `_Unspecified` / `unspecified` / `UNSPECIFIED` all catch.
_PLACEHOLDER_CATEGORIES: frozenset[str] = frozenset({  # arch:deterministic — structural sentinels from ENTI/import, not a content taxonomy
    "unspecified", "unknown", "uncategorized", "none", "n/a", "na", "tbd", "other",
})

# A `sells_category` object MUST be a retail category. When the free-form ENTI
# import's category column holds a product model / asset / person, the fold
# fuzzy-resolves it onto a pre-existing entity of the WRONG type — a store
# ending up "selling" a boat (beneteau-first-45 → document), a car
# (volvo-xc70), or a person (paulius/renata). If a candidate category slug
# already resolves to an entity of one of these types, it is a mis-attribution,
# NOT a category — skip the edge (2026-07-09 receipt-field audit). category /
# concept / thing objects are kept, so a NOVEL retail slug outside the fixed
# taxonomy (building-material, garden-tools) is never dropped. arch:deterministic
# — a structural type check, not a content taxonomy.
_NON_CATEGORY_TYPES: frozenset[str] = frozenset({  # arch:deterministic — structural entity-type identifiers (a store can't sell a person/document), not a content taxonomy
    "person", "document", "organization", "place", "event", "ai_agent", "skill",
})


def _norm_sentinel(text: str) -> str:
    """Normalize a slug/name for sentinel matching: strip leading underscores,
    lowercase, collapse separators. `_Unspecified` / `unspecified` → 'unspecified'."""
    return str(text or "").strip().lstrip("_").lower().replace("-", " ").replace("_", " ").strip().replace(" ", "")


def _is_placeholder_category(cat: str) -> bool:
    """True when a category slug is an unknown-category sentinel, not a real category."""
    n = _norm_sentinel(cat)
    return not n or n in {c.replace(" ", "") for c in _PLACEHOLDER_CATEGORIES}


def _is_placeholder_merchant(merchant: str) -> bool:
    """True when a merchant name/slug means 'we don't know who' — the ENTI
    `_Unspecified` import placeholder + the unknown/empty fallbacks. Emitting
    `(_Unspecified, sells_category, ...)` for these built the 106-edge merchant
    star hub in the graph. Reuses the finance PLACEHOLDER_MERCHANTS vocabulary."""
    from agntspace.finance.merchant_suggest import PLACEHOLDER_MERCHANTS
    n = _norm_sentinel(merchant)
    if not n:
        return True
    return n in {_norm_sentinel(p) for p in PLACEHOLDER_MERCHANTS if p}


def _txn_source(txn: Any) -> str:
    date = str(getattr(txn, "txn_date", "") or "")
    return f"finance/transactions/{date[:7]}/{getattr(txn, 'txn_id', '')}.md"


def _categories(txn: Any) -> set[str]:
    return {
        str(getattr(i, "category_slug", "") or "")
        for i in (getattr(txn, "items", None) or ())
        if str(getattr(i, "category_slug", "") or "")
    }


async def _resolve_merchant_name(merchants: Any, slug: str) -> str:
    """Canonical merchant name for a nicer org entity; falls back to slug."""
    if merchants is None or not slug:
        return slug
    try:
        m = await merchants.get(slug)
        if m and getattr(m, "canonical_name", ""):
            return m.canonical_name
    except Exception:
        pass
    return slug


def _emit_pairs(
    graph: Any, merchant_name: str, categories: set[str], source: str, source_date: str,
) -> int:
    """Register merchant as organization + emit (merchant, sells_category,
    category) per category. Sync (registry.add + add_triple are sync).
    Returns triples emitted; fail-soft per triple."""
    if _is_placeholder_merchant(merchant_name):
        # Unknown merchant (`_Unspecified` / import-unknown) — emit NOTHING.
        # A placeholder-merchant node with 100+ sells_category spokes is a
        # meaningless graph star (Rule 15: skip at source, not in the UI).
        return 0
    try:
        merchant_slug = graph.registry.add(
            merchant_name, entity_type="organization", authority="system",
        )
    except Exception:
        log.debug("finance-fold: merchant register failed for %s", merchant_name, exc_info=True)
        return 0
    if not merchant_slug:
        return 0
    emitted = 0
    for cat in sorted(categories):
        if _is_placeholder_category(cat):
            # Unknown-category sentinel — skip the edge (Rule 15: no placeholder
            # hub). A merchant with only unknown categories gets no sells_category
            # edge, which is correct — we genuinely don't know what it sells.
            continue
        # Negative sanity gate (2026-07-09): if this "category" already resolves
        # to a person / document / organization / place / event entity, it is a
        # mis-attribution from the free-form import (a boat/car/person), not a
        # retail category — skip. Checked BEFORE registry.add so no node is even
        # touched. See _NON_CATEGORY_TYPES.
        try:
            _existing = graph.registry.resolve(cat)
        except Exception:
            _existing = None
        if _existing:
            _et = (graph.registry.entities.get(_existing, {}) or {}).get("entity_type", "")
            if _et in _NON_CATEGORY_TYPES:
                log.debug(
                    "finance-fold: skip sells_category %s -> %s (resolves to %s, not a category)",
                    merchant_slug, _existing, _et,
                )
                continue
        try:
            cat_slug = graph.registry.add(cat, entity_type="category", authority="system")
            if not cat_slug:
                continue
            graph.add_triple(
                subject=merchant_slug, predicate=_PREDICATE, obj=cat_slug,
                authority="system", source_file=source, source_date=source_date,
                confidence=0.9, subject_type="organization", object_type="category",
                epistemic_status="believed",
            )
            emitted += 1
        except Exception:
            log.debug("finance-fold: triple failed %s -> %s", merchant_slug, cat, exc_info=True)
    return emitted


async def emit_merchant_facts(graph: Any, merchants: Any, txn: Any, *, save: bool = True) -> int:
    """Fold ONE transaction's merchant into the graph. Called on commit.
    Returns triples emitted; 0 (never raises) when graph/merchant absent."""
    if graph is None or txn is None or not getattr(txn, "merchant_slug", ""):
        return 0
    name = await _resolve_merchant_name(merchants, txn.merchant_slug)
    n = _emit_pairs(
        graph, name, _categories(txn), _txn_source(txn),
        str(getattr(txn, "txn_date", "") or ""),
    )
    if n and save:
        try:
            graph.save()
        except Exception:
            log.debug("finance-fold: graph.save failed", exc_info=True)
    return n


def prune_placeholder_finance_categories(graph: Any) -> int:
    """Remove pre-existing `(merchant, sells_category, <placeholder>)` triples
    that the old code emitted before the source guard landed (the `_Unspecified`
    star hub). Idempotent — a no-op once clean, so it's safe to run every boot.
    Returns the number of edges removed. Never raises.

    This is the runtime-sweep half of the fix-forward (source guard prevents new
    ones; this clears the residue on existing installs). The orphaned category
    node, once edgeless, is a harmless degree-0 isolated node the UI already
    hides."""
    if graph is None:
        return 0
    try:
        triples = getattr(graph, "_triples", None)
        if not triples:
            return 0
        doomed: list[int] = []
        for t in triples:
            if not isinstance(t, dict):
                continue
            if t.get("predicate") != _PREDICATE:
                continue
            # Kill the edge if EITHER end is a placeholder: the subject being a
            # placeholder merchant (`_Unspecified` org — the 106-edge star) OR
            # the object being a placeholder category.
            subj = t.get("subject") or ""
            obj = t.get("object") or ""
            # Require a non-empty subject for the merchant check — a MISSING
            # subject is malformed, not an affirmative placeholder, so leave it.
            if (subj and _is_placeholder_merchant(subj)) or _is_placeholder_category(obj):
                tid = t.get("id")
                if tid is not None:
                    doomed.append(tid)
        if not doomed:
            return 0
        removed = graph.hard_delete_triples(doomed, persist=True)
        # hard_delete_triples only rebuilds the triple/dedup indexes — the
        # COMBINED graph (`_graph`, what /api/graph serializes) still holds the
        # placeholder node + its edges until the next full build(). Drop any
        # placeholder-merchant node from it directly so the cleanup takes effect
        # in the running process, not just after a restart. Cheap (O(nodes) once)
        # and safe — a node that normalizes to a merchant sentinel is never real.
        try:
            combined = getattr(graph, "_graph", None)
            if combined is not None:
                for key in list(combined.nodes):
                    label = ""
                    try:
                        label = combined.nodes[key].get("label", "") or ""
                    except Exception:
                        label = ""
                    if _is_placeholder_merchant(str(key)) or _is_placeholder_merchant(str(label)):
                        if combined.has_node(key):
                            combined.remove_node(key)
                graph.invalidate_query_caches()
                graph.invalidate_stats_cache()
        except Exception:
            log.debug("finance-fold: combined-graph placeholder node removal failed", exc_info=True)
        log.info("finance-fold: pruned %d placeholder finance edges", removed)
        return removed
    except Exception:
        log.debug("finance-fold: placeholder prune failed (non-fatal)", exc_info=True)
        return 0


def _resolve_category_entity(graph: Any, slug: str) -> str | None:
    """Resolve a taxonomy slug to an existing graph entity of type ``category``.

    Returns None when the slug has no entity OR resolves to a non-category
    (the free-form-import mis-attribution class — a boat/person/document that
    fuzzy-matches; management propagation must never touch those)."""
    if not slug:
        return None
    try:
        resolved = graph.registry.resolve(slug)
    except Exception:
        return None
    if not resolved:
        return None
    etype = (graph.registry.entities.get(resolved, {}) or {}).get("entity_type", "")
    return resolved if etype == "category" else None


def _drop_combined_node(graph: Any, slug: str) -> None:
    """Remove a node from the in-memory COMBINED graph + invalidate caches.

    Same reasoning as the placeholder prune above: registry/triple mutations
    don't touch ``_graph`` (what /api/graph serializes) until the next full
    build — drop the dead node directly so the change is visible in the
    running process. Cache invalidation runs even when the node is absent
    (edge repoints alone also stale the query/stats caches)."""
    try:
        combined = getattr(graph, "_graph", None)
        if slug and combined is not None and combined.has_node(slug):
            combined.remove_node(slug)
        graph.invalidate_query_caches()
        graph.invalidate_stats_cache()
    except Exception:
        log.debug("finance-fold: combined-graph node drop failed", exc_info=True)


def _merge_category_entity(graph: Any, source_entity: str, target_name: str) -> dict:
    """Merge an existing category entity into ``target_name`` — the shared
    core of rename and delete-to-real-target propagation.

    Registers the target through the SAME ``registry.add`` future emits use
    (so identity aligns with whatever that resolves to), guards against a
    fuzzy-resolve landing on the source itself (merging a node into itself
    would delete it), then ``merge_entities`` — ALL triples repoint and the
    old name becomes an alias of the kept entity.
    """
    target = graph.registry.add(
        target_name, entity_type="category", authority="system",
    )
    if not target:
        return {"propagated": False, "reason": "target_register_failed"}
    if target == source_entity:
        return {
            "propagated": True, "action": "already_same_entity",
            "entity": target, "triples_repointed": 0,
        }
    result = graph.merge_entities(slug_keep=target, slug_remove=source_entity)
    if not result.get("merged"):
        return {"propagated": False, "reason": result.get("reason", "merge_failed")}
    _drop_combined_node(graph, source_entity)
    return {
        "propagated": True, "action": "merged", "entity": target,
        "triples_repointed": int(result.get("triples_repointed", 0)),
    }


def propagate_category_rename(graph: Any, old_slug: str, new_slug: str) -> dict:
    """Follow a taxonomy rename into the knowledge graph.

    The ledger retag moves every row from ``old_slug`` to ``new_slug``; without
    this, the graph keeps the old ``category`` entity while future commits emit
    the new one — a split identity. Mechanism: register the new slug through
    the SAME ``registry.add`` call future emits will use (so identity aligns
    with whatever that resolves to), then ``graph.merge_entities`` the old
    entity into it — repointing ALL triples (not just ``sells_category``: any
    user/dream knowledge attached to the category follows the rename) and
    aliasing the old name so old mentions still resolve. Authority upgrades
    per the registry's standard merge rules; the merge is traceable via the
    activity event the route emits with this function's return value.

    Sync (graph mutation + save are sync) — call via ``asyncio.to_thread``.
    Fail-soft: never raises; returns ``{"propagated": bool, ...}``.
    """
    if graph is None or not old_slug or not new_slug:
        return {"propagated": False, "reason": "graph_absent_or_bad_args"}
    try:
        old_entity = _resolve_category_entity(graph, old_slug)
        if old_entity is None:
            return {"propagated": False, "reason": "no_category_entity"}
        return _merge_category_entity(graph, old_entity, new_slug)
    except Exception:
        log.debug(
            "finance-fold: category rename propagation failed %s -> %s",
            old_slug, new_slug, exc_info=True,
        )
        return {"propagated": False, "reason": "error"}


def propagate_category_delete(graph: Any, slug: str, reassign_to: str) -> dict:
    """Follow a taxonomy delete (with ledger reassignment) into the graph.

    Two shapes, mirroring what the ledger now says:

    - ``reassign_to`` is a REAL category → the rows now belong to it, so the
      graph identity merges into it (same mechanism as a rename).
    - ``reassign_to`` is a placeholder sink (``other`` etc., which the fold
      deliberately never emits edges to) → the system-emitted
      ``sells_category`` edges to the deleted category are hard-deleted, and
      the entity itself is removed ONLY when nothing else references it and
      its authority is not ``explicit`` — user-authored knowledge is never
      destroyed by a taxonomy edit; it stays as a degree-N node the user
      owns.

    Sync — call via ``asyncio.to_thread``. Fail-soft: never raises.
    """
    if graph is None or not slug:
        return {"propagated": False, "reason": "graph_absent_or_bad_args"}
    try:
        entity = _resolve_category_entity(graph, slug)
        if entity is None:
            return {"propagated": False, "reason": "no_category_entity"}

        if reassign_to and not _is_placeholder_category(reassign_to):
            return _merge_category_entity(graph, entity, reassign_to)

        # Placeholder sink — remove the fold's own edges, then the entity if
        # (and only if) it is now unreferenced and not explicit-authority.
        # persist=False: hard_delete_triples marks the graph dirty; ONE
        # trailing save captures edge deletions + entity removal together
        # (persist=True would force a full-graph write of the intermediate
        # state, immediately followed by a second one).
        triples = getattr(graph, "_triples", None) or []
        doomed = [
            t.get("id")
            for t in triples
            if isinstance(t, dict)
            and t.get("predicate") == _PREDICATE
            and t.get("object") == entity
            and t.get("id") is not None
        ]
        removed = graph.hard_delete_triples(doomed, persist=False) if doomed else 0

        still_referenced = any(
            isinstance(t, dict)
            and (t.get("subject") == entity or t.get("object") == entity)
            for t in (getattr(graph, "_triples", None) or [])
        )
        authority = (graph.registry.entities.get(entity, {}) or {}).get("authority", "")
        entity_removed = False
        if not still_referenced and authority != "explicit":
            try:
                entity_removed = bool(graph.registry.remove_entity(entity))
            except Exception:
                entity_removed = False
        if removed or entity_removed:
            try:
                graph.save()
            except Exception:
                log.debug("finance-fold: save after category delete failed", exc_info=True)
        _drop_combined_node(graph, entity if entity_removed else "")
        return {
            "propagated": True, "action": "edges_removed",
            "edges_removed": int(removed), "entity_removed": entity_removed,
        }
    except Exception:
        log.debug(
            "finance-fold: category delete propagation failed %s (reassign %s)",
            slug, reassign_to, exc_info=True,
        )
        return {"propagated": False, "reason": "error"}


async def backfill_finance_graph(ledger: Any, graph: Any, merchants: Any) -> dict:
    """One-shot: fold every verified transaction's merchant into the graph.

    Aggregates merchant → categories in one pass (so ~hundreds of merchants
    produce dedup'd org + edge writes, not one per transaction), then emits +
    saves once. Idempotent (registry.add + add_triple dedup). Returns
    ``{merchants, triples, transactions}``. Never raises."""
    if ledger is None or graph is None:
        return {"merchants": 0, "triples": 0, "transactions": 0}
    try:
        txns = await ledger.list_transactions(status="verified", limit=1_000_000)
    except Exception:
        log.debug("finance-fold backfill: list_transactions failed", exc_info=True)
        return {"merchants": 0, "triples": 0, "transactions": 0}

    agg: dict[str, dict] = {}
    for txn in txns:
        slug = getattr(txn, "merchant_slug", "")
        if not slug:
            continue
        entry = agg.setdefault(
            slug,
            {"cats": set(), "source": _txn_source(txn), "date": str(getattr(txn, "txn_date", "") or "")},
        )
        entry["cats"] |= _categories(txn)

    triples = 0
    for slug, entry in agg.items():
        name = await _resolve_merchant_name(merchants, slug)
        triples += _emit_pairs(graph, name, entry["cats"], entry["source"], entry["date"])
    if triples:
        try:
            graph.save(force=True)
        except Exception:
            log.debug("finance-fold backfill: save failed", exc_info=True)
    return {"merchants": len(agg), "triples": triples, "transactions": len(txns)}
