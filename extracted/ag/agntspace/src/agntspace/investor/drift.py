"""Allocation drift: the whole book against the target mix the user wrote.

This is where two verdict signals belonged and briefly did not. They were
written into the per-position rules file and never emitted, because drift is
structurally a PORTFOLIO question — it needs every position aggregated by asset
class and compared against a target mix — and `build_position_verdict` is handed
exactly one position. Emitting it there would have meant each holding
independently guessing at a whole-book fact.

Three refusals carry it, and each is a way this could quietly lie:

1. **An empty `targets:` is not "balanced", it is UNDECIDED.** No targets means
   no drift, reported as such. A default target mix would be the product
   inventing an allocation policy and then grading the user against it.

2. **A class that cannot be valued is EXCLUDED and named.** With an unpriced
   holding in it, a class's weight is understated — and a weight computed over
   a partial book, compared against a target, produces a confident "you are
   underweight" about a class that may be exactly on target. So a partial
   valuation refuses rather than reporting drift it cannot stand behind.

3. **The mapping from instrument to class is the USER'S**, read from the same
   policy that declares the targets. A built-in "equity means stocks and ETFs"
   would silently decide that someone's bond ETF is equity, which is the sort
   of judgement that quietly makes a whole allocation report wrong.
"""

from __future__ import annotations

import logging
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

log = logging.getLogger(__name__)

__all__ = ["build_allocation_drift"]


def _dec(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value).strip().replace("%", ""))
    except (InvalidOperation, ValueError, ArithmeticError):
        return None


def build_allocation_drift(
    *,
    policy: Mapping[str, Any],
    valuation_run: Any,
    instrument_kinds: Mapping[str, str],
    class_map: Mapping[str, str] | None = None,
) -> dict:
    """Compare actual class weights against the policy's targets and bands.

    ``instrument_kinds`` maps instrument_id -> kind. ``class_map`` maps a kind
    to one of the user's declared class names; when absent, a kind matches a
    target whose ``class`` equals it verbatim. Nothing is guessed: a kind with
    no route to a declared class lands in ``unmapped`` and is reported, never
    folded into whichever class looks closest.
    """
    targets: Sequence[Mapping[str, Any]] = list(policy.get("targets") or [])
    if not targets:
        # Silent, not balanced. The distinction is the whole point.
        return {
            "has_targets": False,
            "rows": [],
            "unmapped": [],
            "note": (
                "Your policy declares no target allocation, so there is nothing "
                "to drift from. That is silence, not a balanced book."
            ),
        }

    total = _dec(getattr(getattr(valuation_run, "total", None), "amount", ""))
    lines = list(getattr(valuation_run, "lines", None) or [])
    unpriced = [ln for ln in lines if getattr(ln, "status", "") == "unpriced"]

    if not total or total == 0:
        return {
            "has_targets": True,
            "rows": [],
            "unmapped": [],
            "refusal": "no_total",
            "note": (
                "The book has no computable total, so class weights cannot be "
                "derived. Declare a base currency or record the missing prices."
            ),
        }

    if unpriced:
        # A weight computed over a partial book, compared against a target,
        # produces a confident "underweight" about a class that may be exactly
        # on target. Refusing is the only honest option.
        return {
            "has_targets": True,
            "rows": [],
            "unmapped": [],
            "refusal": "partial_valuation",
            "unpriced_count": len(unpriced),
            "note": (
                f"{len(unpriced)} position(s) could not be priced, so every "
                f"class weight would be understated. Drift is not reported "
                f"against a partial book."
            ),
        }

    # ── Aggregate by the user's own class names ──────────────────────────
    by_class: dict[str, Decimal] = {}
    unmapped: list[str] = []
    for ln in lines:
        value = _dec(getattr(ln, "value_base", ""))
        if value is None:
            continue
        kind = instrument_kinds.get(getattr(ln, "instrument_id", ""), "")
        cls = (class_map or {}).get(kind, kind)
        declared = {str(t.get("class") or "").strip().lower() for t in targets}
        if cls.strip().lower() not in declared:
            if kind and kind not in unmapped:
                unmapped.append(kind)
            continue
        by_class[cls.strip().lower()] = by_class.get(cls.strip().lower(), Decimal(0)) + value

    hundred = Decimal(100)
    rows = []
    for target in targets:
        name = str(target.get("class") or "").strip()
        want = _dec(target.get("target"))
        band = _dec(target.get("band"))
        if not name or want is None:
            continue
        actual_value = by_class.get(name.lower(), Decimal(0))
        actual = actual_value / total * hundred
        delta = actual - want
        # A band of 0 or absent means "no tolerance declared" — then any
        # deviation is reported as drift rather than silently permitted.
        outside = abs(delta) > band if band is not None else delta != 0
        rows.append({
            "class": name,
            "target_pct": str(want),
            "band_pct": str(band) if band is not None else "",
            "actual_pct": f"{actual:.2f}",
            "delta_pct": f"{delta:+.2f}",
            "outside_band": bool(outside),
            # The direction the user would act in. Named rather than inferred
            # from the sign at each render site, so every surface agrees.
            "direction": "trim" if delta > 0 else ("add" if delta < 0 else "on_target"),
        })

    rows.sort(key=lambda r: abs(float(r["delta_pct"])), reverse=True)
    return {
        "has_targets": True,
        "rows": rows,
        # Reported, never folded into a neighbouring class. A holding the
        # policy has no home for is a gap in the POLICY, and hiding it would
        # make the percentages add up while meaning less.
        "unmapped": sorted(unmapped),
        "note": (
            f"Kinds with no declared class: {', '.join(sorted(unmapped))}. "
            f"They are excluded from every row above."
            if unmapped else ""
        ),
    }
