"""Discount→item linking + net-per-item — make a separate discount row's
relationship to the item(s) it reduces EXPLICIT.

Swedish (and most EU) receipts print a discount/promo on its OWN row right after
the item it applies to:

    Lavandula stoechas   3 x 399,00   1197,00
    Perennials 30%                    -359,10   <- a discount ON the Lavandula

The extracted line items keep that faithful two-row structure, but nothing in
the flat list says the -359,10 belongs to the Lavandula, and the Lavandula line
shows its GROSS (1197,00), not the 837,90 actually paid. These pure helpers
recover the association deterministically so the UI can show the net per item
and analytics can roll a discount into its item's category.

**Multi-buy aware (2026-06-28).** A same-SKU multi-buy prints each unit on its
own row, then one promo row for the pair:

    MARGURITE                         49,95
    MARGURITE                         49,95
    MARGURITE 2 FÖR 79,90            -19,95   <- a discount on BOTH units

Attaching that discount to only the nearest single unit is wrong on two counts:
(a) the two identical items then show different net prices (49,95 vs 30,00) when
each really cost ~39,95; (b) a bigger promo whose magnitude EXCEEDS one unit
(e.g. "buy 2 get 60% off") fails a single-line magnitude guard and detaches
entirely, leaking the credit into the uncategorized bucket. So a discount
attaches to the whole RUN of consecutive identical-description units that
precede it (guarded by the run's COMBINED amount) and is spread evenly,
cent-exact, across them. A lone preceding item is just a run of one — identical
to the original single-line behavior.

**Derived, not persisted.** The link is a deterministic function of the line
order + amounts + descriptions (a discount can't exceed the run it discounts),
so it's recomputed on demand rather than stored — it can never go stale, and
there's no schema migration. If a user-overridable link is ever needed, persist
it then.

All functions are pure, take any sequence of objects exposing ``item_id`` /
``amount`` / ``description`` / ``category_slug`` (the ``LineItem`` shape), and
never raise.
"""
from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal, InvalidOperation
from typing import Any


def _amt(value: Any) -> Decimal:
    """Parse a canonical amount string to Decimal; 0 on anything unparseable."""
    try:
        return Decimal(str(value or "0"))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0")


def _grouped_links(items: Sequence[Any]) -> dict[str, list[str]]:
    """Map each discount line to the RUN of product lines it reduces.

    A run is a maximal block of consecutive positive lines that share the same
    (case-folded, stripped) description — a same-SKU multi-buy. A negative line
    attaches to the current run when its magnitude is at most the run's combined
    amount ("a discount can't exceed the items it discounts"). The combined-amount
    guard is what lets a multi-buy discount LARGER than one unit still link
    (where a single-line guard would detach it). Consecutive discounts after a
    run all attach to that run. A discount before any product, or larger than the
    whole run, simply doesn't appear.

    Returns ``{discount_item_id: [target_item_ids in receipt order]}``. The
    targets list is a run of one for an ordinary single-item discount. Never
    raises.
    """
    links: dict[str, list[str]] = {}
    run_ids: list[str] = []
    run_sum = Decimal("0")
    run_desc: str | None = None
    prev_positive = False
    for it in items:
        amt = _amt(getattr(it, "amount", "0"))
        item_id = getattr(it, "item_id", "") or ""
        desc = (getattr(it, "description", "") or "").strip().casefold()
        if amt > 0:
            # Extend the current run only when this positive line directly
            # follows another positive line with the SAME non-empty description.
            if prev_positive and desc and desc == run_desc:
                run_ids.append(item_id)
                run_sum += amt
            else:
                run_ids = [item_id]
                run_sum = amt
                run_desc = desc
            prev_positive = True
        elif amt < 0:
            if item_id and run_ids and abs(amt) <= run_sum:
                links[item_id] = list(run_ids)
            prev_positive = False  # a discount breaks run contiguity
        else:
            prev_positive = False
    return links


def _spread(total: Decimal, ids: list[str]) -> list[tuple[str, Decimal]]:
    """Split ``total`` across ``ids`` evenly and CENT-EXACT.

    Each target gets ``round(total / k)`` to the cent; the last target absorbs
    the rounding remainder so the parts always sum back to ``total`` exactly
    (no lost or invented cent). A single target gets the whole amount untouched.
    """
    k = len(ids)
    if k == 0:
        return []
    if k == 1:
        return [(ids[0], total)]
    share = (total / k).quantize(Decimal("0.01"))
    parts = [(i, share) for i in ids[:-1]]
    parts.append((ids[-1], total - share * (k - 1)))
    return parts


def link_discounts(items: Sequence[Any]) -> dict[str, str]:
    """Back-compat single-target view: ``{discount_item_id: target_item_id}``.

    The target is the NEAREST preceding unit (the run's last line) so the UI can
    indent the discount sub-row directly beneath the item block it belongs to —
    visual behavior is unchanged for ordinary single-item discounts. For a
    same-SKU multi-buy the discount is still spread across the whole run by
    :func:`net_amounts` / :func:`category_net`; this map just names where the
    sub-row renders. Lines that don't link are absent. Never raises.
    """
    return {disc: targets[-1] for disc, targets in _grouped_links(items).items() if targets}


def net_amounts(items: Sequence[Any]) -> dict[str, str]:
    """Net amount per line after attributing linked discounts.

    A product line → its amount plus its even share of every discount linked to
    its run (so each MARGURITE above nets 49.95 − 9.975 ≈ 39.97/39.98, and the
    Lavandula nets 1197 + (−359.10) = 837.90). A discount line → its own
    (negative) amount. Returns ``{item_id: canonical_net_string}``. Never raises.
    """
    groups = _grouped_links(items)
    base_by_id: dict[str, Decimal] = {}
    amt_by_id: dict[str, Decimal] = {}
    for it in items:
        item_id = getattr(it, "item_id", "") or ""
        amt = _amt(getattr(it, "amount", "0"))
        base_by_id[item_id] = amt
        amt_by_id[item_id] = amt
    add_by_id: dict[str, Decimal] = {}
    for disc_id, targets in groups.items():
        for tid, share in _spread(amt_by_id.get(disc_id, Decimal("0")), targets):
            add_by_id[tid] = add_by_id.get(tid, Decimal("0")) + share
    return {
        item_id: f"{base + add_by_id.get(item_id, Decimal('0')):.2f}"
        for item_id, base in base_by_id.items()
    }


def category_net(items: Sequence[Any]) -> dict[str, str]:
    """``{category_slug: net_total}`` with each linked discount rolled into its
    target run's category, so a discount never skews a separate bucket.

    Run members share a SKU and therefore a category, so the whole discount rolls
    into that shared category (no need to split it per-target for the rollup).
    Lines with no ``category_slug`` (and unlinked discounts) fall under ``""``
    (uncategorized). Never raises.
    """
    groups = _grouped_links(items)
    cat_by_id = {
        (getattr(it, "item_id", "") or ""): (getattr(it, "category_slug", "") or "")
        for it in items
    }
    # A discount inherits the category of its run (use the run's first member;
    # all run members share it).
    disc_cat = {
        disc: (cat_by_id.get(targets[0], "") if targets else "")
        for disc, targets in groups.items()
    }
    totals: dict[str, Decimal] = {}
    for it in items:
        item_id = getattr(it, "item_id", "") or ""
        amt = _amt(getattr(it, "amount", "0"))
        cat = disc_cat[item_id] if item_id in disc_cat else cat_by_id.get(item_id, "")
        totals[cat] = totals.get(cat, Decimal("0")) + amt
    return {cat: f"{total:.2f}" for cat, total in totals.items()}
