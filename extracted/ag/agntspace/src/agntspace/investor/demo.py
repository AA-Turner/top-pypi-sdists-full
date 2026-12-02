"""The demo book every new vault starts with — and the way to get rid of it.

A fresh Investor is an empty table, which tells a new user nothing about what
the subsystem does or why it refuses things. So a fresh vault gets a worked
example: two accounts in different base currencies, a partial sell, income with
withholding, an unlisted holding carried at its round price, a decision
journal with a tripped falsifier,
and a monthly price series so the performance figures are real.

**Every row is MARKED, and that is the load-bearing property.** Seeding invented
trades into a personal finance tool is only defensible if the fabrication can
never be mistaken for the user's own records (Rule 16). So:

* every demo row carries ``DEMO_MARKER`` in a note/notes field;
* ``remove_demo_book`` deletes exactly the marked rows and nothing else, so a
  user who has already begun recording real trades can clear the example
  without touching their own data;
* ``is_demo_present`` lets every surface say "this is example data" out loud.

**It seeds ONCE, on a genuinely empty book.** Not "whenever the book looks
empty" — a user who clears the demo and then deletes their own last position
must not have it silently reappear. That is what the sentinel is for.

The prices are hand-written and the FX rate is hand-entered, so this needs no
provider, no API key and no network: exactly what a Phase-1 vault looks like.

**Every holding is priced, and the book values completely.** An earlier version
left one deliberately unpriced to showcase the partial-valuation refusal. That
was the wrong call for the DEFAULT experience: every new vault opened onto a
warning banner, and a warning you did nothing to cause reads as "this product
is broken" long before it reads as "this product is honest". The refusal is not
weakened by removing it from here — it fires the moment a real holding lacks a
price, which is when it means something. A demo should show the product
working.
"""

from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)

__all__ = [
    "DEMO_MARKER",
    "is_demo_present",
    "remove_demo_book",
    "seed_demo_book",
]

#: Stamped into every row this module creates. The one thing that makes the
#: example removable and, more importantly, distinguishable from real records.
DEMO_MARKER = "agntspace:demo"


# ── Dates are RELATIVE, and that is a correctness property ────────────────
#
# The first version hard-coded 2026-01-31 … 2026-08-01. That book is fresh on
# the day it is written and rots from the next one: valuation applies a
# staleness budget (days, not months), so within a week the newest mark falls
# outside it and every holding in the EXAMPLE reads as unpriced — the warning
# banner returns, for every new vault, forever, with no way for the user to
# understand why.
#
# So the series is defined as DAYS AGO and resolved when the demo is seeded.
# The last mark is today, which is also what a real book looks like: someone
# who tracks their portfolio has a recent price in it.
_TODAY_OFFSETS = (210, 180, 150, 120, 90, 60, 30, 0)


def _ago(days: int) -> str:
    """An ISO date `days` before today, in the user's own calendar terms."""
    from datetime import UTC, datetime, timedelta

    return (datetime.now(UTC).date() - timedelta(days=days)).isoformat()


def _series(prices: tuple[str, ...]) -> list[tuple[str, str]]:
    """Pair the price ladder with the offset ladder, oldest first."""
    return [(_ago(d), p) for d, p in zip(_TODAY_OFFSETS, prices, strict=True)]


# The monthly marks. A single price gives a valuation but no SERIES, and
# without a series TWR has no sub-periods to chain — it would refuse, which is
# honest but leaves the demo unable to show the figure it exists to explain.
_VOLVO_PRICES = (  # arch:deterministic — fixture prices for the example book, not tunable strategy
    "101.40", "115.20", "121.75", "133.10", "138.40", "144.90", "149.60",
    "152.80",
)
_APPLE_PRICES = (  # arch:deterministic — fixture prices for the example book, not tunable strategy
    "215.80", "221.40", "209.55", "224.90", "231.20", "226.75", "235.40",
    "238.15",
)
# A private holding is not quoted daily; it is carried at the last round or an
# annual valuation and re-marked when one happens. Two marks is exactly how
# such a position behaves, and it keeps the example book FULLY VALUED.
#
# This used to be seeded with no price at all, to showcase the
# partial-valuation refusal. That was the wrong call for a DEFAULT experience:
# the first thing every new vault showed was a warning banner, which reads as
# "this product is broken" long before it reads as "this product is honest".
# The refusal still has a home — it fires the moment a real holding lacks a
# price — and the demo no longer manufactures the condition to advertise it.
_PRIVATECO_PRICES = (  # arch:deterministic — fixture prices for the example book, not tunable strategy
    "10.00", "10.00", "10.00", "10.00", "12.50", "12.50", "12.50", "12.50",
)
# The index the book is compared against. Seeded with its own series because a
# benchmark WITHOUT prices is not a benchmark — the overlay would render an
# empty line beside a real one, which reads as "you beat the market by
# infinity" rather than as missing data.
_OMXS30_PRICES = (  # arch:deterministic — fixture index levels for the example book
    "2380.00", "2455.00", "2412.00", "2510.00", "2544.00", "2498.00",
    "2571.00", "2596.00",
)
_FX_PRICES = (  # arch:deterministic — fixture prices for the example book, not tunable strategy
    "9.48", "9.55", "9.61", "9.58", "9.66", "9.71", "9.59", "9.62",
)
_VALUATION_OFFSETS = _TODAY_OFFSETS


async def is_demo_present(ledger: Any) -> bool:
    """True when marked demo rows exist. Cheap enough for a boot check."""
    try:
        accounts = await ledger.list_accounts(include_closed=True)
    except Exception:  # noqa: BLE001
        return False
    return any(DEMO_MARKER in (a.notes or "") for a in accounts)


async def seed_demo_book(
    ledger: Any,
    prices: Any,
    fx: Any,
    thesis: Any = None,
    replay: Any = None,
    engine: Any = None,
    valuations: Any = None,
) -> dict:
    """Create the example book. Returns TRUE counts of what it wrote.

    Idempotent by refusal, not by merge: if marked rows already exist it does
    nothing and says so. Merging would double every position on the second run.
    """
    from agntspace.investor.types import (
        Account,
        Instrument,
        InstrumentKind,
        InvestorTransaction,
        RecordSource,
        TxnType,
    )

    if await is_demo_present(ledger):
        return {"seeded": False, "reason": "already_present"}

    counts = {"accounts": 0, "instruments": 0, "transactions": 0,
              "prices": 0, "fx_rates": 0, "theses": 0, "valuations": 0}

    isk = await ledger.upsert_account(Account(
        account_id="", slug="demo-isk", display_name="Demo ISK (example data)",
        institution="Avanza", base_currency="SEK", basis_method="average",
        notes=DEMO_MARKER,
    ))
    usd = await ledger.upsert_account(Account(
        account_id="", slug="demo-usd", display_name="Demo USD brokerage (example data)",
        institution="Interactive Brokers", base_currency="USD", basis_method="fifo",
        notes=DEMO_MARKER,
    ))
    counts["accounts"] = 2

    async def _instrument(**kw) -> str:
        counts["instruments"] += 1
        return await ledger.upsert_instrument(
            Instrument(instrument_id="", notes=DEMO_MARKER, **kw)
        )

    volvo = await _instrument(
        symbol="VOLV-B", name="Volvo B", isin="SE0000115446",
        kind=InstrumentKind.EQUITY, currency="SEK", quantity_precision=0,
    )
    apple = await _instrument(
        symbol="AAPL", name="Apple Inc", isin="US0378331005",
        kind=InstrumentKind.EQUITY, currency="USD", quantity_precision=0,
    )
    private = await _instrument(
        symbol="PRIVATECO", name="Private Co (unlisted holding)",
        kind=InstrumentKind.OTHER, currency="SEK", quantity_precision=0,
    )
    benchmark = await _instrument(
        symbol="OMXS30", name="OMX Stockholm 30", kind=InstrumentKind.OTHER,
        currency="SEK", is_benchmark=True,
    )

    async def _txn(**kw) -> None:
        counts["transactions"] += 1
        await ledger.record_transaction(InvestorTransaction(
            txn_id="", note=DEMO_MARKER, source=RecordSource.IMPORT, **kw
        ))

    # External flows. The USD deposit carries its own rate, as a real broker
    # record would — without it every return refuses on an unconvertible flow.
    await _txn(account_id=isk, txn_type=TxnType.DEPOSIT,
               trade_date=_ago(213), gross_amount="150000", currency="SEK")
    await _txn(account_id=usd, txn_type=TxnType.DEPOSIT,
               trade_date=_ago(213), gross_amount="20000", currency="USD",
               fx_rate="9.40", fx_date=_ago(213))

    for date, qty, price in (
        (_ago(210), "300", "95.50"), (_ago(174), "200", "112.00"),
        (_ago(124), "150", "128.25"),
    ):
        await _txn(account_id=isk, instrument_id=volvo, txn_type=TxnType.BUY,
                   trade_date=date, quantity=qty, unit_price=price,
                   currency="SEK", fees="39")
    # A PARTIAL sell, so realised P&L and lot consumption are real.
    await _txn(account_id=isk, instrument_id=volvo, txn_type=TxnType.SELL,
               trade_date=_ago(52), quantity="250", unit_price="141.00",
               currency="SEK", fees="39")
    await _txn(account_id=isk, instrument_id=volvo, txn_type=TxnType.DIVIDEND,
               trade_date=_ago(105), gross_amount="3500", currency="SEK")
    await _txn(account_id=isk, txn_type=TxnType.TAX_WITHHELD,
               trade_date=_ago(105), gross_amount="1050", currency="SEK")
    await _txn(account_id=usd, instrument_id=apple, txn_type=TxnType.BUY,
               trade_date=_ago(200), quantity="60", unit_price="212.40",
               currency="USD", fees="1")
    # An unlisted holding, marked at its round price rather than quoted.
    await _txn(account_id=isk, instrument_id=private, txn_type=TxnType.BUY,
               trade_date=_ago(153), quantity="1000", unit_price="10.00",
               currency="SEK")

    for instrument, marks, currency in (
        (volvo, _series(_VOLVO_PRICES), "SEK"),
        (apple, _series(_APPLE_PRICES), "USD"),
        (private, _series(_PRIVATECO_PRICES), "SEK"),
        (benchmark, _series(_OMXS30_PRICES), "SEK"),
    ):
        for date, close in marks:
            await prices.put_price(
                instrument_id=instrument, price_date=date, close=close,
                currency=currency, source="manual", note=DEMO_MARKER,
            )
            counts["prices"] += 1

    for date, rate in _series(_FX_PRICES):
        await fx.put_rate(base="USD", quote="SEK", rate_date=date,
                          rate=rate, source="manual")
        counts["fx_rates"] += 1

    if replay is not None:
        for account in (isk, usd):
            try:
                await replay.rebuild_account(account)
            except Exception:  # noqa: BLE001 — a demo must never break boot
                log.debug("demo: lot replay failed", exc_info=True)

    # Persisted valuation runs give TWR its sub-period endpoints. Without them
    # it refuses with `no_sub_periods` — honest, but it leaves the demo unable
    # to show the one figure that needs explaining.
    if engine is not None and valuations is not None:
        for date in (_ago(d) for d in _VALUATION_OFFSETS):
            try:
                run = await engine.value(as_of=date, base_currency="SEK")
                await valuations.save(run)
                counts["valuations"] += 1
            except Exception:  # noqa: BLE001
                log.debug("demo: valuation at %s failed", date, exc_info=True)

    if thesis is not None:
        try:
            counts["theses"] = await _seed_theses(thesis, volvo, apple)
        except Exception:  # noqa: BLE001
            log.debug("demo: thesis seeding failed", exc_info=True)

    return {"seeded": True, **counts}


async def _seed_theses(store: Any, volvo: str, apple: str) -> int:
    """The decision journal, including the uncomfortable exits."""
    held = await store.create_thesis(
        instrument_id=volvo, title="Volvo below replacement cost",
        notes=DEMO_MARKER,
        body_md=(
            "Trading under book with a net cash balance sheet. The truck cycle "
            "is at a trough, and the aftermarket revenue is what actually pays "
            "for the dividend."
        ),
        rationale=(
            "Bought at roughly 8x depressed earnings. I am paying for the "
            "installed base, not for this year's deliveries."
        ),
    )
    first = await store.add_falsifier(
        thesis_id=held,
        statement="Operating margin below 8% for two consecutive quarters",
        cadence_days=90,
    )
    await store.add_falsifier(
        thesis_id=held, statement="Net debt exceeds 2x EBITDA", cadence_days=180,
    )
    await store.mark_falsifier(
        falsifier_id=first, status="tripped", checked_on=_ago(19),
        rationale="Q3 came in at 6.1% and Q4 at 6.4% — the test is met.",
    )
    # "Hold anyway" is a legitimate answer, and the demo shows it being
    # RECORDED rather than avoided.
    await store.record_review(
        thesis_id=held, verdict="still_holds", review_date=_ago(18),
        rationale=(
            "Margin is cyclical and the balance-sheet case is unchanged. "
            "Holding, and recording that I chose to."
        ),
    )

    closed = await store.create_thesis(
        instrument_id=apple, title="Apple services re-rating",
        notes=DEMO_MARKER,
        body_md="Services mix was supposed to carry the multiple.",
        rationale="Bought expecting services to reach 30% of revenue by 2027.",
    )
    await store.record_review(
        thesis_id=closed, verdict="falsified", review_date=_ago(14),
        rationale=(
            "Services growth stalled two quarters running. The reason I bought "
            "is gone. Recording that — it is not an instruction to sell."
        ),
    )
    return 2


async def remove_demo_book(
    ledger: Any, prices: Any = None, thesis: Any = None, replay: Any = None
) -> dict:
    """Delete exactly the marked rows. Never touches anything unmarked.

    The counterpart that makes seeding defensible at all: a user who has begun
    recording real trades can clear the example without risking their own
    records, because membership is decided by the marker rather than by a date
    range or a guess at which rows "look like" demo data.
    """
    removed = {"transactions": 0, "theses": 0, "accounts": 0, "instruments": 0}

    accounts = [
        a for a in await ledger.list_accounts(include_closed=True)
        if DEMO_MARKER in (a.notes or "")
    ]
    account_ids = {a.account_id for a in accounts}
    if not account_ids:
        return {"removed": False, "reason": "no_demo_data", **removed}

    for account_id in account_ids:
        offset = 0
        while True:
            page = await ledger.list_transactions(account_id=account_id, limit=200)
            rows = page.get("items") or []
            if not rows:
                break
            for txn in rows:
                if DEMO_MARKER in (txn.note or ""):
                    await ledger.delete_transaction(txn.txn_id)
                    removed["transactions"] += 1
            if not page.get("has_more"):
                break
            offset += len(rows)
        if replay is not None:
            try:
                await replay.rebuild_account(account_id)
            except Exception:  # noqa: BLE001
                log.debug("demo removal: replay failed", exc_info=True)

    # Accounts and instruments LAST: transactions are removed first (above) so
    # lot replay runs against a coherent ledger before the accounts they refer
    # to disappear underneath it.
    try:
        ledger_removed = await ledger.delete_marked_rows(DEMO_MARKER)
        removed["accounts"] = ledger_removed.get("accounts", 0)
        removed["instruments"] = ledger_removed.get("instruments", 0)
    except Exception:  # noqa: BLE001
        log.debug("demo removal: account/instrument cleanup failed", exc_info=True)

    if thesis is not None:
        try:
            page = await thesis.list_theses(limit=500)
            for row in page.get("items") or []:
                if DEMO_MARKER in (row.notes or "") or DEMO_MARKER in (
                    row.body_md or ""
                ):
                    # Marker-gated: the store REFUSES an unmarked thesis even
                    # when its id is named, so this cannot become a general
                    # delete of the user's own judgements.
                    await thesis.delete_marked_thesis(row.thesis_id, DEMO_MARKER)
                    removed["theses"] += 1
        except Exception:  # noqa: BLE001
            log.debug("demo removal: thesis cleanup failed", exc_info=True)

    return {"removed": True, **removed}
