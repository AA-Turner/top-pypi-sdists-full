"""Category-management orchestration — ONE path for every caller.

The HTTP routes (api/routes/finance.py category block) and the
``manage_categories`` / ``list_categories`` agent tools (agent/tools.py) both
drive taxonomy changes through this module, so the YAML mutation, the ledger
retag, the knowledge-graph propagation, and the activity event can never
diverge between surfaces (Rule 25 + the Rule 20 shared-path corollary — same
precedent as ``finance/summary.py:build_spend_summary``).

Layering: ``finance/categories.py`` stays the pure YAML engine (validation,
ordering, atomic write); ``finance/graph_fold.py`` owns graph propagation;
this module composes them with the ledger + activity logger and owns the
single write lock. Callers own only transport concerns (HTTP status mapping,
tool-result shaping) and contract enforcement at their own boundary (route
middleware / TOOL_CONTRACT_MAP).

Errors: raises :class:`~agntspace.finance.categories.CategoryConfigError`
(``code`` is the stable machine identifier — new orchestration-level codes:
``skills_unavailable``, ``skill_missing``, ``ledger_unavailable``,
``reassign_self``, ``reassign_unknown``) and
:class:`CategoryViewUnavailable` for read-path degradation.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from agntspace.finance import categories as category_config
from agntspace.finance import category_describe
from agntspace.finance.categories import CategoryConfigError
from agntspace.finance.graph_fold import (
    propagate_category_delete,
    propagate_category_rename,
)

log = logging.getLogger(__name__)

# Serializes read-modify-write cycles on categories.yaml across EVERY caller
# (routes + agent tools). Lives here, not in the route module, precisely so
# a second entry point cannot race the first.
write_lock = asyncio.Lock()


class CategoryViewUnavailable(Exception):
    """The taxonomy could not be served; ``reason`` drives the caller's
    degraded mode (the route's built-in fallback list, the tool's message)."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _log_event(activity, action: str, summary: str, details: dict, via: str) -> None:
    if activity is None:
        return
    try:
        activity.log(
            category="user",
            action=action,
            summary=summary,
            details={**details, "via": via},
            importance="medium",
        )
    except Exception:
        log.debug("activity log failed for %s", action, exc_info=True)


def _load_for_write(skills) -> tuple[Path, dict]:
    """Resolve the writable categories.yaml + its current parsed content.

    If the vault file is missing/empty but the skill loader still serves a
    merged taxonomy (edge installs), seed the write view from the merged
    view first — a mutation must never silently shrink the taxonomy to
    just the row being written.
    """
    if skills is None:
        raise CategoryConfigError("skills_unavailable", "Skill loader not wired.")
    path = skills.resolve_skill_config_path(
        category_config.SKILL_NAME, category_config.CONFIG_FILENAME,
    )
    if path is None:
        raise CategoryConfigError(
            "skill_missing",
            "transaction-categorize skill not installed in this vault.",
        )
    data = category_config.load_config(path)
    if not data["categories"]:
        merged = skills.load_skill_config_file(
            category_config.SKILL_NAME, category_config.CONFIG_FILENAME,
        )
        if isinstance(merged, dict) and isinstance(merged.get("categories"), dict):
            data = {
                "categories": dict(merged["categories"]),
                "dont_autoclassify": category_config.clean_str_list(
                    merged.get("dont_autoclassify"),
                ),
            }
    return path, data


async def build_categories_view(skills, ledger, *, include_usage: bool = False) -> dict:
    """The taxonomy read view — shared by ``GET /api/finance/categories``
    and the ``list_categories`` agent tool so counts can never disagree.

    Raises :class:`CategoryViewUnavailable` when the taxonomy can't be
    served; callers pick their own degraded rendering.
    """
    if skills is None:
        raise CategoryViewUnavailable("skills_not_wired")
    try:
        cfg = skills.load_skill_config_file(
            category_config.SKILL_NAME, category_config.CONFIG_FILENAME,
        )
    except Exception as exc:
        raise CategoryViewUnavailable("config_load_failed") from exc
    if not isinstance(cfg, dict):
        raise CategoryViewUnavailable("config_not_dict")
    raw_cats = cfg.get("categories")
    if not isinstance(raw_cats, dict) or not raw_cats:
        raise CategoryViewUnavailable("no_categories_in_yaml")

    markers = category_describe.load_config(skills).placeholder_markers
    cats: list[dict] = []
    for slug, body in raw_cats.items():
        if not isinstance(slug, str) or not slug.strip():
            continue
        description = ""
        merchants: list[str] = []
        if isinstance(body, dict):
            d = body.get("description")
            if isinstance(d, str):
                description = d.strip()
            merchants = [
                m.strip()
                for m in category_config.clean_str_list(body.get("typical_merchants"))
                if m.strip()
            ]
        cats.append({
            "slug": slug.strip(),
            "description": description,
            "typical_merchants": merchants,
            # "" = a main category. Every surface reads the hierarchy from
            # this one field rather than deriving it, so the grouped UI, the
            # CLI and the classifier prompt cannot disagree about what sits
            # under what.
            "parent": category_config.parent_of(body),
            # `coicop` was removed here on 2026-08-10 when the COICOP mapping
            # was retired in favour of the standard-taxonomy substrate:
            # `categories.coicop_of` no longer exists and no reader (UI, CLI,
            # agent tool, test) consumes the field. It was the single missed
            # call site of that retirement, and it took the whole endpoint
            # down with `AttributeError: no attribute 'coicop_of'` — a 500 on
            # /api/finance/categories, so the Categories page failed to load
            # entirely rather than losing one column.
            # Computed here, once, so the page badge, the CLI and the
            # bulk-draft command can never disagree about which categories
            # still need a real description (the Rule 20 shared-path
            # corollary). It matters more than it looks: the classifier
            # reads this field on every receipt line, so a stand-in is
            # active noise, not a cosmetic gap.
            "placeholder_description": category_describe.is_placeholder_description(
                description, markers,
            ),
        })

    out = {
        "categories": cats,
        "dont_autoclassify": category_config.clean_str_list(
            cfg.get("dont_autoclassify"),
        ),
        "fallback": False,
    }

    if include_usage:
        usage: dict[str, dict[str, int]] = {}
        amounts: dict[str, dict[str, str]] = {}
        if ledger is not None:
            try:
                usage = await ledger.usage_by_category()
            except Exception:
                log.exception("category usage computation failed")
            try:
                # What each bucket is WORTH, per currency. Computed here so
                # the page, the CLI and the agent read one number — a second
                # aggregation somewhere else is how two surfaces end up
                # quoting different totals for the same category.
                amounts = await ledger.amount_by_category()
            except Exception:
                log.exception("category amount computation failed")
        known = {c["slug"] for c in cats}
        out["usage"] = usage
        out["amounts"] = amounts
        out["orphans"] = sorted(s for s in usage if s not in known)

    return out


async def _propagate(graph, graph_ready: bool, fn, *args) -> dict | None:
    """Knowledge-layer follow-through, shared by rename + delete.

    Outside callers' transport concerns: ``to_thread`` (sync graph mutation +
    disk save), fail-soft, and honest about boot warmup — an unloaded
    registry must not be misread as "no entity, nothing to do".
    """
    if graph is None:
        return None
    if not graph_ready:
        return {"propagated": False, "reason": "graph_not_ready"}
    return await asyncio.to_thread(fn, graph, *args)


async def create_category(
    *,
    skills,
    slug: str,
    description: str,
    typical_merchants: list[str] | None = None,
    parent: str = "",
    activity=None,
    via: str = "ui",
) -> dict:
    """Add a category to the taxonomy. Live immediately (no restart).

    ``parent`` makes it a subcategory of an existing main category."""
    async with write_lock:
        path, data = _load_for_write(skills)
        final = category_config.add_category(
            data, slug, description, typical_merchants, parent=parent,
        )
        category_config.save_config(path, data)
    _log_event(
        activity, "category_created",
        f"Added finance category '{final}'",
        {"slug": final, "description": (description or "").strip()},
        via,
    )
    return {"ok": True, "slug": final}


async def update_category(
    *,
    skills,
    ledger,
    graph=None,
    graph_ready: bool = True,
    slug: str,
    description: str | None = None,
    typical_merchants: list[str] | None = None,
    new_slug: str | None = None,
    parent: str | None = None,
    activity=None,
    via: str = "ui",
) -> dict:
    """Edit a category's description/merchants, and/or rename its slug.

    A rename retags every ledger reference (line items, merchant defaults,
    budgets) BEFORE the YAML moves — slugs are stable identifiers and the
    two surfaces must never disagree — then follows into the knowledge
    graph. Retag counts in the result are true rowcounts (Rule 20).
    """
    retagged: dict[str, int] | None = None
    async with write_lock:
        path, data = _load_for_write(skills)
        if description is not None or typical_merchants is not None or parent is not None:
            category_config.update_category(
                data, slug,
                description=description,
                typical_merchants=typical_merchants,
                parent=parent,
            )
        final_slug = slug
        if new_slug is not None and new_slug.strip().lower() != slug:
            final_slug = category_config.rename_category(data, slug, new_slug)
            if ledger is None:
                raise CategoryConfigError(
                    "ledger_unavailable", "Finance ledger not wired.",
                )
            # Ledger first — a failed YAML write leaves a retryable state
            # (re-running retags 0 rows and completes the YAML step).
            retagged = await ledger.retag_category(slug, final_slug)
        category_config.save_config(path, data)
    graph_result: dict | None = None
    if retagged is not None:
        graph_result = await _propagate(
            graph, graph_ready, propagate_category_rename, slug, final_slug,
        )
        _log_event(
            activity, "category_renamed",
            f"Renamed finance category '{slug}' to '{final_slug}' "
            f"({retagged['line_items']} line items retagged)",
            {
                "old_slug": slug, "new_slug": final_slug,
                "retagged": retagged, "graph": graph_result,
            },
            via,
        )
    else:
        _log_event(
            activity, "category_updated",
            f"Updated finance category '{slug}'",
            {"slug": slug},
            via,
        )
    return {"ok": True, "slug": final_slug, "retagged": retagged, "graph": graph_result}


async def delete_category(
    *,
    skills,
    ledger,
    graph=None,
    graph_ready: bool = True,
    slug: str,
    reassign_to: str = category_config.OTHER_SLUG,
    activity=None,
    via: str = "ui",
) -> dict:
    """Delete a category, reassigning its ledger usage to ``reassign_to``
    (default ``other``). Retagged rows are stamped ``category_source="user"``
    — the user decided where the bucket's contents go."""
    async with write_lock:
        path, data = _load_for_write(skills)
        if reassign_to == slug:
            raise CategoryConfigError(
                "reassign_self", "Cannot reassign a category to itself.",
            )
        if reassign_to not in data["categories"]:
            raise CategoryConfigError(
                "reassign_unknown",
                f"Reassignment target '{reassign_to}' is not in the taxonomy.",
            )
        category_config.delete_category(data, slug)
        if ledger is None:
            raise CategoryConfigError(
                "ledger_unavailable", "Finance ledger not wired.",
            )
        # Ledger first — see update_category for the retry story.
        retagged = await ledger.retag_category(
            slug, reassign_to, set_source="user",
        )
        category_config.save_config(path, data)
    graph_result = await _propagate(
        graph, graph_ready, propagate_category_delete, slug, reassign_to,
    )
    _log_event(
        activity, "category_deleted",
        f"Deleted finance category '{slug}' "
        f"({retagged['line_items']} line items moved to '{reassign_to}')",
        {
            "slug": slug, "reassign_to": reassign_to,
            "retagged": retagged, "graph": graph_result,
        },
        via,
    )
    return {
        "ok": True, "slug": slug, "reassigned_to": reassign_to,
        "retagged": retagged, "graph": graph_result,
    }


async def merge_categories(
    *,
    skills,
    ledger,
    graph=None,
    graph_ready: bool = True,
    sources: list[str],
    target: str,
    activity=None,
    via: str = "ui",
) -> dict:
    """Fold one or more categories into another — the de-duplication path.

    A hand-kept taxonomy grows near-duplicates (``tools`` /
    ``tools-general``, ``garden`` / ``gardening``), and every duplicate
    splits one bucket's history across two slugs: the spend reports
    under-count both, and the classifier is asked to choose between
    synonyms it cannot tell apart.

    Mechanically a merge is N renames that land on an existing slug, so it
    reuses the rename machinery wholesale — ledger retag first (a failed
    YAML write leaves a retryable state, exactly as in ``update_category``),
    then the knowledge-graph identity merge per source, then the YAML.

    Three things this does that delete-with-reassignment does not:

    - **Keeps the sources' ``typical_merchants``** (unioned into the
      target). A delete discards them; they are curated classifier hints,
      and the merged bucket should know everything both halves knew.
    - **Restores the budget invariant.** The retag is a raw UPDATE, so two
      categories that both budgeted a month leave two rows for one bucket
      (see ``collapse_duplicate_budgets``).
    - **Stamps the retagged rows ``user``.** Deciding two buckets are one
      thing is a user decision about every row in them, so the engine must
      never later "refresh" those categories out from under it.

    Line-item retagging also RETRAINS the learned-category index for free:
    that index is derived from verified ledger rows, so the rows this moves
    are the same rows it learns from — no separate migration, and no way
    for the two to disagree.

    Returns true counts (Rule 20), never estimates.
    """
    if not sources:
        raise CategoryConfigError(
            "no_sources", "Name at least one category to merge in.",
        )
    if ledger is None:
        raise CategoryConfigError("ledger_unavailable", "Finance ledger not wired.")

    retagged = {"line_items": 0, "merchants": 0, "budgets": 0}
    per_source: list[dict] = []
    async with write_lock:
        path, data = _load_for_write(skills)
        # Validate + mutate the YAML view first so a bad request (unknown
        # slug, merging `other` away) fails before the ledger is touched.
        outcome = category_config.merge_categories(data, sources, target)
        for slug in outcome["sources"]:
            moved = await ledger.retag_category(
                slug, outcome["target"], set_source="user",
            )
            for key in retagged:
                retagged[key] += moved.get(key, 0)
            per_source.append({"slug": slug, "retagged": moved})
        category_config.save_config(path, data)

    budgets = await ledger.collapse_duplicate_budgets(outcome["target"])

    graph_results: list[dict] = []
    for slug in outcome["sources"]:
        result = await _propagate(
            graph, graph_ready, propagate_category_delete, slug, outcome["target"],
        )
        if result is not None:
            graph_results.append({"slug": slug, **result})

    _log_event(
        activity, "categories_merged",
        f"Merged {', '.join(outcome['sources'])} into '{outcome['target']}' "
        f"({retagged['line_items']} line items retagged)",
        {
            "target": outcome["target"], "sources": outcome["sources"],
            "retagged": retagged, "merchants_added": outcome["merchants_added"],
            "budgets": budgets, "graph": graph_results,
        },
        via,
    )
    return {
        "ok": True,
        "target": outcome["target"],
        "sources": outcome["sources"],
        "retagged": retagged,
        "per_source": per_source,
        "merchants_added": outcome["merchants_added"],
        "budgets": budgets,
        "graph": graph_results,
    }


async def adopt_orphan(
    *,
    skills,
    ledger,
    graph=None,
    graph_ready: bool = True,
    slug: str,
    description: str,
    typical_merchants: list[str] | None = None,
    activity=None,
    via: str = "ui",
) -> dict:
    """Adopt an orphan ledger slug into the taxonomy — the approve action
    of the category-orphan proposal pipeline (Rule 21).

    Handles both orphan shapes in one idempotent operation:

    - the slug (normalized) is NOT in the taxonomy → create it with the
      draft description;
    - the raw ledger slug differs from its normalized form (``AI`` vs
      ``ai``) or the normalized form already exists → retag the ledger
      rows onto the normalized slug and follow into the knowledge graph,
      exactly like a rename.

    Re-running after a partial failure completes the remaining step
    (create is skipped when present; retag of 0 rows is a no-op).
    """
    normalized = category_config.validate_slug(slug)
    created = False
    async with write_lock:
        path, data = _load_for_write(skills)
        if normalized not in data["categories"]:
            category_config.add_category(
                data, normalized, description, typical_merchants,
            )
            category_config.save_config(path, data)
            created = True
    retagged: dict[str, int] | None = None
    graph_result: dict | None = None
    if slug != normalized:
        if ledger is None:
            raise CategoryConfigError(
                "ledger_unavailable", "Finance ledger not wired.",
            )
        retagged = await ledger.retag_category(slug, normalized)
        graph_result = await _propagate(
            graph, graph_ready, propagate_category_rename, slug, normalized,
        )
    _log_event(
        activity, "category_orphan_adopted",
        f"Adopted orphan ledger category '{slug}' as '{normalized}'"
        + ("" if created else " (already in taxonomy — retag only)"),
        {
            "slug": slug, "normalized": normalized, "created": created,
            "retagged": retagged, "graph": graph_result,
        },
        via,
    )
    return {
        "ok": True, "slug": normalized, "created": created,
        "retagged": retagged, "graph": graph_result,
    }


async def set_skip_list(
    *,
    skills,
    items: list[str],
    activity=None,
    via: str = "ui",
) -> dict:
    """Replace the don't-autoclassify list (items the LLM must leave
    uncategorized for user review — gift cards, refunds, deposits)."""
    async with write_lock:
        path, data = _load_for_write(skills)
        category_config.set_dont_autoclassify(data, items)
        category_config.save_config(path, data)
        cleaned = data["dont_autoclassify"]
    _log_event(
        activity, "category_skiplist_updated",
        f"Updated finance don't-autoclassify list ({len(cleaned)} items)",
        {"items": cleaned},
        via,
    )
    return {"ok": True, "items": cleaned}
