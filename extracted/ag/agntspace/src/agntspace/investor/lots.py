"""Tax-lot selection and realisation — PURE. No I/O, no clock, no DB.

The highest-risk correctness surface in the subsystem: a bug here silently
corrupts every realised gain, every unrealised P&L and every tax figure derived
from them, and none of it looks wrong. Hence pure functions over rows-in /
rows-out, property-tested against hand-computed fixtures before anything consumes
them. The stateful replay that feeds this lives in ``investor/replay.py``.

**Lots are recorded for every method, including average cost.** Average is not
"no lots" — it is "consume pro-rata across the whole pool at the pool's weighted
average unit cost". One storage model therefore serves FIFO, LIFO, HIFO,
specific-lot and average, which matters because a Swedish AF account
(*genomsnittsmetoden*) and a US account (FIFO) can sit side by side in one vault
and must share a code path.

Four invariants, each of which exists because violating it produces a plausible
number rather than an error:

1. **An oversell never invents a lot.** Selling more than you hold returns the
   unmatched quantity for the caller to flag. Manufacturing a zero-basis lot to
   cover it reports the entire proceeds as gain.
2. **Unknown basis propagates as ``None``, never as zero.** A ``transfer_in``
   whose originating broker supplied no cost is genuinely unknown. Zero cost
   manufactures a 100% gain; market value manufactures a 0% gain, and the second
   is worse because nothing about it looks wrong.
3. **Under average cost, an unknown lot poisons the whole pool.** The pool is one
   pool: if part of it has no known cost, the pool's average cost is not a
   number. Reporting the average of the known part as if it were the average of
   the whole is a fabrication by omission.
4. **Allocations reconcile exactly.** Cost split across a partial consumption
   sums back to the lot's original cost; proceeds split across slices sum back to
   the net proceeds. ``infra.money.allocate`` (largest-remainder) is what
   guarantees it — a per-slice ``round()`` does not, and once the parts stop
   tying out to the whole every downstream reconciliation inherits a residual
   nobody can explain.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import ROUND_DOWN, Decimal
from enum import Enum
from typing import TYPE_CHECKING

from agntspace.infra.money import (
    MoneyError,
    allocate,
    compare,
    div,
    fmt,
    fmt_qty,
    mul,
    parse,
    sub,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = [
    "BasisMethod",
    "LotRow",
    "LotSlice",
    "OversellError",
    "RealisationResult",
    "SelectionResult",
    "SplitResult",
    "apply_split",
    "realise",
    "select_lots",
]


class BasisMethod(str, Enum):
    """How a disposal chooses which lots it consumes.

    The default for an account comes from its tax regime YAML, never from here —
    a jurisdiction prescribing average cost and one prescribing FIFO are the same
    machinery with a different setting (Rule 12).
    """

    FIFO = "fifo"
    LIFO = "lifo"
    AVERAGE = "average"
    HIFO = "hifo"
    SPECIFIC = "specific"


class OversellError(ValueError):
    """A ``specific`` selection did not cover the requested quantity.

    Only ``specific`` raises. Every other method returns the shortfall as
    ``SelectionResult.unmatched_qty`` so the caller can record an audit flag and
    keep going — a data-entry gap should surface as a reviewable discrepancy, not
    abort an import. ``specific`` is different because the caller named exact
    lots: silently falling back to FIFO for the remainder would consume lots the
    user did not choose, at a basis they did not intend.
    """


@dataclass(frozen=True, slots=True)
class LotRow:
    """An open lot, as stored.

    ``cost_total`` is ``None`` when the basis is genuinely unknown — see
    invariant 2. ``fx_rate_at_open`` is ``None`` when the lot was opened in the
    account's base currency (no conversion happened) or when the rate was never
    captured; the two are distinguished by ``cost_ccy == base_ccy`` at the call
    site rather than by a sentinel here.
    """

    lot_id: str
    qty_remaining: str
    cost_total: str | None
    cost_ccy: str
    open_date: str
    sequence_no: int = 0
    fx_rate_at_open: str | None = None
    basis_status: str = "known"

    @property
    def has_known_basis(self) -> bool:
        return self.cost_total is not None and self.basis_status == "known"

    def unit_cost(self, *, precision: int = 8) -> str | None:
        """Cost per unit, or ``None`` when the basis is unknown."""
        if self.cost_total is None:
            return None
        qty = parse(self.qty_remaining)
        if qty == 0:
            return None
        return div(self.cost_total, self.qty_remaining, precision=precision)


@dataclass(frozen=True, slots=True)
class LotSlice:
    """The portion of one lot consumed by one disposal."""

    lot_id: str
    qty: str
    cost_total: str | None
    cost_ccy: str
    open_date: str
    fx_at_open: str | None
    basis_status: str
    lot_cost_remaining: str | None = None
    fully_consumed: bool = False


@dataclass(frozen=True, slots=True)
class SelectionResult:
    slices: tuple[LotSlice, ...]
    unmatched_qty: str
    method: BasisMethod
    pool_basis_unknown: bool = False

    @property
    def is_oversell(self) -> bool:
        return compare(self.unmatched_qty, "0") != 0


@dataclass(frozen=True, slots=True)
class SliceRealisation:
    lot_id: str
    qty: str
    proceeds_local: str
    cost_local: str | None
    pnl_local: str | None
    pnl_base: str | None
    fx_component: str | None
    gap_reason: str = ""


@dataclass(frozen=True, slots=True)
class RealisationResult:
    slices: tuple[SliceRealisation, ...]
    proceeds_net: str
    total_pnl_local: str | None
    total_pnl_base: str | None
    total_fx_component: str | None
    gaps: tuple[str, ...]

    @property
    def is_partial(self) -> bool:
        return bool(self.gaps)


@dataclass(frozen=True, slots=True)
class SplitResult:
    lots: tuple[LotRow, ...]
    residual_qty: str


def _order_key_fifo(lot: LotRow) -> tuple:
    return (lot.open_date, lot.sequence_no, lot.lot_id)


def _sorted_for(method: BasisMethod, lots: Sequence[LotRow]) -> list[LotRow]:
    """Deterministic consumption order. Ties always break on ``lot_id``."""
    if method is BasisMethod.FIFO:
        return sorted(lots, key=_order_key_fifo)
    if method is BasisMethod.LIFO:
        return sorted(lots, key=_order_key_fifo, reverse=True)
    if method is BasisMethod.HIFO:
        # Highest cost first. Unknown-basis lots sort LAST rather than first:
        # they have no unit cost to compare, and deferring them keeps the
        # unknown-basis contamination out of a disposal that known lots could
        # have covered on their own.
        def hifo_key(lot: LotRow) -> tuple:
            unit = lot.unit_cost()
            known = unit is not None
            return (
                0 if known else 1,
                -parse(unit) if known else Decimal(0),
                lot.open_date,
                lot.lot_id,
            )

        return sorted(lots, key=hifo_key)
    return list(lots)


def select_lots(
    open_lots: Sequence[LotRow],
    *,
    qty_to_close: str,
    method: BasisMethod | str,
    specific_lot_ids: Sequence[str] = (),
    qty_precision: int,
    money_precision: int = 2,
) -> SelectionResult:
    """Choose which lots a disposal consumes, and at what cost.

    Returns slices plus ``unmatched_qty``. A non-zero ``unmatched_qty`` is an
    OVERSELL: the caller records an audit flag and never fabricates a lot to
    cover it (invariant 1).

    Cost is split with ``allocate`` so a partially-consumed lot's slice cost plus
    its remaining cost equal its original cost EXACTLY (invariant 4). Each
    slice's ``lot_cost_remaining`` carries that remainder, so the caller writes
    the lot back without recomputing and without drift.
    """
    meth = BasisMethod(method)
    want = parse(qty_to_close, field="qty_to_close")
    if want < 0:
        want = -want
    if want == 0:
        return SelectionResult(slices=(), unmatched_qty="0", method=meth)

    live = [lot for lot in open_lots if parse(lot.qty_remaining) > 0]

    if meth is BasisMethod.AVERAGE:
        return _select_average(
            live,
            want=want,
            qty_precision=qty_precision,
            money_precision=money_precision,
        )

    if meth is BasisMethod.SPECIFIC:
        by_id = {lot.lot_id: lot for lot in live}
        missing = [lid for lid in specific_lot_ids if lid not in by_id]
        if missing:
            raise OversellError(
                f"specific-lot selection names lots that are not open: {missing}"
            )
        ordered = [by_id[lid] for lid in specific_lot_ids]
    else:
        ordered = _sorted_for(meth, live)

    slices: list[LotSlice] = []
    remaining = want
    for lot in ordered:
        if remaining <= 0:
            break
        lot_qty = parse(lot.qty_remaining)
        take = min(lot_qty, remaining)
        take_str = fmt_qty(take, precision=qty_precision)
        if parse(take_str) == 0:
            continue
        slices.append(_slice_of(lot, take_str, money_precision=money_precision))
        remaining -= parse(take_str)

    unmatched = fmt_qty(max(remaining, Decimal(0)), precision=qty_precision)
    if meth is BasisMethod.SPECIFIC and compare(unmatched, "0") != 0:
        raise OversellError(
            f"specific-lot selection covers {fmt_qty(want - remaining, precision=qty_precision)} "
            f"of {fmt_qty(want, precision=qty_precision)} — falling back to another "
            "method would consume lots the caller did not choose"
        )
    return SelectionResult(
        slices=tuple(slices), unmatched_qty=unmatched, method=meth
    )


def _slice_of(lot: LotRow, take_str: str, *, money_precision: int) -> LotSlice:
    """Carve ``take_str`` units out of one lot, splitting its cost exactly."""
    lot_qty = parse(lot.qty_remaining)
    take = parse(take_str)
    fully = take >= lot_qty

    if lot.cost_total is None:
        return LotSlice(
            lot_id=lot.lot_id,
            qty=take_str,
            cost_total=None,
            cost_ccy=lot.cost_ccy,
            open_date=lot.open_date,
            fx_at_open=lot.fx_rate_at_open,
            basis_status=lot.basis_status or "unknown",
            lot_cost_remaining=None,
            fully_consumed=fully,
        )

    if fully:
        slice_cost, remaining_cost = lot.cost_total, fmt("0", precision=money_precision)
    else:
        # Largest-remainder split guarantees slice + remainder == original.
        slice_cost, remaining_cost = allocate(
            lot.cost_total,
            [take_str, fmt_qty(lot_qty - take, precision=12)],
            precision=money_precision,
        )
    return LotSlice(
        lot_id=lot.lot_id,
        qty=take_str,
        cost_total=slice_cost,
        cost_ccy=lot.cost_ccy,
        open_date=lot.open_date,
        fx_at_open=lot.fx_rate_at_open,
        basis_status=lot.basis_status,
        lot_cost_remaining=remaining_cost,
        fully_consumed=fully,
    )


def _select_average(
    live: Sequence[LotRow], *, want: Decimal, qty_precision: int, money_precision: int
) -> SelectionResult:
    """Pro-rata consumption across the whole pool at the pool's average cost.

    Every open lot contributes ``qty_i / total_qty`` of the disposal, which is
    what "the pool is fungible" means mechanically. If ANY lot in the pool has an
    unknown basis the pooled average is not a number, so every slice comes back
    unknown (invariant 3) — reporting the average of the known part as the
    average of the whole would be a fabrication by omission.
    """
    if not live:
        return SelectionResult(
            slices=(), unmatched_qty=fmt_qty(want, precision=qty_precision),
            method=BasisMethod.AVERAGE,
        )

    ordered = sorted(live, key=_order_key_fifo)
    total_qty = sum((parse(lot.qty_remaining) for lot in ordered), Decimal(0))
    take_total = min(want, total_qty)
    unmatched = fmt_qty(max(want - total_qty, Decimal(0)), precision=qty_precision)

    pool_unknown = any(not lot.has_known_basis for lot in ordered)

    qty_parts = allocate(
        fmt_qty(take_total, precision=qty_precision),
        [lot.qty_remaining for lot in ordered],
        precision=qty_precision,
    )

    cost_parts: list[str | None]
    if pool_unknown:
        cost_parts = [None] * len(ordered)
    else:
        pool_cost = Decimal(0)
        for lot in ordered:
            pool_cost += parse(lot.cost_total or "0")
        # Cost consumed = pool_cost x (take_total / total_qty), then split across
        # lots by the quantity each contributed — so the parts sum exactly.
        consumed_cost = (
            fmt("0", precision=money_precision)
            if total_qty == 0
            else mul(
                fmt(pool_cost, precision=money_precision),
                div(
                    fmt_qty(take_total, precision=qty_precision),
                    fmt_qty(total_qty, precision=qty_precision),
                    precision=12,
                ),
                precision=money_precision,
            )
        )
        cost_parts = list(
            allocate(consumed_cost, qty_parts, precision=money_precision)
        )

    slices: list[LotSlice] = []
    for lot, take_str, cost in zip(ordered, qty_parts, cost_parts, strict=True):
        if parse(take_str) == 0:
            continue
        lot_qty = parse(lot.qty_remaining)
        fully = parse(take_str) >= lot_qty
        remaining_cost: str | None
        if cost is None or lot.cost_total is None:
            remaining_cost = None
        elif fully:
            remaining_cost = fmt("0", precision=money_precision)
        else:
            remaining_cost = sub(lot.cost_total, cost, precision=money_precision)
        slices.append(
            LotSlice(
                lot_id=lot.lot_id,
                qty=take_str,
                cost_total=cost,
                cost_ccy=lot.cost_ccy,
                open_date=lot.open_date,
                fx_at_open=lot.fx_rate_at_open,
                basis_status="unknown" if pool_unknown else lot.basis_status,
                lot_cost_remaining=remaining_cost,
                fully_consumed=fully,
            )
        )
    return SelectionResult(
        slices=tuple(slices),
        unmatched_qty=unmatched,
        method=BasisMethod.AVERAGE,
        pool_basis_unknown=pool_unknown,
    )


def realise(
    slices: Sequence[LotSlice],
    *,
    proceeds_gross: str,
    proceeds_ccy: str,
    fees: str = "0",
    fx_at_close: str | None = None,
    base_ccy: str = "",
    money_precision: int = 2,
) -> RealisationResult:
    """Compute realised P&L for one disposal, in local AND base currency.

    Proceeds net of fees are allocated pro-rata by quantity across the slices
    (exactly — see invariant 4), then each slice's gain is proceeds minus cost.

    **The base-currency figure is decomposed**, because for a Swedish AF account
    holding US stock the taxable gain is computed in SEK, and a position flat in
    USD with a stronger dollar is a real taxable SEK gain. Three numbers per
    slice: ``pnl_local`` (did the asset move), ``pnl_base`` (the taxable figure)
    and ``fx_component`` (how much of the base gain was purely currency). Showing
    only base hides why; showing only local is tax-wrong.

    Any slice with an unknown basis, or needing an FX rate that was not supplied,
    yields ``pnl_base = None`` and a named gap. A ``None`` is never coerced to
    zero, and ``total_pnl_base`` is ``None`` whenever any slice is missing —
    a total that silently drops its unknown rows is the purest Rule 20 failure.
    """
    if not slices:
        return RealisationResult(
            slices=(), proceeds_net=fmt(proceeds_gross, precision=money_precision),
            total_pnl_local=fmt("0", precision=money_precision),
            total_pnl_base=fmt("0", precision=money_precision),
            total_fx_component=fmt("0", precision=money_precision),
            gaps=(),
        )

    net = sub(proceeds_gross, fees or "0", precision=money_precision)
    # Largest-remainder, NOT a per-slice round(). Verified by reverting: naive
    # rounding splits 1.00 three ways as 0.33+0.33+0.33 and loses a cent. The
    # hand-computed 100:20 fixture does NOT catch it (that one happens to round
    # exactly either way) — only the property test does.
    proceeds_parts = allocate(
        net, [s.qty for s in slices], precision=money_precision
    )

    same_ccy = bool(base_ccy) and proceeds_ccy.upper() == base_ccy.upper()
    close_rate = "1" if same_ccy else fx_at_close

    out: list[SliceRealisation] = []
    gaps: list[str] = []
    pnl_local_total = Decimal(0)
    pnl_base_total = Decimal(0)
    fx_total = Decimal(0)
    base_is_partial = False

    for sl, proceeds in zip(slices, proceeds_parts, strict=True):
        gap = ""
        pnl_local: str | None = None
        pnl_base: str | None = None
        fx_component: str | None = None

        if sl.cost_total is None:
            gap = f"lot {sl.lot_id}: basis_unknown"
        else:
            pnl_local = sub(proceeds, sl.cost_total, precision=money_precision)
            pnl_local_total += parse(pnl_local)

            open_rate = "1" if same_ccy else sl.fx_at_open
            if close_rate is None or open_rate is None:
                gap = f"lot {sl.lot_id}: no_fx"
            else:
                proceeds_base = mul(proceeds, close_rate, precision=money_precision)
                cost_base = mul(sl.cost_total, open_rate, precision=money_precision)
                pnl_base = sub(proceeds_base, cost_base, precision=money_precision)
                # The slice of the base gain attributable purely to currency:
                # what is left after revaluing the LOCAL gain at the close rate.
                fx_component = sub(
                    pnl_base,
                    mul(pnl_local, close_rate, precision=money_precision),
                    precision=money_precision,
                )
                pnl_base_total += parse(pnl_base)
                fx_total += parse(fx_component)

        if gap:
            gaps.append(gap)
            base_is_partial = True
        out.append(
            SliceRealisation(
                lot_id=sl.lot_id,
                qty=sl.qty,
                proceeds_local=proceeds,
                cost_local=sl.cost_total,
                pnl_local=pnl_local,
                pnl_base=pnl_base,
                fx_component=fx_component,
                gap_reason=gap,
            )
        )

    any_local = any(s.pnl_local is not None for s in out)
    return RealisationResult(
        slices=tuple(out),
        proceeds_net=net,
        total_pnl_local=(
            fmt(pnl_local_total, precision=money_precision)
            if any_local and not any(s.cost_local is None for s in out)
            else None
        ),
        total_pnl_base=(
            None if base_is_partial else fmt(pnl_base_total, precision=money_precision)
        ),
        total_fx_component=(
            None if base_is_partial else fmt(fx_total, precision=money_precision)
        ),
        gaps=tuple(gaps),
    )


def apply_split(
    open_lots: Sequence[LotRow],
    *,
    ratio: str,
    qty_precision: int,
) -> SplitResult:
    """Rescale open lots for a share split. Total cost and open dates unchanged.

    ``ratio`` is a plain multiplier on quantity: ``"4"`` for a 4:1 split, ``"0.1"``
    for a 1:10 reverse split. Callers parse ``"4:1"`` into ``"4"`` — accepting
    both spellings here would make the direction of a reverse split ambiguous at
    exactly the point where getting it backwards is a factor-of-100 error.

    A split **rescales** lots; it never creates or closes them. Total cost is
    untouched (a split is not a taxable event) and ``open_date`` is preserved,
    because holding period must survive a split in every jurisdiction that has
    one — recreating lots at the split date would silently reset it.

    Rounding at the instrument's precision can leave a residual (three shares in
    a 3:2 split is 4.5, and a whole-share instrument cannot hold that). It is
    returned as ``residual_qty`` rather than absorbed, because brokers settle it
    as cash-in-lieu and a silently dropped fraction is a real position error.

    Rounding is DOWN, deliberately diverging from ``fmt_qty``'s half-up: 4.5
    shares must become 4 plus a residual, never 5. Half-up would invent half a
    share that no registrar issued, and the position would then disagree with
    the broker's — with nothing to indicate which one was wrong.
    """
    rate = parse(ratio, field="ratio")
    if rate <= 0:
        raise MoneyError(f"split ratio must be positive, got {ratio!r}")

    step = Decimal(1).scaleb(-qty_precision)
    rescaled: list[LotRow] = []
    exact_total = Decimal(0)
    actual_total = Decimal(0)
    for lot in open_lots:
        exact = parse(lot.qty_remaining) * rate
        exact_total += exact
        floored = exact.quantize(step, rounding=ROUND_DOWN)
        actual_total += floored
        rescaled.append(
            replace(lot, qty_remaining=fmt_qty(floored, precision=qty_precision))
        )

    return SplitResult(
        lots=tuple(rescaled),
        residual_qty=fmt_qty(exact_total - actual_total, precision=max(qty_precision, 8)),
    )


def pool_cost(open_lots: Sequence[LotRow], *, money_precision: int = 2) -> str | None:
    """Total cost of a set of lots, or ``None`` if any basis is unknown.

    The ``None`` is the point: an unrealised-P&L figure computed over a pool
    containing an unknown-basis lot is not a number, and the caller must report
    it as partial rather than quietly summing the rest.
    """
    total = Decimal(0)
    for lot in open_lots:
        if not lot.has_known_basis:
            return None
        total += parse(lot.cost_total or "0")
    return fmt(total, precision=money_precision)


def pool_quantity(open_lots: Sequence[LotRow], *, qty_precision: int) -> str:
    """Total open quantity. Always a number — quantity is never unknown."""
    total = Decimal(0)
    for lot in open_lots:
        total += parse(lot.qty_remaining)
    return fmt_qty(total, precision=qty_precision)
