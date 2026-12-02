"""Valuation — the keystone. What the portfolio is worth, and how sure we are.

Everything below this feeds it (positions from the ledger, cost basis from the lot
store, marks from the price store, rates from FX) and everything above it reads it
(performance, risk, income, the portfolio summary, the agent's mouth).

## The core idea: a number is never naked

The unit is not a number, it is a ``Valued`` — an amount together with the date it
is really as-of, how stale that is, what status it has, and which sources produced
it. Five aggregation rules follow, and they ARE the design:

1. **``as_of`` of a sum is the MINIMUM ``as_of`` of its inputs.** A total
   containing one nine-day-old price is a nine-day-old total. Taking the maximum
   (or stamping "now") is the most natural-looking way to lie about freshness.
2. **``status`` of a sum is the WORST status of its inputs.**
3. **An unpriced line is EXCLUDED from the sum and COUNTED**, never zero-filled.
   Zero-filling a missing price is arithmetically identical to asserting the
   holding is worthless — the most consequential fabrication available here, and
   completely invisible in the output.
4. **A sum with any excluded line is ``partial``**, carrying the count and the
   instruments concerned.
5. **Every number that reaches a user carries its own ``as_of``** — not a
   timestamp in the corner of the page.

## Why runs are persisted rather than recomputed

``investor_valuations`` + ``investor_valuation_lines`` exist so that:

* **Rule 20 becomes literally true.** ``SELECT SUM(...) WHERE valuation_id = ?``
  is a real SUM over a real filtered set, and the priced/unpriced counts are real
  ``COUNT(*)``s rather than lengths of something already sliced.
* **Every quoted number is traceable.** "Why does it say 2.4M?" resolves to one
  ``valuation_id``, every input line, every source and every date.
* **TWR gets its sub-period endpoints.** Time-weighted return needs a valuation at
  every external-flow date; those are runs, computed once.
* **Day-change can be honest.** Two runs whose input completeness is known can be
  differenced, and when yesterday's was partial and today's is not, the delta is
  meaningless and the code can SAY so — rather than reporting a fake jump on the
  day a missing price got backfilled.
* **The Swedish ISK ``kapitalunderlag``** is a sum of quarter-start valuations. The
  tax layer being a pure consumer of this table is independent evidence the
  abstraction sits at the right level.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final

from agntspace.infra.money import fmt, mul, parse, precision_for, sub
from agntspace.investor.lots import pool_cost
from agntspace.investor.pricing_policy import instrument_price_budget
from agntspace.investor.types import new_id


def _iso_days_between(older: str, newer: str) -> int | None:
    """Whole days between two ISO dates; None when either is unreadable."""
    from datetime import date as _date

    try:
        a = _date.fromisoformat(str(older)[:10])
        b = _date.fromisoformat(str(newer)[:10])
    except (TypeError, ValueError):
        return None
    return (b - a).days

if TYPE_CHECKING:
    from collections.abc import Sequence

    import aiosqlite

    from agntspace.infra.fx import FxStore
    from agntspace.investor.ledger import InvestorLedger
    from agntspace.investor.lot_store import LotStore
    from agntspace.investor.prices import PriceStore

log = logging.getLogger(__name__)

# Valuation status, worst-last. `no_fx` and `unpriced` both EXCLUDE a line from a
# base-currency total; `stale` does not (it is served, and says how old it is).
STATUS_PRICED: Final[str] = "priced"
STATUS_STALE: Final[str] = "stale"
STATUS_NO_FX: Final[str] = "no_fx"
STATUS_UNPRICED: Final[str] = "unpriced"

# arch:deterministic — severity ordering of valuation statuses, not user strategy
_SEVERITY: Final[dict[str, int]] = {
    STATUS_PRICED: 0,
    STATUS_STALE: 1,
    STATUS_NO_FX: 2,
    STATUS_UNPRICED: 3,
}
_EXCLUDED_STATUSES: Final[frozenset[str]] = frozenset({STATUS_NO_FX, STATUS_UNPRICED})


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


@dataclass(frozen=True, slots=True)
class Valued:
    """An amount that knows how much to trust itself.

    ``amount is None`` means NOT VALUED. It is never zero and never omitted: zero
    is a claim about worth, omission is a claim about existence, and both are
    wrong in a way that looks right.
    """

    amount: str | None
    currency: str
    as_of: str = ""
    status: str = STATUS_PRICED
    staleness_days: int = 0
    sources: tuple[str, ...] = ()

    @property
    def is_valued(self) -> bool:
        return self.amount is not None and self.status not in _EXCLUDED_STATUSES

    @property
    def severity(self) -> int:
        return _SEVERITY.get(self.status, _SEVERITY[STATUS_UNPRICED])


@dataclass(frozen=True, slots=True)
class Aggregate:
    """The result of summing ``Valued``s under the five rules."""

    total: Valued
    included_count: int
    excluded_count: int
    excluded_keys: tuple[str, ...] = ()

    @property
    def is_partial(self) -> bool:
        return self.excluded_count > 0


def aggregate(
    values: Sequence[Valued],
    *,
    currency: str,
    keys: Sequence[str] = (),
) -> Aggregate:
    """Sum ``Valued``s under the five rules. PURE — no I/O, no clock.

    ``keys`` labels the inputs (instrument ids, usually) so an excluded line can
    be NAMED rather than merely counted. "3 positions could not be priced" is a
    warning; "NVDA, ARM and SBB could not be priced" is actionable.

    An empty input is a valued zero, not ``None``: a portfolio with no positions is
    genuinely worth nothing, which is different from a portfolio we could not value.
    """
    labels = list(keys) + [""] * max(0, len(values) - len(keys))

    included: list[Valued] = []
    excluded_keys: list[str] = []
    for value, label in zip(values, labels, strict=False):
        if value.is_valued:
            included.append(value)
        else:
            excluded_keys.append(label or "?")

    if not included:
        # Nothing usable. If there was nothing at all, that is a real zero; if
        # everything was excluded, the total is genuinely unknown.
        if not values:
            return Aggregate(
                total=Valued(amount=fmt("0", precision=precision_for(currency)),
                             currency=currency, status=STATUS_PRICED),
                included_count=0,
                excluded_count=0,
            )
        return Aggregate(
            total=Valued(amount=None, currency=currency, status=STATUS_UNPRICED),
            included_count=0,
            excluded_count=len(excluded_keys),
            excluded_keys=tuple(excluded_keys),
        )

    precision = precision_for(currency)
    total = parse("0")
    for value in included:
        total += parse(value.amount or "0")

    # Rule 1: the OLDEST contributing as_of governs. Rule 2: the WORST status.
    dated = [v.as_of for v in included if v.as_of]
    worst = max(included, key=lambda v: v.severity)
    sources = tuple(sorted({s for v in included for s in v.sources}))

    # Excluded lines still degrade the STATUS of the total even though they are
    # not in the sum — a total missing a position is not a clean "priced" total.
    status = worst.status
    if excluded_keys and _SEVERITY[STATUS_UNPRICED] > _SEVERITY.get(status, 0):
        status = STATUS_UNPRICED

    return Aggregate(
        total=Valued(
            amount=fmt(total, precision=precision),
            currency=currency,
            as_of=min(dated) if dated else "",
            status=status,
            staleness_days=max((v.staleness_days for v in included), default=0),
            sources=sources,
        ),
        included_count=len(included),
        excluded_count=len(excluded_keys),
        excluded_keys=tuple(excluded_keys),
    )


@dataclass(frozen=True, slots=True)
class ValuationLine:
    """One (account, instrument) position, valued."""

    account_id: str
    instrument_id: str
    quantity: str
    currency: str = ""
    base_currency: str = ""
    price: str | None = None
    price_date: str = ""
    price_source: str = ""
    price_staleness_days: int = 0
    fx_rate: str | None = None
    fx_date: str = ""
    fx_source: str = ""
    value_local: str | None = None
    value_base: str | None = None
    cost_base: str | None = None
    unrealized_base: str | None = None
    basis_status: str = "known"
    status: str = STATUS_PRICED
    reason: str = ""

    def as_valued_base(self) -> Valued:
        return Valued(
            amount=self.value_base,
            currency=self.base_currency or self.currency,
            as_of=_older(self.price_date, self.fx_date),
            status=self.status,
            staleness_days=self.price_staleness_days,
            sources=tuple(s for s in (self.price_source, self.fx_source) if s),
        )


def _older(*dates: str) -> str:
    real = [d for d in dates if d]
    return min(real) if real else ""


@dataclass
class ValuationRun:
    valuation_id: str
    valuation_date: str
    base_currency: str
    lines: list[ValuationLine] = field(default_factory=list)
    total: Valued | None = None
    unrealized_total: Valued | None = None
    priced_count: int = 0
    stale_count: int = 0
    unpriced_count: int = 0
    excluded_instruments: tuple[str, ...] = ()
    unknown_basis_count: int = 0
    oldest_input_as_of: str = ""
    is_partial: bool = False
    run_at: str = ""

    @property
    def line_count(self) -> int:
        return len(self.lines)


class ValuationEngine:
    """Builds a valuation run from the ledger, prices, FX and lots."""

    def __init__(
        self,
        ledger: InvestorLedger,
        prices: PriceStore,
        *,
        fx: FxStore | None = None,
        lots: LotStore | None = None,
        price_staleness_days: int = 0,
        fx_staleness_days: int = 0,
    ) -> None:
        self._ledger = ledger
        self._prices = prices
        self._fx = fx
        self._lots = lots
        # Constructor args are the FALLBACK; the real budgets come from
        # portfolio-value/config/valuation.yaml via set_policy() (Rule 12 —
        # main.py adopts it once the SkillLoader exists, which is after this
        # store is built). Strict-by-default when no policy ever lands.
        self._price_budget = max(0, int(price_staleness_days))
        self._fx_budget = max(0, int(fx_staleness_days))
        self._policy: dict = {}

    def set_policy(self, policy: dict | None) -> None:
        """Adopt valuation.yaml. Its budgets win over the constructor args.

        Also enables the per-instrument usability budget: with a policy in
        place, an instrument's own recording cadence (or an explicit
        per-symbol override) can widen the window — a monthly hand-priced
        position stops being judged by a day-trader's clock and excluded
        from the total for ~25 days of every month.
        """
        self._policy = dict(policy or {})
        if "price_staleness_days" in self._policy:
            try:
                self._price_budget = max(
                    0, int(self._policy["price_staleness_days"])
                )
            except (TypeError, ValueError):
                pass
        if "fx_staleness_days" in self._policy:
            try:
                self._fx_budget = max(0, int(self._policy["fx_staleness_days"]))
            except (TypeError, ValueError):
                pass

    @property
    def declared_base_currency(self) -> str:
        """The base currency the user DECLARED in valuation.yaml, or "".

        This is the answer to the SEK/USD-account tie: every site that used
        to guess a base from account majority (and refuse on a tie) consults
        this first. Empty means the user has not declared one — the guessing
        fallbacks and the honest refusal both stay in place.
        """
        return str(self._policy.get("base_currency") or "").strip().upper()

    async def value(
        self,
        *,
        as_of: str,
        base_currency: str = "",
        account_id: str = "",
    ) -> ValuationRun:
        """Value every open position as of a date.

        ``base_currency`` empty means "value each line in its own currency and do
        not roll up" — the honest default when the user has not chosen a base, and
        the same posture finance takes by keeping currencies separate.
        """
        base = (base_currency or "").strip().upper()
        run = ValuationRun(
            valuation_id=new_id("val_"),
            valuation_date=as_of,
            base_currency=base,
            run_at=_now_iso(),
        )

        positions = await self._ledger.positions(account_id=account_id, as_of=as_of)
        for position in positions:
            run.lines.append(
                await self._value_position(position, as_of=as_of, base=base)
            )

        for line in run.lines:
            if line.status == STATUS_PRICED:
                run.priced_count += 1
            elif line.status == STATUS_STALE:
                run.stale_count += 1
            else:
                run.unpriced_count += 1
            if line.basis_status != "known":
                run.unknown_basis_count += 1

        rollup_ccy = base or _sole_currency(run.lines)
        if rollup_ccy:
            agg = aggregate(
                [line.as_valued_base() for line in run.lines],
                currency=rollup_ccy,
                keys=[line.instrument_id for line in run.lines],
            )
            run.total = agg.total
            run.is_partial = agg.is_partial
            run.excluded_instruments = agg.excluded_keys
            run.oldest_input_as_of = agg.total.as_of

            unrealised = [
                Valued(
                    amount=line.unrealized_base,
                    currency=rollup_ccy,
                    as_of=_older(line.price_date, line.fx_date),
                    status=(
                        line.status
                        if line.unrealized_base is not None
                        else STATUS_UNPRICED
                    ),
                    staleness_days=line.price_staleness_days,
                )
                for line in run.lines
            ]
            run.unrealized_total = aggregate(
                unrealised,
                currency=rollup_ccy,
                keys=[line.instrument_id for line in run.lines],
            ).total
        else:
            # Mixed currencies and no declared base: refuse to roll up rather than
            # invent an FX conversion the user never asked for.
            run.total = Valued(amount=None, currency="", status=STATUS_NO_FX)
            run.is_partial = True

        return run

    async def _value_position(self, position, *, as_of: str, base: str) -> ValuationLine:
        instrument = await self._ledger.get_instrument(position.instrument_id)
        local_ccy = (
            (instrument.currency if instrument else "") or position.currency or ""
        ).upper()
        base_ccy = base or local_ccy
        line_kw = {
            "account_id": position.account_id,
            "instrument_id": position.instrument_id,
            "quantity": position.quantity,
            "currency": local_ccy,
            "base_currency": base_ccy,
        }

        # Per-instrument usability budget: with a policy adopted, the
        # instrument's own recorded cadence (or a per-symbol override) can
        # widen the global window. The series read is one indexed query per
        # position on a domain-bounded book. No policy → the exact pre-2026-08-25
        # behavior: global budget, no series read.
        budget = self._price_budget
        series_dates: list[str] = []
        if self._policy:
            try:
                rows = await self._prices.series(
                    instrument_id=position.instrument_id, until=as_of,
                )
                series_dates = [str(r.get("price_date", "")) for r in rows]
                budget = instrument_price_budget(
                    global_budget=self._price_budget,
                    symbol=(getattr(instrument, "symbol", "") or "")
                    if instrument else "",
                    price_dates=series_dates,
                    policy=self._policy,
                )
            except Exception:  # noqa: BLE001 — fail STRICT, never crash a valuation
                budget = self._price_budget
                series_dates = []

        quote = await self._prices.try_get_price(
            instrument_id=position.instrument_id,
            as_of=as_of,
            max_staleness_days=budget,
        )
        if quote is None:
            # EXCLUDED and COUNTED. Never zero, never cost, never last-known.
            # When a series EXISTS, say what actually happened — "aged out of
            # the usability window" is a different problem from "never priced"
            # and every surface downstream (the gap detector included) keys
            # off this distinction (Rule 26: the reason is the explanation).
            reason = "no usable price at or before this date"
            newest = max((d for d in series_dates if d), default="")
            if newest:
                age = _iso_days_between(newest, as_of)
                if age is not None:
                    reason = (
                        f"newest price {newest} is {age} days old — outside "
                        f"the {budget}-day usability window"
                    )
            return ValuationLine(
                **line_kw,
                status=STATUS_UNPRICED,
                reason=reason,
            )

        money_precision = precision_for(local_ccy)
        value_local = mul(position.quantity, quote.value, precision=money_precision)
        status = STATUS_PRICED if quote.staleness_days == 0 else STATUS_STALE

        fx_rate: str | None = None
        fx_date = fx_source = ""
        if base_ccy and base_ccy != local_ccy:
            fx_quote = (
                await self._fx.try_get_rate(
                    base=local_ccy, quote=base_ccy, as_of=as_of,
                    max_staleness_days=self._fx_budget,
                )
                if self._fx is not None
                else None
            )
            if fx_quote is None:
                return ValuationLine(
                    **line_kw,
                    price=quote.value,
                    price_date=quote.price_date,
                    price_source=quote.source,
                    price_staleness_days=quote.staleness_days,
                    value_local=value_local,
                    status=STATUS_NO_FX,
                    reason=f"no {local_ccy}/{base_ccy} rate at or before this date",
                )
            fx_rate, fx_date, fx_source = (
                fx_quote.rate, fx_quote.rate_date, fx_quote.source
            )
            if fx_quote.staleness_days > 0:
                status = STATUS_STALE
            value_base = mul(
                value_local, fx_rate, precision=precision_for(base_ccy)
            )
        else:
            value_base = value_local

        cost_base, basis_status, unrealised = await self._cost_and_unrealised(
            position, value_base=value_base, base_ccy=base_ccy,
            fx_rate=fx_rate, local_ccy=local_ccy,
        )

        return ValuationLine(
            **line_kw,
            price=quote.value,
            price_date=quote.price_date,
            price_source=quote.source,
            price_staleness_days=quote.staleness_days,
            fx_rate=fx_rate,
            fx_date=fx_date,
            fx_source=fx_source,
            value_local=value_local,
            value_base=value_base,
            cost_base=cost_base,
            unrealized_base=unrealised,
            basis_status=basis_status,
            status=status,
        )

    async def _cost_and_unrealised(
        self, position, *, value_base: str, base_ccy: str, fx_rate: str | None,
        local_ccy: str,
    ) -> tuple[str | None, str, str | None]:
        """Cost basis and unrealised P&L, or ``None`` when the basis is unknown.

        An unknown-basis lot makes unrealised P&L unknowable for that position.
        Reporting the market value minus the KNOWN part of the cost would be a
        number, and it would be wrong, and nothing about it would look wrong.
        """
        if self._lots is None:
            return None, "unknown", None
        lots = await self._lots.list_open_lots(
            account_id=position.account_id, instrument_id=position.instrument_id
        )
        if not lots:
            return None, "unknown", None
        cost_local = pool_cost(
            [lot.to_lot_row() for lot in lots],
            money_precision=precision_for(local_ccy),
        )
        if cost_local is None:
            return None, "unknown", None

        cost_base = (
            cost_local
            if not fx_rate
            else mul(cost_local, fx_rate, precision=precision_for(base_ccy))
        )
        return (
            cost_base,
            "known",
            sub(value_base, cost_base, precision=precision_for(base_ccy)),
        )


def _sole_currency(lines: Sequence[ValuationLine]) -> str:
    """The one currency every line shares, or ``""`` when they differ."""
    seen = {line.currency for line in lines if line.currency}
    return next(iter(seen)) if len(seen) == 1 else ""


class ValuationStore:
    """Persisted runs — what makes Rule 20 literally true for portfolio totals."""

    _SCHEMA: Final[str] = """
        CREATE TABLE IF NOT EXISTS investor_valuations (
            valuation_id       TEXT PRIMARY KEY,
            valuation_date     TEXT NOT NULL,
            base_currency      TEXT NOT NULL DEFAULT '',
            account_id         TEXT NOT NULL DEFAULT '',
            run_at             TEXT NOT NULL DEFAULT '',
            line_count         INTEGER NOT NULL DEFAULT 0,
            priced_count       INTEGER NOT NULL DEFAULT 0,
            stale_count        INTEGER NOT NULL DEFAULT 0,
            unpriced_count     INTEGER NOT NULL DEFAULT 0,
            unknown_basis_count INTEGER NOT NULL DEFAULT 0,
            total_value_base   TEXT,
            unrealized_base    TEXT,
            oldest_input_as_of TEXT NOT NULL DEFAULT '',
            is_partial         INTEGER NOT NULL DEFAULT 0,
            status             TEXT NOT NULL DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_inv_valuation_date
            ON investor_valuations(valuation_date DESC);

        CREATE TABLE IF NOT EXISTS investor_valuation_lines (
            valuation_id         TEXT NOT NULL,
            account_id           TEXT NOT NULL,
            instrument_id        TEXT NOT NULL,
            quantity             TEXT NOT NULL DEFAULT '0',
            currency             TEXT NOT NULL DEFAULT '',
            base_currency        TEXT NOT NULL DEFAULT '',
            price                TEXT,
            price_date           TEXT NOT NULL DEFAULT '',
            price_source         TEXT NOT NULL DEFAULT '',
            price_staleness_days INTEGER NOT NULL DEFAULT 0,
            fx_rate              TEXT,
            fx_date              TEXT NOT NULL DEFAULT '',
            fx_source            TEXT NOT NULL DEFAULT '',
            value_local          TEXT,
            value_base           TEXT,
            cost_base            TEXT,
            unrealized_base      TEXT,
            basis_status         TEXT NOT NULL DEFAULT 'known',
            status               TEXT NOT NULL DEFAULT '',
            reason               TEXT NOT NULL DEFAULT '',
            PRIMARY KEY (valuation_id, account_id, instrument_id)
        );
        CREATE INDEX IF NOT EXISTS idx_inv_valline_run
            ON investor_valuation_lines(valuation_id);
    """

    _MIGRATIONS: Final[tuple[str, ...]] = ()

    def __init__(
        self,
        db: aiosqlite.Connection | None = None,
        *,
        db_read: aiosqlite.Connection | None = None,
    ) -> None:
        self._db = db
        self._db_read = db_read or db
        self._initialized = False
        self._lock = asyncio.Lock()
        self._mem_runs: dict[str, ValuationRun] = {}

    async def initialize(self) -> None:
        if self._initialized:
            return
        if self._db is not None:
            await self._db.executescript(self._SCHEMA)
            for stmt in self._MIGRATIONS:
                try:
                    await self._db.execute(stmt)
                except Exception:  # noqa: BLE001 — already applied
                    log.debug("valuation migration no-op: %s", stmt, exc_info=True)
            await self._db.commit()
        self._initialized = True

    async def save(self, run: ValuationRun, *, account_id: str = "") -> str:
        await self.initialize()
        if self._db is None:
            self._mem_runs[run.valuation_id] = run
            return run.valuation_id
        async with self._lock:
            await self._db.execute(
                """
                INSERT OR REPLACE INTO investor_valuations (
                    valuation_id, valuation_date, base_currency, account_id, run_at,
                    line_count, priced_count, stale_count, unpriced_count,
                    unknown_basis_count, total_value_base, unrealized_base,
                    oldest_input_as_of, is_partial, status
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    run.valuation_id, run.valuation_date, run.base_currency,
                    account_id, run.run_at, run.line_count, run.priced_count,
                    run.stale_count, run.unpriced_count, run.unknown_basis_count,
                    run.total.amount if run.total else None,
                    run.unrealized_total.amount if run.unrealized_total else None,
                    run.oldest_input_as_of, 1 if run.is_partial else 0,
                    run.total.status if run.total else "",
                ),
            )
            await self._db.executemany(
                """
                INSERT OR REPLACE INTO investor_valuation_lines (
                    valuation_id, account_id, instrument_id, quantity, currency,
                    base_currency, price, price_date, price_source,
                    price_staleness_days, fx_rate, fx_date, fx_source, value_local,
                    value_base, cost_base, unrealized_base, basis_status, status, reason
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                [
                    (
                        run.valuation_id, ln.account_id, ln.instrument_id, ln.quantity,
                        ln.currency, ln.base_currency, ln.price, ln.price_date,
                        ln.price_source, ln.price_staleness_days, ln.fx_rate,
                        ln.fx_date, ln.fx_source, ln.value_local, ln.value_base,
                        ln.cost_base, ln.unrealized_base, ln.basis_status, ln.status,
                        ln.reason,
                    )
                    for ln in run.lines
                ],
            )
            await self._db.commit()
        return run.valuation_id

    async def total_from_lines(self, valuation_id: str) -> dict:
        """Re-derive the headline from the stored LINES, with real aggregates.

        This is the Rule-20 payoff: the total a user sees can be recomputed by a
        ``SUM`` over the same rows that produced it, and the priced/unpriced
        counts are genuine ``COUNT(*)``s rather than the length of a list that was
        already truncated somewhere upstream.
        """
        await self.initialize()
        if self._db is None:
            run = self._mem_runs.get(valuation_id)
            if run is None:
                return {"total": None, "included": 0, "excluded": 0}
            included = [ln for ln in run.lines if ln.value_base is not None]
            total = parse("0")
            for ln in included:
                total += parse(ln.value_base or "0")
            return {
                "total": fmt(
                    total, precision=precision_for(run.base_currency or "SEK")
                ),
                "included": len(included),
                "excluded": len(run.lines) - len(included),
            }
        async with self._db_read.execute(  # type: ignore[union-attr]
            """
            SELECT COUNT(*) AS n,
                   SUM(CASE WHEN value_base IS NULL THEN 1 ELSE 0 END) AS missing,
                   GROUP_CONCAT(value_base, '|') AS values_concat,
                   MAX(base_currency) AS ccy
            FROM investor_valuation_lines WHERE valuation_id = ?
            """,
            (valuation_id,),
        ) as cur:
            row = await cur.fetchone()
        if row is None or not row["n"]:
            return {"total": None, "included": 0, "excluded": 0}
        # Summed in Decimal, not SQL SUM(): the column holds decimal STRINGS and
        # SUM() would coerce to float, reintroducing the loss they exist to avoid.
        total = parse("0")
        included = 0
        for part in (row["values_concat"] or "").split("|"):
            if part:
                total += parse(part)
                included += 1
        return {
            "total": fmt(total, precision=precision_for(row["ccy"] or "SEK")),
            "included": included,
            "excluded": int(row["missing"] or 0),
        }

    async def history(
        self, *, account_id: str = "", since: str = "", until: str = ""
    ) -> list[tuple[str, float | None]]:
        """Dated portfolio values, oldest first — the TWR chain's endpoints.

        Returns ``(valuation_date, total_or_None)``. **A run that could not be
        valued yields ``None``, and that ``None`` is the point**: it propagates
        into an unvaluable sub-period so ``twr()`` BREAKS ITS CHAIN there and
        reports the gap. Dropping those rows instead would silently shorten the
        series and produce a return that looks complete and is not — the one
        failure in this module that nothing downstream can detect.

        One row per date (the newest run for that date wins), because two runs
        on one day are a re-valuation, not two periods.

        # arch:bounded-by-domain — the full history IS the series; a paged TWR
        # is a different number, not a truncated one.
        """
        await self.initialize()
        if self._db is None:
            runs = [
                r
                for r in self._mem_runs.values()
                if (not account_id or r.account_id == account_id)
                and (not since or r.valuation_date >= since)
                and (not until or r.valuation_date <= until)
            ]
            by_date: dict[str, ValuationRun] = {}
            for run in sorted(runs, key=lambda r: (r.valuation_date, r.run_at)):
                by_date[run.valuation_date] = run
            return [
                (
                    date,
                    float(run.total.amount)
                    if run.total is not None and run.total.amount
                    else None,
                )
                for date, run in sorted(by_date.items())
            ]

        clauses, params = [], []
        if account_id:
            clauses.append("account_id = ?")
            params.append(account_id)
        if since:
            clauses.append("valuation_date >= ?")
            params.append(since)
        if until:
            clauses.append("valuation_date <= ?")
            params.append(until)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        async with self._db_read.execute(  # type: ignore[union-attr]
            f"SELECT valuation_date, total_value_base, run_at "
            f"FROM investor_valuations {where} ORDER BY valuation_date, run_at",
            tuple(params),
        ) as cur:
            rows = await cur.fetchall()
        by_day: dict[str, float | None] = {}
        for row in rows:
            raw = row["total_value_base"]
            try:
                by_day[row["valuation_date"]] = float(raw) if raw else None
            except (TypeError, ValueError):
                by_day[row["valuation_date"]] = None
        return sorted(by_day.items())

    async def latest(self, *, on_or_before: str = "") -> ValuationRun | None:
        await self.initialize()
        if self._db is None:
            runs = [
                r
                for r in self._mem_runs.values()
                if not on_or_before or r.valuation_date <= on_or_before
            ]
            return (
                max(runs, key=lambda r: (r.valuation_date, r.run_at)) if runs else None
            )
        where = "WHERE valuation_date <= ?" if on_or_before else ""
        params = (on_or_before,) if on_or_before else ()
        async with self._db_read.execute(  # type: ignore[union-attr]
            f"SELECT valuation_id FROM investor_valuations {where} "
            "ORDER BY valuation_date DESC, run_at DESC LIMIT 1",
            params,
        ) as cur:
            row = await cur.fetchone()
        return await self.get(row["valuation_id"]) if row else None

    async def get(self, valuation_id: str) -> ValuationRun | None:
        await self.initialize()
        if self._db is None:
            return self._mem_runs.get(valuation_id)
        async with self._db_read.execute(  # type: ignore[union-attr]
            "SELECT * FROM investor_valuations WHERE valuation_id = ?", (valuation_id,)
        ) as cur:
            head = await cur.fetchone()
        if head is None:
            return None
        async with self._db_read.execute(  # type: ignore[union-attr]
            "SELECT * FROM investor_valuation_lines WHERE valuation_id = ? "
            "ORDER BY account_id, instrument_id",
            (valuation_id,),
        ) as cur:
            rows = await cur.fetchall()
        run = ValuationRun(
            valuation_id=head["valuation_id"],
            valuation_date=head["valuation_date"],
            base_currency=head["base_currency"],
            run_at=head["run_at"],
            priced_count=int(head["priced_count"] or 0),
            stale_count=int(head["stale_count"] or 0),
            unpriced_count=int(head["unpriced_count"] or 0),
            unknown_basis_count=int(head["unknown_basis_count"] or 0),
            oldest_input_as_of=head["oldest_input_as_of"] or "",
            is_partial=bool(head["is_partial"]),
        )
        run.total = Valued(
            amount=head["total_value_base"],
            currency=head["base_currency"],
            as_of=head["oldest_input_as_of"] or "",
            status=head["status"] or STATUS_PRICED,
        )
        run.lines = [
            ValuationLine(
                account_id=r["account_id"], instrument_id=r["instrument_id"],
                quantity=r["quantity"], currency=r["currency"],
                base_currency=r["base_currency"], price=r["price"],
                price_date=r["price_date"], price_source=r["price_source"],
                price_staleness_days=int(r["price_staleness_days"] or 0),
                fx_rate=r["fx_rate"], fx_date=r["fx_date"], fx_source=r["fx_source"],
                value_local=r["value_local"], value_base=r["value_base"],
                cost_base=r["cost_base"], unrealized_base=r["unrealized_base"],
                basis_status=r["basis_status"], status=r["status"], reason=r["reason"],
            )
            for r in rows
        ]
        return run
