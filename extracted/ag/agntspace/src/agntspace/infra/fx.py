"""Foreign-exchange rate store and conversion — the primitive finance never had.

Today the finance subsystem keeps currencies strictly separate: ``build_spend_summary``
returns ``spend: [{currency, total, txn_count}, ...]`` per currency and
``FinanceLedger`` skips a cross-currency budget consumption "rather than fabricate
FX". That is the correct default and this module does not change it. Investor is
simply the first caller that genuinely must ask — a portfolio holding USD equities
and reporting in SEK cannot avoid a conversion — and when it asks, the answer
always carries the rate, the date the rate is FOR, and where it came from.

**The design is what it refuses.** Every step of the resolution ladder can decline,
and the end of the ladder raises ``FxRateUnavailable`` rather than returning a
number. Specifically, it will never:

* **Use a rate from AFTER the valuation date.** Tomorrow's rate to value today is
  lookahead bias. It makes historical valuations and any future backtest wrong in a
  way that is invisible — the number looks completely ordinary. Every query is
  ``rate_date <= as_of``.
* **Carry a last-known rate forever.** Staleness is budgeted (``max_staleness_days``,
  default **0**) and whatever is served carries its true age. A dashboard may accept
  three days because weekends exist; a tax report accepts zero because the regime
  prescribes an exact date's rate. That is a per-surface policy, not a global one.
* **Interpolate.** There is no rate "between" two published rates. A gap is a gap.
* **Compound two stale legs into a fresh-looking rate.** Triangulation through a
  pivot requires BOTH legs inside the same staleness budget, and the resulting quote
  reports the WORSE of the two ages and names the pivot in ``via``.
* **Fall back to 1.0.** The identity rate applies only when the two codes are equal.

Direction convention, stated once because getting it backwards is silent: a row
``(base, quote, rate)`` means **1 unit of `base` = `rate` units of `quote`**. So
``USD/SEK = 10.62`` means one dollar buys 10.62 kronor, and converting a USD amount
to SEK multiplies.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Final

from agntspace.infra.asof import pick_as_of
from agntspace.infra.money import (
    Money,
    MoneyError,
    div,
    fmt,
    mul,
    parse,
    precision_for,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    import aiosqlite

log = logging.getLogger(__name__)

# FX rates carry more places than money. 8 dp is the practical ceiling: it holds
# JPY/USD-scale rates (~0.0064) and inverted small-unit pairs without the
# round-trip error that shows up at 6.
RATE_PRECISION: Final[int] = 8

# Pivot currencies for triangulation, most-liquid first. These are the two
# currencies essentially every published FX series quotes against, so a pair with
# no direct row usually resolves through one of them.
# arch:deterministic — FX market structure, not a user preference
_DEFAULT_PIVOTS: Final[tuple[str, ...]] = ("EUR", "USD")


def _norm_ccy(code: str) -> str:
    return (code or "").strip().upper()


def _as_date(value: str, *, field: str) -> date:
    """Coerce an ISO date or timestamp to a ``date``. Raises on anything else."""
    text = (value or "").strip()
    if not text:
        raise MoneyError(f"{field} is required (ISO YYYY-MM-DD)")
    try:
        return date.fromisoformat(text[:10])
    except ValueError as exc:
        raise MoneyError(f"{field} is not an ISO date: {value!r}") from exc


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


@dataclass(frozen=True, slots=True)
class FxQuote:
    """A rate together with everything needed to defend the number it produced.

    ``rate_date`` is the date the rate is FOR; ``as_of`` is when the source
    published or we retrieved it. They are different, and conflating them is the
    canonical FX provenance bug: a rate fetched on Saturday IS Friday's rate, and
    stamping it "now" claims a freshness that does not exist.
    """

    rate: str
    base: str
    quote: str
    rate_date: str
    as_of: str
    source: str
    staleness_days: int
    inverted: bool = False
    via: str = ""

    @property
    def is_identity(self) -> bool:
        return self.source == "identity"

    def describe(self) -> str:
        """One sentence naming the rate, its date and its age.

        This is the string the UI puts under a converted total and the agent says
        out loud. Precomputing it here means the agent quotes it rather than
        composing its own description of freshness (Rule 25's shared-path rule
        applied to prose).
        """
        if self.is_identity:
            return f"no conversion needed ({self.base})"
        age = (
            "same day"
            if self.staleness_days == 0
            else f"{self.staleness_days} day{'s' if self.staleness_days != 1 else ''} old"
        )
        route = f" via {self.via}" if self.via else ""
        inv = " (inverted)" if self.inverted else ""
        return (
            f"1 {self.base} = {self.rate} {self.quote}{route}{inv}, "
            f"{self.source} rate for {self.rate_date} ({age})"
        )


class FxRateUnavailable(Exception):
    """No rate could be resolved without guessing.

    Raised rather than swallowed, and never substituted with a number. ``tried``
    lists each rung of the ladder that was attempted and why it declined, which is
    exactly the material a Rule 26 failure card needs to explain itself.
    """

    def __init__(
        self, base: str, quote: str, as_of: str, tried: Sequence[str] = ()
    ) -> None:
        self.base = base
        self.quote = quote
        self.as_of = as_of
        self.tried = tuple(tried)
        detail = ("; ".join(self.tried)) or "no candidates"
        super().__init__(
            f"no usable FX rate for {base}/{quote} as of {as_of} — {detail}"
        )


class FxStore:
    """Rate storage + the resolution ladder.

    Storage-agnostic by construction: the connection is injected, so wiring this
    against a different DB file later is a constructor argument rather than a
    rewrite. ``db=None`` selects the in-memory fallback, mirroring
    ``FinanceLedger(db=None)`` — the same shape tests already use.
    """

    _SCHEMA: Final[str] = """
        CREATE TABLE IF NOT EXISTS investor_fx_rates (
            base_ccy    TEXT NOT NULL,
            quote_ccy   TEXT NOT NULL,
            rate_date   TEXT NOT NULL,
            rate        TEXT NOT NULL,
            source      TEXT NOT NULL,
            as_of       TEXT NOT NULL DEFAULT '',
            created_at  TEXT NOT NULL DEFAULT '',
            PRIMARY KEY (base_ccy, quote_ccy, rate_date, source)
        );
        CREATE INDEX IF NOT EXISTS idx_inv_fx_pair_date
            ON investor_fx_rates(base_ccy, quote_ccy, rate_date DESC);
    """

    # Append-only. Never edit _SCHEMA for an existing column — add an idempotent
    # ALTER here, applied in its own try/except (the finance/ledger.py pattern).
    _MIGRATIONS: Final[tuple[str, ...]] = ()

    def __init__(
        self,
        db: aiosqlite.Connection | None = None,
        *,
        db_read: aiosqlite.Connection | None = None,
        max_staleness_days: int = 0,
        pivots: Sequence[str] = _DEFAULT_PIVOTS,
        source_priority: Sequence[str] = (),
    ) -> None:
        self._db = db
        self._db_read = db_read or db
        self._max_staleness_days = max(0, int(max_staleness_days))
        self._pivots = tuple(_norm_ccy(p) for p in pivots if _norm_ccy(p))
        # Ties between two sources holding the same date are broken by this order
        # first, then alphabetically — so the resolution is deterministic and a
        # second provider cannot silently start winning after a config reload.
        self._source_priority = tuple(s.strip() for s in source_priority if s.strip())
        self._mem: list[dict] = []
        self._lock = asyncio.Lock()

    # ── lifecycle ────────────────────────────────────────────────────────

    async def initialize(self) -> None:
        if self._db is None:
            return
        await self._db.executescript(self._SCHEMA)
        for stmt in self._MIGRATIONS:
            try:
                await self._db.execute(stmt)
            except Exception:  # noqa: BLE001 — column/index already exists
                log.debug("investor_fx_rates migration no-op: %s", stmt, exc_info=True)
        await self._db.commit()

    # ── writes ───────────────────────────────────────────────────────────

    async def put_rate(
        self,
        *,
        base: str,
        quote: str,
        rate_date: str,
        rate: str,
        source: str,
        as_of: str = "",
    ) -> None:
        """Record one rate. Idempotent on (base, quote, rate_date, source).

        ``source`` is part of the key on purpose: two providers may publish
        different rates for the same date and the honest storage keeps both rather
        than letting whichever wrote last win invisibly. Resolution picks between
        them by declared priority.

        A non-positive rate is refused — it is always a parse or direction bug at
        the caller, and storing it would produce a negative or zero portfolio value
        downstream with no other symptom.
        """
        b, q = _norm_ccy(base), _norm_ccy(quote)
        if not b or not q:
            raise MoneyError("FX rate requires both base and quote currency codes")
        if b == q:
            raise MoneyError(
                f"refusing to store an identity rate for {b}/{q} — identity is "
                "resolved without a lookup and a stored row could contradict it"
            )
        rate_str = fmt(rate, precision=RATE_PRECISION)
        if parse(rate_str) <= 0:
            raise MoneyError(f"FX rate must be positive, got {rate!r} for {b}/{q}")
        day = _as_date(rate_date, field="rate_date").isoformat()
        src = (source or "").strip() or "unknown"
        stamp = (as_of or "").strip() or day
        now = _now_iso()

        if self._db is None:
            async with self._lock:
                for row in self._mem:
                    if (
                        row["base_ccy"] == b
                        and row["quote_ccy"] == q
                        and row["rate_date"] == day
                        and row["source"] == src
                    ):
                        row.update(rate=rate_str, as_of=stamp)
                        return
                self._mem.append(
                    {
                        "base_ccy": b,
                        "quote_ccy": q,
                        "rate_date": day,
                        "rate": rate_str,
                        "source": src,
                        "as_of": stamp,
                        "created_at": now,
                    }
                )
            return

        async with self._lock:
            await self._db.execute(
                """
                INSERT INTO investor_fx_rates
                    (base_ccy, quote_ccy, rate_date, rate, source, as_of, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(base_ccy, quote_ccy, rate_date, source)
                DO UPDATE SET rate = excluded.rate, as_of = excluded.as_of
                """,
                (b, q, day, rate_str, src, stamp, now),
            )
            await self._db.commit()

    async def put_rates(self, rows: Iterable[dict]) -> int:
        """Bulk ``put_rate``. Returns the count actually written.

        Rows that fail validation are skipped and logged, not silently dropped and
        not fatal — a provider batch with one malformed row should still land the
        other 199, and the count returned is the TRUE number written so a caller
        cannot mistake a partial batch for a complete one (Rule 20).
        """
        written = 0
        for row in rows:
            try:
                await self.put_rate(
                    base=row["base"],
                    quote=row["quote"],
                    rate_date=row["rate_date"],
                    rate=row["rate"],
                    source=row.get("source", ""),
                    as_of=row.get("as_of", ""),
                )
                written += 1
            except (MoneyError, KeyError) as exc:
                log.warning("skipping unusable FX row %r: %s", row, exc)
        return written

    # ── candidate lookup ─────────────────────────────────────────────────

    async def _candidates(self, base: str, quote: str, on: date) -> list[dict]:
        """Rows for this exact ordered pair with ``rate_date <= on``.

        The SQL ``<=`` is a cheap pre-filter; the authoritative no-lookahead guard
        is in ``infra.asof.pick_as_of``, which every store shares so the rule
        cannot have two implementations that drift apart.
        """
        day = on.isoformat()
        if self._db is None:
            return [
                dict(r)
                for r in self._mem
                if r["base_ccy"] == base
                and r["quote_ccy"] == quote
                and r["rate_date"] <= day
            ]
        if self._db_read is None:  # pragma: no cover — defensive
            return []
        async with self._db_read.execute(
            """
            SELECT base_ccy, quote_ccy, rate_date, rate, source, as_of
            FROM investor_fx_rates
            WHERE base_ccy = ? AND quote_ccy = ? AND rate_date <= ?
            ORDER BY rate_date DESC
            LIMIT 32
            """,
            (base, quote, day),
        ) as cur:
            return [dict(r) for r in await cur.fetchall()]

    async def _best_for_pair(
        self, base: str, quote: str, on: date, budget: int
    ) -> tuple[dict, int, bool] | None:
        """Freshest usable row for ``base/quote``, direct or inverted.

        Returns ``(row, staleness_days, inverted)`` or ``None``.

        Chosen by AGE first, not by direction: an exact-date inverse is better data
        than a three-day-old direct rate, and preferring direction would silently
        serve the staler number. Direction only breaks a tie, because using a row
        as-published avoids one division's worth of rounding.

        Ordering, the staleness budget and the no-lookahead refusal all come from
        ``infra.asof.pick_as_of`` — shared with the price store so the two cannot
        disagree about what "as of" means.
        """
        day = on.isoformat()
        best: tuple[dict, int, bool] | None = None
        best_key: tuple[int, int] | None = None
        for rows, inverted in (
            (await self._candidates(base, quote, on), False),
            (await self._candidates(quote, base, on), True),
        ):
            pick = pick_as_of(
                rows,
                as_of=day,
                max_staleness_days=budget,
                date_of=lambda r: r["rate_date"],
                source_of=lambda r: r["source"],
                source_priority=self._source_priority,
            )
            if pick is None:
                continue
            key = (pick.staleness_days, 1 if inverted else 0)
            if best_key is None or key < best_key:
                best, best_key = (pick.row, pick.staleness_days, inverted), key
        return best

    # ── resolution ───────────────────────────────────────────────────────

    async def get_rate(
        self,
        *,
        base: str,
        quote: str,
        as_of: str,
        max_staleness_days: int | None = None,
    ) -> FxQuote:
        """Resolve a rate, or raise ``FxRateUnavailable``.

        The ladder, in quality order:

        1. **Identity** — same code, rate ``"1"``, no lookup.
        2. **Direct or inverted**, freshest first, inside the staleness budget.
        3. **Triangulated** through a pivot, requiring BOTH legs inside the same
           budget and reporting the worse of the two ages.
        4. **Refuse.**
        """
        b, q = _norm_ccy(base), _norm_ccy(quote)
        if not b or not q:
            raise MoneyError("get_rate requires both base and quote currency codes")
        on = _as_date(as_of, field="as_of")
        budget = (
            self._max_staleness_days
            if max_staleness_days is None
            else max(0, int(max_staleness_days))
        )
        day = on.isoformat()
        tried: list[str] = []

        if b == q:
            return FxQuote(
                rate="1",
                base=b,
                quote=q,
                rate_date=day,
                as_of=day,
                source="identity",
                staleness_days=0,
            )

        hit = await self._best_for_pair(b, q, on, budget)
        if hit is not None:
            row, age, inverted = hit
            rate = (
                div("1", row["rate"], precision=RATE_PRECISION)
                if inverted
                else fmt(row["rate"], precision=RATE_PRECISION)
            )
            return FxQuote(
                rate=rate,
                base=b,
                quote=q,
                rate_date=row["rate_date"],
                as_of=row.get("as_of") or row["rate_date"],
                source=row["source"],
                staleness_days=age,
                inverted=inverted,
            )
        tried.append(f"no direct or inverted {b}/{q} row within {budget}d of {day}")

        for pivot in self._pivots:
            if pivot in (b, q):
                continue
            leg1 = await self._best_for_pair(b, pivot, on, budget)
            leg2 = await self._best_for_pair(pivot, q, on, budget)
            if leg1 is None or leg2 is None:
                tried.append(f"via {pivot}: missing {'first' if leg1 is None else 'second'} leg")
                continue
            r1 = self._leg_rate(leg1)
            r2 = self._leg_rate(leg2)
            row1, age1, _ = leg1
            row2, age2, _ = leg2
            # The compound rate is only as fresh as its stalest input, and saying
            # otherwise is how two 5-day-old legs become a "current" rate.
            age = max(age1, age2)
            older = row1 if age1 >= age2 else row2
            sources = sorted({row1["source"], row2["source"]})
            return FxQuote(
                rate=mul(r1, r2, precision=RATE_PRECISION),
                base=b,
                quote=q,
                rate_date=older["rate_date"],
                as_of=older.get("as_of") or older["rate_date"],
                source="+".join(sources),
                staleness_days=age,
                inverted=False,
                via=pivot,
            )

        raise FxRateUnavailable(b, q, day, tried)

    @staticmethod
    def _leg_rate(leg: tuple[dict, int, bool]) -> str:
        row, _, inverted = leg
        return (
            div("1", row["rate"], precision=RATE_PRECISION)
            if inverted
            else fmt(row["rate"], precision=RATE_PRECISION)
        )

    async def try_get_rate(
        self,
        *,
        base: str,
        quote: str,
        as_of: str,
        max_staleness_days: int | None = None,
    ) -> FxQuote | None:
        """``get_rate`` returning ``None`` instead of raising.

        For callers that must degrade visibly — a valuation line that becomes
        ``status="no_fx"`` and is EXCLUDED from the total rather than aborting the
        whole run. The ``None`` must reach the output as a gap; it must never be
        coerced to a rate of 1.
        """
        try:
            return await self.get_rate(
                base=base, quote=quote, as_of=as_of,
                max_staleness_days=max_staleness_days,
            )
        except (FxRateUnavailable, MoneyError):
            return None

    # ── conversion ───────────────────────────────────────────────────────

    async def convert(
        self,
        amount: Money,
        to_ccy: str,
        *,
        as_of: str,
        max_staleness_days: int | None = None,
    ) -> tuple[Money, FxQuote]:
        """Convert, returning the result AND the quote that produced it.

        The quote is not optional and not a debug aid: it is the only thing that
        makes the converted number defensible, and returning it as a tuple means a
        caller cannot obtain the number without also holding its provenance.
        """
        target = _norm_ccy(to_ccy)
        quote = await self.get_rate(
            base=amount.currency,
            quote=target,
            as_of=as_of,
            max_staleness_days=max_staleness_days,
        )
        converted = mul(amount.amount, quote.rate, precision=precision_for(target))
        return Money(amount=converted, currency=target), quote

    async def try_convert(
        self,
        amount: Money,
        to_ccy: str,
        *,
        as_of: str,
        max_staleness_days: int | None = None,
    ) -> tuple[Money, FxQuote] | None:
        """``convert`` returning ``None`` when no rate is available."""
        try:
            return await self.convert(
                amount, to_ccy, as_of=as_of, max_staleness_days=max_staleness_days
            )
        except (FxRateUnavailable, MoneyError):
            return None

    # ── coverage (Rule 20: real MIN/MAX/COUNT, never len() of a page) ─────

    async def coverage(self, *, base: str = "", quote: str = "") -> dict:
        """True extent of the rate history, optionally for one pair.

        Computed DB-side so it is limit-independent — the same reason
        ``FinanceLedger.coverage`` exists. A caller must never derive coverage by
        counting rows it happened to fetch.
        """
        b, q = _norm_ccy(base), _norm_ccy(quote)
        if self._db is None:
            rows = [
                r
                for r in self._mem
                if (not b or r["base_ccy"] == b) and (not q or r["quote_ccy"] == q)
            ]
            dates = sorted(r["rate_date"] for r in rows)
            return {
                "oldest": dates[0] if dates else "",
                "newest": dates[-1] if dates else "",
                "count": len(rows),
                "pair_count": len({(r["base_ccy"], r["quote_ccy"]) for r in rows}),
            }

        where, params = [], []
        if b:
            where.append("base_ccy = ?")
            params.append(b)
        if q:
            where.append("quote_ccy = ?")
            params.append(q)
        clause = f"WHERE {' AND '.join(where)}" if where else ""
        async with self._db_read.execute(  # type: ignore[union-attr]
            f"""
            SELECT MIN(rate_date) AS oldest, MAX(rate_date) AS newest,
                   COUNT(*) AS n,
                   COUNT(DISTINCT base_ccy || '/' || quote_ccy) AS pairs
            FROM investor_fx_rates {clause}
            """,
            params,
        ) as cur:
            row = await cur.fetchone()
        return {
            "oldest": (row["oldest"] if row else "") or "",
            "newest": (row["newest"] if row else "") or "",
            "count": (row["n"] if row else 0) or 0,
            "pair_count": (row["pairs"] if row else 0) or 0,
        }

    async def list_pairs(self) -> list[dict]:
        """Every stored pair with its own coverage window. Bounded by domain.

        A vault tracks a handful of currencies, so the row count is bounded by the
        currencies the user actually holds and this is never paginated.
        """
        if self._db is None:
            seen: dict[tuple[str, str], list[str]] = {}
            for r in self._mem:
                seen.setdefault((r["base_ccy"], r["quote_ccy"]), []).append(
                    r["rate_date"]
                )
            return [
                {
                    "base": b,
                    "quote": q,
                    "oldest": min(days),
                    "newest": max(days),
                    "count": len(days),
                }
                for (b, q), days in sorted(seen.items())
            ]
        async with self._db_read.execute(  # type: ignore[union-attr]
            """
            SELECT base_ccy, quote_ccy,
                   MIN(rate_date) AS oldest, MAX(rate_date) AS newest,
                   COUNT(*) AS n
            FROM investor_fx_rates
            GROUP BY base_ccy, quote_ccy
            ORDER BY base_ccy, quote_ccy
            """
        ) as cur:
            rows = await cur.fetchall()
        return [
            {
                "base": r["base_ccy"],
                "quote": r["quote_ccy"],
                "oldest": r["oldest"],
                "newest": r["newest"],
                "count": r["n"],
            }
            for r in rows
        ]


