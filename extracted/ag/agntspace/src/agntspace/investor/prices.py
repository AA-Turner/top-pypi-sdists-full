"""Instrument price store — the marks a valuation is built from.

Mirrors ``infra/fx.py`` in posture and shares its point-in-time ladder via
``infra/asof.py``: newest row at or before the valuation date, within an explicit
staleness budget, or **nothing**. It never forward-fills, never interpolates,
never carries a last-known price indefinitely, and never uses a price dated after
the date being valued.

In Phase 1 every row here is a **manual mark** — a price the user (or the agent,
on their instruction) entered, with a date and a source. That is deliberate.
Building the honesty layer while the only input is a hand-typed number is far
easier than retrofitting it onto a live feed, and it means the valuation engine
is already correct on the day a provider is connected: a fetched close is just
another row with a different ``source``.

The one thing this store must never do is answer "what is it worth?" with a
number it cannot date. A missing price is MISSING — the valuation excludes that
position and counts it, rather than pricing it at zero (which asserts the holding
is worthless) or at cost (which asserts it has not moved). Both look like
ordinary numbers and both are fabrications.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final

from agntspace.infra.asof import pick_as_of, to_date
from agntspace.infra.money import MoneyError, fmt, parse

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    import aiosqlite

log = logging.getLogger(__name__)

# Prices carry more places than money: a penny stock quotes at 0.0034 and an FX-
# denominated ETF at 412.5678. The instrument's own price_precision governs
# DISPLAY; storage keeps what it was given.
PRICE_PRECISION: Final[int] = 8

# What kind of observation a row is. Not a user preference — these describe how
# the number came to exist, and the valuation engine treats them identically.
# arch:deterministic — observation provenance, not configurable strategy
PRICE_KINDS: Final[frozenset[str]] = frozenset(
    {"manual", "close", "intraday", "nav", "estimate"}
)


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


@dataclass(frozen=True, slots=True)
class PriceQuote:
    """A price together with everything needed to defend a value built on it."""

    value: str
    currency: str
    instrument_id: str
    price_date: str
    as_of: str
    source: str
    kind: str
    staleness_days: int

    def describe(self) -> str:
        """The sentence a UI puts under a valuation and the agent says out loud."""
        age = (
            "same day"
            if self.staleness_days == 0
            else f"{self.staleness_days} day{'s' if self.staleness_days != 1 else ''} old"
        )
        return (
            f"{self.value} {self.currency}, {self.kind} from {self.source} "
            f"for {self.price_date} ({age})"
        )


class PriceUnavailable(Exception):
    """No usable price. Raised, never substituted with a number.

    ``tried`` carries what was attempted so a Rule 26 failure card can explain
    itself rather than showing a bare dash.
    """

    def __init__(self, instrument_id: str, as_of: str, tried: Sequence[str] = ()) -> None:
        self.instrument_id = instrument_id
        self.as_of = as_of
        self.tried = tuple(tried)
        detail = "; ".join(self.tried) or "no rows at or before that date"
        super().__init__(f"no usable price for {instrument_id} as of {as_of} — {detail}")


class PriceStore:
    _SCHEMA: Final[str] = """
        CREATE TABLE IF NOT EXISTS investor_prices (
            instrument_id TEXT NOT NULL,
            price_date    TEXT NOT NULL,
            source        TEXT NOT NULL,
            close         TEXT NOT NULL,
            currency      TEXT NOT NULL DEFAULT '',
            kind          TEXT NOT NULL DEFAULT 'manual',
            as_of         TEXT NOT NULL DEFAULT '',
            note          TEXT NOT NULL DEFAULT '',
            created_at    TEXT NOT NULL DEFAULT '',
            PRIMARY KEY (instrument_id, price_date, source)
        );
        CREATE INDEX IF NOT EXISTS idx_inv_price_lookup
            ON investor_prices(instrument_id, price_date DESC);
        CREATE INDEX IF NOT EXISTS idx_inv_price_source
            ON investor_prices(source);
    """

    _MIGRATIONS: Final[tuple[str, ...]] = ()

    def __init__(
        self,
        db: aiosqlite.Connection | None = None,
        *,
        db_read: aiosqlite.Connection | None = None,
        max_staleness_days: int = 0,
        source_priority: Sequence[str] = (),
    ) -> None:
        self._db = db
        self._db_read = db_read or db
        self._max_staleness_days = max(0, int(max_staleness_days))
        self._source_priority = tuple(s.strip() for s in source_priority if s.strip())
        self._initialized = False
        self._lock = asyncio.Lock()
        self._mem: list[dict] = []

    async def initialize(self) -> None:
        if self._initialized:
            return
        if self._db is not None:
            await self._db.executescript(self._SCHEMA)
            for stmt in self._MIGRATIONS:
                try:
                    await self._db.execute(stmt)
                except Exception:  # noqa: BLE001 — already applied
                    log.debug("price store migration no-op: %s", stmt, exc_info=True)
            await self._db.commit()
        self._initialized = True

    # ── writes ───────────────────────────────────────────────────────────

    async def put_price(
        self,
        *,
        instrument_id: str,
        price_date: str,
        close: str,
        currency: str = "",
        source: str = "manual",
        kind: str = "manual",
        as_of: str = "",
        note: str = "",
    ) -> None:
        """Record one mark. Idempotent on (instrument, date, source).

        ``source`` is part of the key so a manual mark and a later provider close
        for the same day coexist rather than one silently overwriting the other.
        Which wins is a declared priority, not an accident of write order.

        A non-positive price is refused. A zero or negative close is always an
        upstream parse error, and storing it would produce a zero-valued holding
        that looks like a real (catastrophic) valuation.
        """
        inst = (instrument_id or "").strip()
        if not inst:
            raise MoneyError("a price needs an instrument_id")
        day = to_date(price_date)
        if day is None:
            raise MoneyError(f"price_date is not an ISO date: {price_date!r}")
        value = fmt(close, precision=PRICE_PRECISION)
        if parse(value) <= 0:
            raise MoneyError(
                f"price must be positive, got {close!r} for {inst} — a zero close "
                "renders as a real valuation of nothing"
            )
        k = (kind or "manual").strip().lower()
        if k not in PRICE_KINDS:
            raise MoneyError(f"unknown price kind {kind!r}; one of {sorted(PRICE_KINDS)}")

        row = {
            "instrument_id": inst,
            "price_date": day.isoformat(),
            "source": (source or "manual").strip() or "manual",
            "close": value,
            "currency": (currency or "").strip().upper(),
            "kind": k,
            "as_of": (as_of or "").strip() or day.isoformat(),
            "note": note,
            "created_at": _now_iso(),
        }

        if self._db is None:
            async with self._lock:
                for existing in self._mem:
                    if (
                        existing["instrument_id"] == row["instrument_id"]
                        and existing["price_date"] == row["price_date"]
                        and existing["source"] == row["source"]
                    ):
                        existing.update(row)
                        return
                self._mem.append(row)
            return

        async with self._lock:
            await self._db.execute(
                """
                INSERT INTO investor_prices
                    (instrument_id, price_date, source, close, currency, kind,
                     as_of, note, created_at)
                VALUES (?,?,?,?,?,?,?,?,?)
                ON CONFLICT(instrument_id, price_date, source) DO UPDATE SET
                    close = excluded.close, currency = excluded.currency,
                    kind = excluded.kind, as_of = excluded.as_of, note = excluded.note
                """,
                (
                    row["instrument_id"], row["price_date"], row["source"],
                    row["close"], row["currency"], row["kind"], row["as_of"],
                    row["note"], row["created_at"],
                ),
            )
            await self._db.commit()

    async def put_prices(self, rows: Iterable[dict]) -> int:
        """Bulk ``put_price``. Returns the TRUE number written.

        A malformed row is skipped and logged rather than failing the batch, and
        the returned count reflects what actually landed — a partial import must
        not read as a complete one (Rule 20).
        """
        written = 0
        for row in rows:
            try:
                await self.put_price(**row)
                written += 1
            except (MoneyError, TypeError) as exc:
                log.warning("skipping unusable price row %r: %s", row, exc)
        return written

    # ── reads ────────────────────────────────────────────────────────────

    async def _candidates(self, instrument_id: str, as_of: str) -> list[dict]:
        if self._db is None:
            return [
                dict(r)
                for r in self._mem
                if r["instrument_id"] == instrument_id and r["price_date"] <= as_of
            ]
        if self._db_read is None:  # pragma: no cover — defensive
            return []
        async with self._db_read.execute(
            """
            SELECT instrument_id, price_date, source, close, currency, kind, as_of
            FROM investor_prices
            WHERE instrument_id = ? AND price_date <= ?
            ORDER BY price_date DESC
            LIMIT 32
            """,
            (instrument_id, as_of),
        ) as cur:
            return [dict(r) for r in await cur.fetchall()]

    async def get_price(
        self, *, instrument_id: str, as_of: str, max_staleness_days: int | None = None
    ) -> PriceQuote:
        """Resolve a price, or raise ``PriceUnavailable``.

        Resolution is entirely ``infra.asof.pick_as_of`` — the same ladder the FX
        store uses, so "as of" cannot mean two different things in one valuation.
        """
        inst = (instrument_id or "").strip()
        target = to_date(as_of)
        if not inst or target is None:
            raise PriceUnavailable(inst, as_of, ("bad instrument_id or as_of",))
        budget = (
            self._max_staleness_days
            if max_staleness_days is None
            else max(0, int(max_staleness_days))
        )
        day = target.isoformat()
        rows = await self._candidates(inst, day)
        pick = pick_as_of(
            rows,
            as_of=day,
            max_staleness_days=budget,
            date_of=lambda r: r["price_date"],
            source_of=lambda r: r["source"],
            source_priority=self._source_priority,
        )
        if pick is None:
            raise PriceUnavailable(
                inst,
                day,
                (
                    f"{len(rows)} row(s) at or before {day}, none within {budget}d"
                    if rows
                    else f"no rows at or before {day}",
                ),
            )
        row = pick.row
        return PriceQuote(
            value=row["close"],
            currency=row.get("currency", ""),
            instrument_id=inst,
            price_date=row["price_date"],
            as_of=row.get("as_of") or row["price_date"],
            source=row["source"],
            kind=row.get("kind", "manual"),
            staleness_days=pick.staleness_days,
        )

    async def try_get_price(
        self, *, instrument_id: str, as_of: str, max_staleness_days: int | None = None
    ) -> PriceQuote | None:
        """``get_price`` returning ``None`` instead of raising.

        The valuation engine's path: a ``None`` becomes an EXCLUDED, COUNTED line
        rather than aborting the run. It must never become a zero.
        """
        try:
            return await self.get_price(
                instrument_id=instrument_id,
                as_of=as_of,
                max_staleness_days=max_staleness_days,
            )
        except PriceUnavailable:
            return None

    async def series(
        self, *, instrument_id: str, since: str = "", until: str = ""
    ) -> list[dict]:
        """Every mark for one instrument, oldest first — the chartable series.

        Returns the rows as recorded, INCLUDING the source: a chart that mixes
        a provider's closes with prices the user typed should be able to say
        which is which, because they are different kinds of evidence and a line
        that hides the difference invites more trust than it has earned.

        No gap-filling and no interpolation. A week with no mark is a week with
        no mark; drawing a straight line across it would invent seven prices
        that were never observed. The renderer decides how to show the gap.

        # arch:bounded-by-domain — one instrument's own history IS the series;
        # a truncated price chart is a different chart, not a shorter one.
        """
        await self.initialize()
        inst = (instrument_id or "").strip()
        if not inst:
            return []
        if self._db is None:
            rows = [
                dict(r) for r in self._mem
                if r["instrument_id"] == inst
                and (not since or r["price_date"] >= since)
                and (not until or r["price_date"] <= until)
            ]
            rows.sort(key=lambda r: r["price_date"])
            return [
                {"price_date": r["price_date"], "close": r["close"],
                 "currency": r.get("currency", ""), "source": r["source"],
                 "kind": r.get("kind", "manual")}
                for r in rows
            ]
        clauses = ["instrument_id = ?"]
        params: list = [inst]
        if since:
            clauses.append("price_date >= ?")
            params.append(since)
        if until:
            clauses.append("price_date <= ?")
            params.append(until)
        async with self._db_read.execute(  # type: ignore[union-attr]
            f"""
            SELECT price_date, close, currency, source, kind
            FROM investor_prices
            WHERE {' AND '.join(clauses)}
            ORDER BY price_date ASC
            """,
            params,
        ) as cur:
            return [dict(r) for r in await cur.fetchall()]

    async def coverage(self, *, instrument_id: str = "") -> dict:
        """True extent of the price history — DB-side MIN/MAX/COUNT (Rule 20)."""
        await self.initialize()
        inst = (instrument_id or "").strip()
        if self._db is None:
            rows = [r for r in self._mem if not inst or r["instrument_id"] == inst]
            days = sorted(r["price_date"] for r in rows)
            return {
                "oldest": days[0] if days else "",
                "newest": days[-1] if days else "",
                "count": len(rows),
                "instrument_count": len({r["instrument_id"] for r in rows}),
            }
        where, params = (
            ("WHERE instrument_id = ?", (inst,)) if inst else ("", ())
        )
        async with self._db_read.execute(  # type: ignore[union-attr]
            f"""
            SELECT MIN(price_date) AS oldest, MAX(price_date) AS newest,
                   COUNT(*) AS n, COUNT(DISTINCT instrument_id) AS instruments
            FROM investor_prices {where}
            """,
            params,
        ) as cur:
            row = await cur.fetchone()
        return {
            "oldest": (row["oldest"] if row else "") or "",
            "newest": (row["newest"] if row else "") or "",
            "count": int((row["n"] if row else 0) or 0),
            "instrument_count": int((row["instruments"] if row else 0) or 0),
        }
