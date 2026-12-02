"""Data-driven merchant suggestions for transactions with a placeholder merchant.

When a transaction's merchant is a placeholder (e.g. ``unspecified`` from an
import where the source had no real seller), suggest the merchant the user
ACTUALLY used before for the same item or category — never an invented one
(Rule 16). Three grounded signals, strongest first:

  1. **Same item** — the same line-item description was bought from a known
     merchant before ("bought 'Motorolja 5W/40' at Biltema 4×").
  2. **Named in the description** — the description contains the name of a
     merchant that already exists ("Apple.com iCloud prenumeration" while
     Apple, Inc. is on file). Reads a seller out of text the user wrote;
     cannot mint a vendor, because the vocabulary is the merchant table.
  3. **Same category** — the dominant merchant for that category among the
     user's known-merchant purchases ("62% of your 'building-material'
     purchases are at Byggmax").

Signal 2 sits above category because a name in the text is evidence about
THIS row, while a category ratio is evidence about the average row. It sits
below same-item because a description names what was BOUGHT, and a product
can carry its maker's name rather than its seller's — "BOSCH
DAMMSUGARPÅSAR" was bought at Bauhaus. That is why `stopword_names` and the
existing-merchants-only vocabulary both exist, and why this stays a
suggestion carrying its evidence rather than an auto-fill.

A transaction with no grounded signal gets NO suggestion — it stays
unspecified rather than guessing. The inference is pure + unit-testable; the
ledger fetch/apply are thin async wrappers.
"""

from __future__ import annotations

import logging
from collections import Counter, defaultdict
from typing import Any

from agntspace.finance.merchant_names import (
    build_name_index,
    match_in_text,
)
from agntspace.finance.merchant_names import (
    resolve_config as resolve_name_config,
)
from agntspace.finance.types import MERCHANT_SOURCE_SUGGESTED

log = logging.getLogger(__name__)

__all__ = [
    "PLACEHOLDER_MERCHANTS",
    "apply_suggestions",
    "compute_suggestions",
    "group_suggestions",
    "infer_suggestions",
]

# Merchant slugs that mean "we don't really know who" — the import placeholder
# (`unspecified` from ENTI's "_Unspecified"), the engine's unknown fallback,
# and empty. The targets we try to resolve.
PLACEHOLDER_MERCHANTS: frozenset[str] = frozenset({
    "unspecified", "import-unknown-merchant", "unknown", "",
})

_MIN_CONFIDENCE = 0.5
_MIN_CATEGORY_RATIO = 0.45


def _norm(text: Any) -> str:
    return " ".join(str(text or "").lower().split())


def _suggest_for_item(
    item: dict[str, Any],
    desc_map: dict[str, Counter],
    cat_map: dict[str, Counter],
    min_confidence: float,
    name_index: dict[str, str] | None = None,
    name_cfg: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    # 1. Same item description (strongest)
    d = _norm(item.get("description"))
    if d and d in desc_map:
        ctr = desc_map[d]
        total = sum(ctr.values())
        merch, cnt = ctr.most_common(1)[0]
        ratio = cnt / total if total else 0.0
        conf = min(0.97, 0.7 + 0.05 * cnt) if ratio >= 0.5 else ratio
        if conf >= min_confidence:
            return {
                "merchant_slug": merch, "confidence": round(conf, 2), "method": "item",
                "evidence": f"bought '{str(item.get('description'))[:48]}' at {merch} {cnt}×",
            }
    # 2. A merchant already on file is NAMED in the description
    if name_index:
        hit = match_in_text(item.get("description"), name_index, name_cfg)
        if hit is not None and hit["confidence"] >= min_confidence:
            return {
                "merchant_slug": hit["merchant_slug"],
                "confidence": hit["confidence"],
                "method": "name",
                "evidence": (
                    f"'{str(item.get('description'))[:48]}' names "
                    f"{hit['merchant_slug']}, a merchant you already have"
                ),
            }
    # 3. Same category (weaker)
    c = item.get("category_slug") or ""
    if c and c in cat_map:
        ctr = cat_map[c]
        total = sum(ctr.values())
        merch, cnt = ctr.most_common(1)[0]
        ratio = cnt / total if total else 0.0
        conf = round(ratio * 0.85, 2)
        if ratio >= _MIN_CATEGORY_RATIO and conf >= min_confidence:
            return {
                "merchant_slug": merch, "confidence": conf, "method": "category",
                "evidence": f"{round(ratio * 100)}% of your '{c}' purchases are at {merch}",
            }
    return None


def infer_suggestions(
    items: list[dict[str, Any]],
    *,
    placeholders: frozenset[str] = PLACEHOLDER_MERCHANTS,
    min_confidence: float = _MIN_CONFIDENCE,
    name_index: dict[str, str] | None = None,
    name_cfg: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Per-transaction merchant suggestions from flattened line items.

    ``items`` are ``ledger.list_line_items`` dicts (``description``,
    ``category_slug``, ``txn_id``, ``merchant_slug``). Returns one suggestion
    per placeholder transaction that has a grounded signal:
    ``{txn_id, merchant_slug, confidence, method, evidence}``.

    ``name_index`` enables signal 2 (see module docstring); omitting it
    leaves the two history signals exactly as they were.
    """
    desc_map: dict[str, Counter] = defaultdict(Counter)
    cat_map: dict[str, Counter] = defaultdict(Counter)
    for it in items:
        m = (it.get("merchant_slug") or "").strip()
        if m in placeholders:
            continue
        d = _norm(it.get("description"))
        if d:
            desc_map[d][m] += 1
        c = it.get("category_slug") or ""
        if c:
            cat_map[c][m] += 1

    best: dict[str, dict[str, Any]] = {}
    for it in items:
        m = (it.get("merchant_slug") or "").strip()
        if m not in placeholders:
            continue
        txn_id = it.get("txn_id")
        if not txn_id:
            continue
        sug = _suggest_for_item(
            it, desc_map, cat_map, min_confidence, name_index, name_cfg,
        )
        if sug is None:
            continue
        prior = best.get(txn_id)
        if prior is None or sug["confidence"] > prior["confidence"]:
            best[txn_id] = {**sug, "txn_id": txn_id}
    return list(best.values())


def group_suggestions(suggestions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group per-transaction suggestions BY suggested merchant for bulk approval.

    Returns ``[{merchant_slug, count, avg_confidence, txn_ids, evidence}]`` sorted
    by count desc — so the UI can show "412 → Bauhaus" and approve a whole group.
    """
    groups: dict[str, dict[str, Any]] = {}
    for s in suggestions:
        g = groups.setdefault(s["merchant_slug"], {
            "merchant_slug": s["merchant_slug"], "txn_ids": [], "confidences": [],
            "evidence": s.get("evidence", ""),
        })
        g["txn_ids"].append(s["txn_id"])
        g["confidences"].append(s["confidence"])
    out = []
    for g in groups.values():
        confs = g.pop("confidences")
        out.append({
            "merchant_slug": g["merchant_slug"],
            "count": len(g["txn_ids"]),
            "avg_confidence": round(sum(confs) / len(confs), 2) if confs else 0.0,
            "txn_ids": g["txn_ids"],
            "evidence": g["evidence"],
        })
    out.sort(key=lambda x: (-x["count"], -x["avg_confidence"]))
    return out


# ── async ledger wrappers ──


async def load_name_index(
    merchant_resolver: Any, skills: Any = None,
) -> tuple[dict[str, str], dict[str, Any]]:
    """Build the signal-2 vocabulary from every merchant on file.

    Pages through ``list_merchants`` rather than trusting its default limit:
    at 200-per-page and 262 merchants a single call silently drops 62 of
    them, and the failure mode is invisible — the signal just quietly stops
    recognising the merchants that sort last (Rule 20).

    Returns ``({}, cfg)`` when no resolver is wired, which degrades signal 2
    off and leaves the history signals untouched.
    """
    cfg = resolve_name_config(skills)
    if merchant_resolver is None:
        return {}, cfg
    rows: list[dict[str, Any]] = []
    try:
        page, offset = 500, 0
        while True:
            batch = await merchant_resolver.list_merchants(limit=page, offset=offset)
            if not batch:
                break
            for m in batch:
                aliases = getattr(m, "aliases", None)
                rows.append({
                    "merchant_slug": getattr(m, "merchant_slug", ""),
                    "canonical_name": getattr(m, "canonical_name", ""),
                    "aliases": list(aliases) if isinstance(aliases, list) else [],
                })
            if len(batch) < page:
                break
            offset += page
    except Exception:
        log.warning("merchant name index build failed", exc_info=True)
        return {}, cfg
    return build_name_index(rows, cfg), cfg


async def compute_suggestions(ledger: Any, *, min_confidence: float = _MIN_CONFIDENCE,
                              placeholders: frozenset[str] = PLACEHOLDER_MERCHANTS,
                              merchant_resolver: Any = None,
                              skills: Any = None,
                              ) -> list[dict[str, Any]]:
    """Fetch every line item and infer suggestions for placeholder-merchant txns.

    THE shared computation: the preview route and the apply route both call
    this, so the merchant a user approves is the merchant that gets written.
    Building the name index in either caller instead would let the two drift
    into showing one answer and applying another.
    """
    items = await ledger.list_line_items(limit=10**7, offset=0)
    name_index, name_cfg = await load_name_index(merchant_resolver, skills)
    return infer_suggestions(
        items, placeholders=placeholders, min_confidence=min_confidence,
        name_index=name_index, name_cfg=name_cfg,
    )


async def apply_suggestions(ledger: Any, mapping: dict[str, str]) -> int:
    """Set each ``txn_id``'s merchant to the mapped slug. Returns # applied."""
    applied = 0
    for txn_id, merchant_slug in mapping.items():
        try:
            if await ledger.update_transaction_meta(
                txn_id,
                merchant_slug=merchant_slug,
                # A MATCH against the user's own history, not something
                # anyone recorded about this receipt. Stamping it is what
                # lets the card say so instead of presenting a guess and an
                # imported fact identically.
                merchant_source=MERCHANT_SOURCE_SUGGESTED,
            ):
                applied += 1
        except Exception:  # noqa: BLE001 — one bad row never kills the batch
            log.warning("merchant apply failed for %s", txn_id, exc_info=True)
    return applied
