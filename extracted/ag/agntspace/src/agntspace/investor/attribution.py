"""Which holdings actually drove the return, and by how much.

A portfolio went up 13.7%. Attribution answers the next question — *because of
what?* — by splitting that figure across the positions that produced it.

The arithmetic is one line per holding:

    contribution = (end_value - start_value - net_flow_in) / start_total

Subtracting the flow is the whole game. Buying 10,000 more of something raises
its value by 10,000 without contributing a krona of RETURN, and every naive
attribution reports that purchase as the best-performing position in the book.
It is the same trap that produced a 593.9% "return" on this book's chart and a
-18.2% drawdown where the truth was -3.5%: value moved, performance did not.

**The residual is reported, never normalised away.** Contributions should sum
to the period's actual return; when they do not, something is unaccounted for
— an unpriced line, a flow we could not attribute, a currency effect. Most
tools scale the contributions so the column adds up, which produces a tidy
table that quietly hides exactly the thing worth knowing. Here the gap is a
row: `residual_pct`, with its causes named.

**A position that cannot be valued at BOTH ends is excluded and listed.** Its
contribution is genuinely unknown, and assuming zero would silently redistribute
its real effect across everything else — making every other row wrong by a
little, invisibly.
"""

from __future__ import annotations

import logging
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

log = logging.getLogger(__name__)

__all__ = ["build_attribution"]


def _dec(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError, ArithmeticError):
        return None


def _index(lines: Sequence[Any]) -> dict[str, dict]:
    """instrument_id -> {value, priced}. Positions across accounts are ONE
    holding: the question "what drove my return" does not reset per broker."""
    out: dict[str, dict] = {}
    for ln in lines:
        iid = getattr(ln, "instrument_id", "") or ""
        if not iid:
            continue
        value = _dec(getattr(ln, "value_base", ""))
        priced = getattr(ln, "status", "") != "unpriced" and value is not None
        row = out.setdefault(iid, {"value": Decimal(0), "priced": True})
        if priced:
            row["value"] += value or Decimal(0)
        else:
            # One unpriced leg makes the whole holding unattributable: the
            # total is understated by an unknown amount.
            row["priced"] = False
    return out


def build_attribution(
    *,
    start_lines: Sequence[Any],
    end_lines: Sequence[Any],
    start_total: Any,
    end_total: Any,
    flows_by_instrument: Mapping[str, Any] | None = None,
    labels: Mapping[str, str] | None = None,
    start_date: str = "",
    end_date: str = "",
    residual_tolerance_pct: float = 0.05,
) -> dict:
    """Per-holding contribution to the period's return.

    ``flows_by_instrument`` maps instrument_id -> net amount paid IN over the
    period, in base currency (a buy is positive, a sell negative). Absent
    entries are treated as zero flow, which is correct for a holding nobody
    traded.
    """
    labels = dict(labels or {})
    flows = dict(flows_by_instrument or {})

    s_total = _dec(start_total)
    e_total = _dec(end_total)
    if s_total is None or s_total <= 0:
        return {
            "rows": [],
            "refusal": "no_start_value",
            "note": (
                "The period has no starting value to divide by, so a "
                "contribution cannot be expressed as a share of anything."
            ),
        }

    start = _index(start_lines)
    end = _index(end_lines)
    hundred = Decimal(100)

    rows: list[dict] = []
    unattributable: list[str] = []
    attributed = Decimal(0)

    for iid in sorted(set(start) | set(end)):
        s_row = start.get(iid, {"value": Decimal(0), "priced": True})
        e_row = end.get(iid, {"value": Decimal(0), "priced": True})

        # Unpriced at EITHER end makes the change unknowable. Assuming zero
        # would redistribute its real effect across every other row, making
        # them all slightly wrong in a way nothing surfaces.
        if not s_row["priced"] or not e_row["priced"]:
            unattributable.append(labels.get(iid, iid))
            continue

        flow = _dec(flows.get(iid, 0)) or Decimal(0)
        gain = e_row["value"] - s_row["value"] - flow
        contribution = gain / s_total * hundred
        attributed += contribution

        # A holding that APPEARS from nothing with no recorded purchase, or
        # vanishes with no recorded sale, is almost never a real ±100% move.
        # It is an instrument-identity change, a re-seeded book, or a missing
        # transaction — and reporting it as the largest contributor in the
        # table is worse than useless, because it is the row a reader would
        # act on first. Found by running this against the real book, where a
        # renamed instrument produced +89.75% for a position that "appeared"
        # and -100% for the one it replaced.
        suspect = ""
        if s_row["value"] == 0 and flow == 0 and e_row["value"] > 0:
            suspect = (
                "Appeared with no recorded purchase — most likely an "
                "instrument-identity change or a missing transaction, not a "
                "gain. Treat this contribution as unexplained."
            )
        elif e_row["value"] == 0 and flow == 0 and s_row["value"] > 0:
            suspect = (
                "Vanished with no recorded sale — most likely an "
                "instrument-identity change or a missing transaction, not a "
                "total loss."
            )

        rows.append({
            "instrument_id": iid,
            "instrument": labels.get(iid, iid),
            # Empty when the row is ordinary. Non-empty is a warning the UI
            # must render beside the number, not a footnote below the table.
            "suspect": suspect,
            "start_value": str(s_row["value"]),
            "end_value": str(e_row["value"]),
            "net_flow": str(flow),
            "gain": str(gain),
            "contribution_pct": f"{contribution:+.2f}",
            # The position's OWN return, distinct from its contribution. A 40%
            # gain on 1% of the book contributes 0.4% — showing only one of the
            # two invites exactly the wrong conclusion about which mattered.
            "return_pct": (
                f"{(gain / s_row['value'] * hundred):+.2f}"
                if s_row["value"] > 0 else ""
            ),
        })

    # Biggest movers first, in ABSOLUTE terms: the worst detractor is as much
    # the answer to "what drove this" as the best contributor.
    rows.sort(key=lambda r: abs(float(r["contribution_pct"])), reverse=True)

    # The headline must be on the SAME basis as the rows, or the residual is
    # just the flows and the number on top is not a return at all.
    #
    # Found by rendering: with the raw value change this reported +593.89% for
    # a book that grew mostly by contribution — the identical figure
    # dev-history records as a past bug on the portfolio chart. Rows exclude
    # flows; the total must too, or comparing them is meaningless.
    total_flow = sum((_dec(v) or Decimal(0) for v in flows.values()), Decimal(0))
    value_change = (e_total - s_total) if e_total is not None else None
    total_return = (
        (value_change - total_flow) / s_total * hundred
        if value_change is not None else None
    )
    residual = (
        total_return - attributed if total_return is not None else None
    )

    causes: list[str] = []
    if unattributable:
        causes.append(
            f"{len(unattributable)} holding(s) could not be valued at both "
            f"ends: {', '.join(unattributable[:5])}"
        )
    if not flows:
        causes.append(
            "No per-holding flows were supplied, so any purchase or sale in "
            "the period is counted as performance"
        )
    suspects = [r["instrument"] for r in rows if r["suspect"]]
    if suspects:
        causes.append(
            f"{len(suspects)} holding(s) appeared or vanished with no recorded "
            f"trade ({', '.join(suspects[:4])}) — their contributions are "
            f"unexplained rather than earned"
        )

    return {
        "rows": rows,
        "start_date": start_date,
        "end_date": end_date,
        "total_return_pct": (
            f"{total_return:+.2f}" if total_return is not None else None
        ),
        # The raw change in value, kept ALONGSIDE rather than instead of the
        # return. A book that doubled because its owner paid in should be able
        # to see both facts; showing only the value change calls saving
        # performance, and showing only the return hides that the book grew.
        "value_change_pct": (
            f"{(value_change / s_total * hundred):+.2f}"
            if value_change is not None else None
        ),
        "net_flow_total": str(total_flow),
        # How much of the headline comes from rows that are ARTEFACTS. On the
        # live book +451.87 of a +445.83 "return" came from one identity
        # change — so the total was arithmetically consistent, had a zero
        # residual, and was still not a return. A reader needs that stated at
        # the top, not inferred by noticing a warning three rows down.
        "suspect_contribution_pct": (
            f"{sum((Decimal(r['contribution_pct']) for r in rows if r['suspect']), Decimal(0)):+.2f}"
            if any(r["suspect"] for r in rows) else None
        ),
        "attributed_pct": f"{attributed:+.2f}",
        # Reported, never normalised away. A tidy column that always adds up is
        # a column that has hidden its own error.
        "residual_pct": f"{residual:+.2f}" if residual is not None else None,
        "residual_material": (
            residual is not None and abs(residual) > Decimal(str(residual_tolerance_pct))
        ),
        "unattributable": unattributable,
        "residual_causes": causes,
        "basis_note": (
            "Contribution subtracts money paid in. A purchase raises a "
            "holding's value without contributing return, and counting it "
            "would name whatever you bought most as your best performer."
        ),
    }
