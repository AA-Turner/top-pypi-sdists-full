"""The "which transactions still need a merchant, and can they be fixed" view.

720 rows on this vault carry no merchant. Presented as 720 individual tasks
that is not a workflow anyone completes; presented honestly it is three very
different piles, and only one of them is work:

  * **counterparty** (130) — income, loan payments, transfers. Salary from an
    employer and a mortgage instalment have a counterparty, not a seller.
    Asking for a merchant here is asking which shop you bought your own
    salary from, so these are excluded from the nag (never from assignment).
  * **recoverable** (69 expenses) — a merchant that ALREADY EXISTS is named
    in the description: "Apple.com iCloud prenumeration", "McAfee LiveSafe".
  * **product only** (the rest) — the description says what was BOUGHT and
    nothing about who sold it: "Makadam 8-16 1 lass", "Rensvajer diam 9mm".
    The import's own source marks these `_Unspecified` too, so there is
    nothing to recover — only a question to close (`none_recorded`).

Grouping is by description because the DECISION is per description, not per
row: 54 transactions say "Apple.com iCloud prenumeration" and they are one
judgement, not 54. 720 rows collapse to 389 groups.

Pure functions; the ledger fetch is a thin async wrapper. Shared by the HTTP
route and the banner so the number the user is nagged with and the rows the
dialog offers can never describe different populations (Rule 20).
"""

from __future__ import annotations

from typing import Any

from agntspace.finance.merchant_names import match_in_text
from agntspace.finance.merchant_suggest import PLACEHOLDER_MERCHANTS
from agntspace.finance.types import (
    MERCHANT_SOURCE_NONE_RECORDED,
    expects_merchant,
)

__all__ = [
    "GROUP_KIND_COUNTERPARTY",
    "GROUP_KIND_PRODUCT_ONLY",
    "GROUP_KIND_RECOVERABLE",
    "GROUP_KIND_SETTLED",
    "build_cleanup_view",
    "collapse_to_transactions",
]

GROUP_KIND_COUNTERPARTY = "counterparty"
GROUP_KIND_RECOVERABLE = "recoverable"
GROUP_KIND_PRODUCT_ONLY = "product_only"
GROUP_KIND_SETTLED = "settled"

_UNDESCRIBED = "(no description)"


def collapse_to_transactions(
    items: list[dict[str, Any]],
    *,
    placeholders: frozenset[str] = PLACEHOLDER_MERCHANTS,
) -> list[dict[str, Any]]:
    """Reduce flat line items to one record per placeholder-merchant transaction.

    Line items arrive one row per thing bought; the merchant is a property of
    the RECEIPT. Descriptions are joined in the order encountered so a
    two-item receipt reads as one decision.
    """
    by_txn: dict[str, dict[str, Any]] = {}
    for it in items:
        if (it.get("merchant_slug") or "").strip() not in placeholders:
            continue
        txn_id = it.get("txn_id")
        if not txn_id:
            continue
        rec = by_txn.get(txn_id)
        if rec is None:
            rec = by_txn[txn_id] = {
                "txn_id": txn_id,
                "descriptions": [],
                "txn_type": it.get("txn_type") or "",
                "merchant_source": it.get("merchant_source") or "",
                "currency": it.get("currency") or "",
                "txn_date": it.get("txn_date") or "",
                "category_slug": it.get("category_slug") or "",
            }
        desc = (it.get("description") or "").strip()
        if desc and desc not in rec["descriptions"]:
            rec["descriptions"].append(desc)
    for rec in by_txn.values():
        rec["description"] = " | ".join(rec["descriptions"]) or _UNDESCRIBED
        del rec["descriptions"]
    return list(by_txn.values())


def build_cleanup_view(
    items: list[dict[str, Any]],
    *,
    name_index: dict[str, str] | None = None,
    name_cfg: dict[str, Any] | None = None,
    placeholders: frozenset[str] = PLACEHOLDER_MERCHANTS,
) -> dict[str, Any]:
    """Group unassigned transactions by description and classify each group.

    Every count returned is a TRUE count over the whole input, computed
    before any slicing the caller may do for display (Rule 20).
    """
    txns = collapse_to_transactions(items, placeholders=placeholders)

    groups: dict[str, dict[str, Any]] = {}
    totals = {
        "transactions": len(txns),
        "needs_merchant": 0,
        GROUP_KIND_COUNTERPARTY: 0,
        GROUP_KIND_SETTLED: 0,
        GROUP_KIND_RECOVERABLE: 0,
        GROUP_KIND_PRODUCT_ONLY: 0,
        # Groups still asking for a merchant. The dialog pages through
        # these, so "Showing 50 of N" needs N to be the work, not every
        # group (settled and counterparty-only groups are listed last).
        "open_groups": 0,
    }

    for rec in txns:
        desc = rec["description"]
        settled = rec.get("merchant_source") == MERCHANT_SOURCE_NONE_RECORDED
        wanted = expects_merchant(rec.get("txn_type"))

        g = groups.get(desc)
        if g is None:
            hit = (
                match_in_text(desc, name_index, name_cfg) if name_index else None
            )
            g = groups[desc] = {
                "description": desc,
                "count": 0,
                "needs_merchant": 0,
                "settled": 0,
                "counterparty": 0,
                "txn_ids": [],
                "currencies": set(),
                "suggestion": hit,
                "evidence": (
                    f"names {hit['merchant_slug']}, a merchant you already have"
                    if hit else ""
                ),
                "kind": "",
            }
        g["count"] += 1
        g["txn_ids"].append(rec["txn_id"])
        if rec.get("currency"):
            g["currencies"].add(rec["currency"])
        if settled:
            g["settled"] += 1
            totals[GROUP_KIND_SETTLED] += 1
        elif not wanted:
            g["counterparty"] += 1
            totals[GROUP_KIND_COUNTERPARTY] += 1
        else:
            g["needs_merchant"] += 1
            totals["needs_merchant"] += 1

    for g in groups.values():
        g["currencies"] = sorted(g["currencies"])
        # The group's kind describes what the OPEN rows in it need. A group
        # whose rows are all settled or all counterparty is not work.
        if g["needs_merchant"] > 0:
            totals["open_groups"] += 1
        if g["needs_merchant"] == 0:
            g["kind"] = (
                GROUP_KIND_SETTLED if g["settled"] else GROUP_KIND_COUNTERPARTY
            )
        elif g["suggestion"] is not None:
            g["kind"] = GROUP_KIND_RECOVERABLE
            totals[GROUP_KIND_RECOVERABLE] += g["needs_merchant"]
        else:
            g["kind"] = GROUP_KIND_PRODUCT_ONLY
            totals[GROUP_KIND_PRODUCT_ONLY] += g["needs_merchant"]

    ordered = sorted(
        groups.values(),
        # Work first, biggest first. A settled or counterparty-only group is
        # still listed (so the user can revisit a decision) but never on top.
        key=lambda g: (g["needs_merchant"] == 0, -g["needs_merchant"], -g["count"]),
    )
    return {"groups": ordered, "totals": totals}


async def compute_cleanup_view(
    ledger: Any,
    *,
    merchant_resolver: Any = None,
    skills: Any = None,
    placeholders: frozenset[str] = PLACEHOLDER_MERCHANTS,
) -> dict[str, Any]:
    """Fetch every line item and build the cleanup view.

    Uses the SAME name index as the suggestion engine, so a merchant the
    dialog offers to pre-fill is the merchant "Suggest merchants" would
    apply — two surfaces, one answer.
    """
    from agntspace.finance.merchant_suggest import load_name_index

    items = await ledger.list_line_items(limit=10**7, offset=0)
    name_index, name_cfg = await load_name_index(merchant_resolver, skills)
    return build_cleanup_view(
        items, name_index=name_index, name_cfg=name_cfg, placeholders=placeholders,
    )
