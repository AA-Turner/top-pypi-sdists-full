"""``build_portfolio_summary`` — the ONE aggregation the whole product reads.

Direct analogue of ``finance/summary.py::build_spend_summary``, and it exists for
the same reason: the HTTP route, the agent tool and the ambient prompt block all
call THIS, so the number the agent says out loud and the number on screen cannot
disagree. That is the Rule 25 shared-path rule, and it is the difference between
an agent that reports your portfolio and one that confabulates about it.

Two shape decisions carry most of the weight:

* **Every money figure is ``str | None`` and sits next to an ``as_of``.** The
  agent physically cannot quote a total without also holding the date it is good
  for. A bare float here would make it possible to say "you have 2.4M" with no
  way to add "as of Tuesday".

* **``top_positions`` EXCLUDES unpriced holdings and ``unpriced_positions`` lists
  them separately.** A "top 5" that silently omits your largest position because
  its price lookup failed is the worst available failure — the omission is
  invisible, and the remaining list looks complete. Splitting them makes it
  structurally impossible to show a confident ranking that is missing its top
  entry.

Everything here is derived from the persisted valuation run, so a summary is
reproducible: given a ``valuation_id`` you can re-derive every figure from the
stored lines (see ``ValuationStore.total_from_lines``).
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from agntspace.infra.money import fmt, parse, precision_for
from agntspace.investor.benchmark import history_on_total_value

if TYPE_CHECKING:
    from agntspace.infra.fx import FxStore
    from agntspace.investor.ledger import InvestorLedger
    from agntspace.investor.lot_store import LotStore
    from agntspace.investor.prices import PriceStore
    from agntspace.investor.valuation import (
        ValuationEngine,
        ValuationRun,
        ValuationStore,
    )

log = logging.getLogger(__name__)

__all__ = ["build_portfolio_summary"]


def _valued(value) -> dict:
    """Serialise a ``Valued`` so no consumer can drop its provenance."""
    if value is None:
        return {"amount": None, "currency": "", "as_of": "", "status": "unpriced"}
    return {
        "amount": value.amount,
        "currency": value.currency,
        "as_of": value.as_of,
        "status": value.status,
        "staleness_days": value.staleness_days,
        "sources": list(value.sources),
    }



async def _instrument_labels(ledger: InvestorLedger) -> dict[str, str]:
    """instrument_id -> the name a PERSON would use.

    Without this every consumer emits `ins_69759a4efa1d`: the UI shows it, the
    CLI prints it, and — the one that matters — the agent says it out loud when
    asked what the user owns. An opaque id is not an answer to "what do I own",
    and the pressure on a model handed one is to supply a plausible name from
    somewhere else, which is precisely the fabrication this subsystem exists to
    prevent. Falling back to the id is still correct: a real identifier beats an
    invented name.
    """
    labels: dict[str, str] = {}
    offset = 0
    while True:
        page = await ledger.list_instruments(limit=200, offset=offset)
        rows = page.get("items") or []
        if not rows:
            break
        for ins in rows:
            labels[ins.instrument_id] = (
                ins.symbol or ins.name or ins.isin or ins.instrument_id
            )
        if not page.get("has_more"):
            break
        offset += len(rows)
    return labels


async def build_portfolio_summary(
    ledger: InvestorLedger,
    prices: PriceStore,
    engine: ValuationEngine,
    *,
    fx: FxStore | None = None,
    lots: LotStore | None = None,
    valuations: ValuationStore | None = None,
    as_of: str,
    base_currency: str = "",
    account_id: str = "",
    top_n: int = 5,
    period_start: str = "",
    prior_run: ValuationRun | None = None,
) -> dict:
    """One dict, three consumers, no possibility of disagreement.

    ``as_of`` is injected rather than read from a clock, following the finance
    precedent — it keeps this testable and stops the summary from silently
    meaning something different depending on when it ran.
    """
    run = await engine.value(
        as_of=as_of, base_currency=base_currency, account_id=account_id
    )
    base = run.base_currency or ""

    # PERSIST the run. Until this line, `ValuationStore.save` had exactly one
    # caller in the entire codebase — the demo seeder — which meant the
    # persisted-valuation design worked ONLY on the example book:
    #
    #   * the portfolio-value chart was empty for every real user, forever;
    #   * TWR and Dietz refused with `no_sub_periods`, because there were no
    #     sub-periods to chain;
    #   * drawdown refused with `too_few_observations`.
    #
    # Verified empirically before fixing: calling this summary at a NEW date
    # left the history count unchanged at 16. A store with a reader, a schema,
    # tests and no production writer is the dead-substrate class the repo has
    # a guard for — it just does not cover `save`-shaped methods.
    #
    # A valuation run IS the record of "what it was worth when we looked", so
    # looking is the right moment to write one. The store keys on
    # (date, account) and the history reader takes the newest run per date, so
    # repeated page loads re-state the same day rather than accumulating.
    # Failure is non-fatal: a summary that cannot persist its own run is still
    # a correct summary.
    # `run.total is not None` is NOT the check. A mixed-currency book valued
    # with no base currency yields a `Valued` OBJECT whose `.amount` is None —
    # it passes that guard and persists a null total, which then reads back as
    # a GAP and breaks the growth chain. Measured: three such rows on the demo
    # book, each restarting the cumulative line at 100 and making its endpoint
    # meaningless. Persist a run only when it actually produced a number.
    if valuations is not None and run.total is not None and run.total.amount:
        try:
            await valuations.save(run, account_id=account_id)
        except Exception:  # noqa: BLE001
            log.debug("valuation run not persisted", exc_info=True)

    priced_lines = [ln for ln in run.lines if ln.value_base is not None]
    unpriced_lines = [ln for ln in run.lines if ln.value_base is None]
    labels = await _instrument_labels(ledger)

    # WHY there is no total, in one machine-readable token. A refusal is only
    # useful if the reader can act on it, and the three reasons need three
    # different actions: pick a base currency, record a price, or nothing (the
    # book is empty). Rendering them all as "could not be computed" — which is
    # what the page did — puts the most alarming possible sentence in the
    # largest type on the page for what is usually a one-field fix.
    currencies = _by_currency(run)
    refusal = ""
    if run.total is None or run.total.amount is None:
        if not run.lines:
            refusal = "empty_book"
        elif not base and len(currencies) > 1:
            refusal = "mixed_currency_no_base"
        elif not priced_lines:
            refusal = "no_priced_positions"
        else:
            refusal = "unknown"

    return {
        "as_of": as_of,
        "base_currency": base,
        "valuation_id": run.valuation_id,
        "value": {
            **_valued(run.total),
            "is_partial": run.is_partial,
            "priced_count": run.priced_count,
            "stale_count": run.stale_count,
            "unpriced_count": run.unpriced_count,
            # "" when there IS a total. Otherwise one of: mixed_currency_no_base
            # (declare one and the total appears), no_priced_positions (record a
            # price), empty_book (nothing recorded yet), unknown.
            "refusal": refusal,
            "excluded_instruments": [
                labels.get(i, i) for i in run.excluded_instruments
            ],
            # Spelled out because "partial" alone gets skimmed past.
            "note": (
                f"{run.unpriced_count} position(s) have no usable price and are "
                "EXCLUDED from this total"
                if run.unpriced_count
                else ""
            ),
        },
        # Always present, always unconverted — the finance invariant survives even
        # when a base currency IS declared, so a user can always see the real
        # per-currency picture behind any conversion.
        "by_currency": currencies,
        "by_account": await _by_account(ledger, run, as_of=as_of, account_id=account_id),
        "pnl": await _pnl(run, lots, base=base, account_id=account_id,
                          period_start=period_start, as_of=as_of),
        # TWR beside MWR, always — never one alone. They answer different
        # questions and diverge exactly when it matters: deposit a large sum
        # the week before a drawdown and TWR says "you did fine" while MWR
        # says "you lost capital". Both are true; showing only TWR
        # congratulates you while you lost money, and showing only MWR blames
        # your stock picks for your deposit timing.
        "performance": await _performance(
            ledger, valuations, run, fx,
            base=base, account_id=account_id,
            period_start=period_start, as_of=as_of,
            # The engine's OWN budget, so the cash lift inside applies the same
            # freshness rule the valuation just did.
            fx_staleness_days=getattr(engine, "_fx_budget", None),
        ),
        "income": await ledger.income(
            account_id=account_id, since=period_start, until=as_of
        ),
        "day_change": _day_change(run, prior_run),
        "top_positions": _top_positions(priced_lines, run, top_n=top_n, labels=labels),
        # Deliberately a SEPARATE list, never merged into top_positions.
        "unpriced_positions": [
            {
                "instrument_id": ln.instrument_id,
                # The name to SAY. See _instrument_labels.
                "instrument": labels.get(ln.instrument_id, ln.instrument_id),
                "account_id": ln.account_id,
                "quantity": ln.quantity,
                "currency": ln.currency,
                "reason": ln.reason,
                "status": ln.status,
            }
            for ln in unpriced_lines
        ],
        "concentration": _concentration(priced_lines, run),
        "coverage": await _coverage(ledger, prices, fx, account_id=account_id),
        "review": {
            "unpriced_instruments": run.unpriced_count,
            "stale_price_instruments": run.stale_count,
            "unknown_basis_lots": run.unknown_basis_count,
            "positions_without_lots": sum(
                1 for ln in run.lines if ln.cost_base is None and ln.value_base is not None
            ),
        },
        "staleness": {
            "worst_price_age_days": max(
                (ln.price_staleness_days for ln in run.lines), default=0
            ),
            "any_stale": run.stale_count > 0,
            "oldest_input_as_of": run.oldest_input_as_of,
        },
    }


def _by_currency(run: ValuationRun) -> list[dict]:
    buckets: dict[str, dict] = {}
    for line in run.lines:
        if line.value_local is None:
            continue
        slot = buckets.setdefault(
            line.currency, {"currency": line.currency, "total": parse("0"), "n": 0}
        )
        slot["total"] += parse(line.value_local)
        slot["n"] += 1
    return [
        {
            "currency": ccy,
            "value": fmt(slot["total"], precision=precision_for(ccy)),
            "position_count": slot["n"],
        }
        for ccy, slot in sorted(buckets.items())
    ]


async def _by_account(
    ledger: InvestorLedger, run: ValuationRun, *, as_of: str, account_id: str
) -> list[dict]:
    cash = await ledger.cash_balances(account_id=account_id, as_of=as_of)
    by_account: dict[str, dict] = {}
    for line in run.lines:
        slot = by_account.setdefault(
            line.account_id,
            {
                "account_id": line.account_id,
                "value": parse("0"),
                "currency": line.base_currency or line.currency,
                "unpriced_count": 0,
                "cash": [],
            },
        )
        if line.value_base is None:
            slot["unpriced_count"] += 1
        else:
            slot["value"] += parse(line.value_base)
    for row in cash:
        by_account.setdefault(
            row["account_id"],
            {
                "account_id": row["account_id"], "value": parse("0"),
                "currency": row["currency"], "unpriced_count": 0, "cash": [],
            },
        )["cash"].append({"currency": row["currency"], "amount": row["amount"]})

    return [
        {
            **slot,
            "value": fmt(slot["value"], precision=precision_for(slot["currency"] or "")),
        }
        for _, slot in sorted(by_account.items())
    ]


async def _pnl(
    run: ValuationRun,
    lots: LotStore | None,
    *,
    base: str,
    account_id: str,
    period_start: str,
    as_of: str,
) -> dict:
    unrealized = _valued(run.unrealized_total)
    unrealized["unknown_basis_count"] = run.unknown_basis_count

    realized = {
        "amount": None, "currency": base, "txn_count": 0,
        "unknown_basis_count": 0, "fx_component": None,
    }
    if lots is not None:
        consumptions = await lots.list_consumptions(
            account_id=account_id, since=period_start, until=as_of
        )
        total = parse("0")
        fx_total = parse("0")
        unknown = 0
        counted = 0
        for row in consumptions:
            if row.realized_pnl_base is None:
                # A disposal we cannot value is COUNTED, never treated as zero.
                unknown += 1
                continue
            total += parse(row.realized_pnl_base)
            if row.realized_fx_component:
                fx_total += parse(row.realized_fx_component)
            counted += 1
        precision = precision_for(base or "")
        realized = {
            # None when nothing could be valued — distinct from a genuine zero.
            "amount": fmt(total, precision=precision) if counted else None,
            "currency": base,
            "txn_count": counted,
            "unknown_basis_count": unknown,
            "fx_component": fmt(fx_total, precision=precision) if counted else None,
            "is_partial": unknown > 0,
        }
    # Realised YTD, alongside the period figure and never instead of it: the
    # period answers "how did this stretch go", YTD answers "what will be on
    # the tax return", and one number cannot be both. Derived from the same
    # consumption rows so the two can never disagree about a single disposal.
    realized_ytd = dict(realized)
    if lots is not None and as_of[:4].isdigit():
        ytd_start = f"{as_of[:4]}-01-01"
        rows = await lots.list_consumptions(
            account_id=account_id, since=ytd_start, until=as_of
        )
        total = parse("0")
        unknown = 0
        counted = 0
        for row in rows:
            if row.realized_pnl_base is None:
                unknown += 1
                continue
            total += parse(row.realized_pnl_base)
            counted += 1
        precision = precision_for(base or "")
        realized_ytd = {
            "amount": fmt(total, precision=precision) if counted else None,
            "currency": base,
            "txn_count": counted,
            "unknown_basis_count": unknown,
            "is_partial": unknown > 0,
            "since": ytd_start,
        }

    return {
        "unrealized": unrealized,
        "realized_period": realized,
        "realized_ytd": realized_ytd,
    }


async def _performance(
    ledger: InvestorLedger,
    valuations: ValuationStore | None,
    run: ValuationRun,
    fx: FxStore | None,
    *,
    base: str,
    account_id: str,
    period_start: str,
    as_of: str,
    fx_staleness_days: int | None = None,
) -> dict:
    """TWR + MWR + Dietz, or an honest refusal with the reason.

    This is the block that makes ``investor/performance.py`` reachable. The
    engine there was written, tested against hand-computed values, and had NO
    production caller for a day — the dead-substrate class. A return the user
    cannot see is not a feature.

    **Every refusal is preserved rather than smoothed.** `None` from `xirr`,
    `modified_dietz` or `twr` reaches the caller as `None` plus its reason;
    nothing here substitutes a zero, and nothing annualises a short period.

    **Flows that cannot be expressed in the base currency stop the
    calculation.** A multi-currency portfolio whose deposits were made in EUR
    and USD has no meaningful single-currency return until those flows are
    convertible, and quietly summing the face values would produce a number
    that is arithmetic nonsense but looks entirely plausible. Rates come off
    the transaction rows themselves, so a re-run is reproducible from the
    ledger alone.
    """
    from agntspace.investor.performance import (
        modified_dietz,
        sub_periods_from_valuations,
        summarize,
        twr,
        xirr,
    )

    empty = {
        "twr": {"value": None, "reason": "no_base_currency"},
        "mwr": {"value": None, "reason": "no_base_currency"},
        "dietz": {"value": None, "reason": "no_base_currency"},
        "divergence_note": "",
        "notes": [],
        "flow_count": 0,
        "unconvertible_flow_count": 0,
    }
    if not base:
        # Without a declared base there is nothing to express a return IN.
        # Mixed-currency flows summed at face value are not a return.
        return empty

    rows = await ledger.external_flows(
        account_id=account_id, since=period_start, until=as_of
    )
    flows: list[tuple[str, float]] = []
    unconvertible = 0
    for row in rows:
        currency = row.get("currency") or base
        try:
            amount = float(row["amount"])
        except (TypeError, ValueError, KeyError):
            continue
        if currency != base:
            rate_raw = row.get("fx_rate") or ""
            try:
                rate = float(rate_raw)
            except (TypeError, ValueError):
                rate = 0.0
            if rate <= 0:
                # COUNTED, never dropped: a silently-omitted deposit inflates
                # every return figure that follows.
                unconvertible += 1
                continue
            amount *= rate
        flows.append((row["trade_date"], amount))

    if unconvertible:
        reason = f"unconvertible_flows:{unconvertible}"
        return {
            **empty,
            "twr": {"value": None, "reason": reason},
            "mwr": {"value": None, "reason": reason},
            "dietz": {"value": None, "reason": reason},
            "notes": [
                f"{unconvertible} external flow(s) have no usable FX rate to "
                f"{base}, so no return can be computed. Record the rates and "
                f"re-run; do not treat the missing figure as zero."
            ],
            "flow_count": len(flows),
            "unconvertible_flow_count": unconvertible,
        }


    # TWO end values, on purpose, because the two families measure different
    # things and mixing their bases produces a number that is wrong in a way
    # nothing flags:
    #
    #   holdings_end — what the persisted valuation runs contain. TWR and
    #     Dietz compare it against a PRIOR run, so both sides must be on the
    #     same basis. Adding cash to only one end gave Dietz 145% against a
    #     TWR of 29.6% on identical data.
    #   end_value    — holdings PLUS cash, for XIRR, whose flows include every
    #     deposit and which therefore has to end on the whole account.
    holdings_end = (
        float(run.total.amount) if run.total is not None and run.total.amount else None
    )
    end_value = holdings_end

    # CASH COUNTS. The flows include every deposit, so a terminal value of
    # holdings alone reports uninvested cash as a loss — and it is a large,
    # entirely plausible-looking loss: a book that is half in cash shows
    # roughly -50% and nothing about the number says why. This was found by
    # seeding a demo, not by a test, which is why the demo exists.
    #
    # Cash that cannot be converted to the base currency STOPS the calculation
    # rather than being dropped, exactly like an unconvertible flow: silently
    # omitting it reproduces the same understatement in a smaller size.
    if end_value is not None:
        cash_rows = await ledger.cash_balances(account_id=account_id, as_of=as_of)
        unconvertible_cash = 0
        for row in cash_rows:
            currency = str(row.get("currency") or "")
            try:
                amount = float(row.get("amount") or 0)
            except (TypeError, ValueError):
                continue
            if not amount:
                continue
            if currency == base:
                end_value += amount
                continue
            if fx is None:
                unconvertible_cash += 1
                continue
            try:
                from agntspace.infra.money import Money

                converted, _quote = await fx.convert(
                    Money(amount=str(row.get("amount")), currency=currency),
                    base,
                    as_of=as_of,
                    # The SAME budget the valuation ran under — see the series
                    # lift below, which already threads it. Without it this
                    # loop runs at `FxStore`'s default of 0 days while the
                    # engine allows 5, so a balance the valuation priced
                    # happily is unconvertible HERE, and because the refusal
                    # below is wholesale it takes TWR and Dietz down with it —
                    # neither of which uses this terminal value. Live effect on
                    # the owner's book: the chart drew +13.7% while the
                    # headline said the return could not be computed at all.
                    max_staleness_days=fx_staleness_days,
                )
                end_value += float(converted.amount)
            except Exception:  # noqa: BLE001 — an unconvertible balance is a refusal
                unconvertible_cash += 1
        if unconvertible_cash:
            reason = f"unconvertible_cash:{unconvertible_cash}"
            return {
                **empty,
                "twr": {"value": None, "reason": reason},
                "mwr": {"value": None, "reason": reason},
                "dietz": {"value": None, "reason": reason},
                "notes": [
                    f"{unconvertible_cash} cash balance(s) have no usable FX rate "
                    f"to {base}. Counting the deposits but not the cash they are "
                    f"still sitting in would report a loss that did not happen."
                ],
                "flow_count": len(flows),
                "unconvertible_flow_count": 0,
            }

    # XIRR needs the terminal value as a positive flow against negative
    # contributions. Without a valued endpoint there is no return at all.
    mwr_flows = list(flows)
    if end_value is not None:
        mwr_flows.append((as_of, end_value))
    mwr = xirr(mwr_flows)

    history = (
        await valuations.history(account_id=account_id, since=period_start, until=as_of)
        if valuations is not None
        else []
    )
    # The stored runs are holdings-only; the terminal point must match that
    # basis before the whole series is lifted onto total value below.
    if holdings_end is not None and (not history or history[-1][0] != as_of):
        history = [*history, (as_of, holdings_end)]

    # Lift the SERIES onto total value (holdings + cash), so that a purchase —
    # which moves money from cash into holdings — is neutral rather than
    # reading as a gain. See `benchmark.history_on_total_value`.
    history, unconvertible_history = await history_on_total_value(
        list(history), ledger=ledger, fx=fx, base=base, account_id=account_id,
        # The SAME budget this valuation ran under. Leaving it unset falls to
        # the store default of 0 (same-day only), which is stricter than the
        # engine's — the value line resolves a date and the cash lift refuses
        # it, breaking the chain for what looks like missing data.
        fx_staleness_days=fx_staleness_days,
    )
    # TWR and Dietz use the PORTFOLIO convention — `V1 - V0 - F` with F
    # positive for money coming IN — while `flows` is in XIRR's INVESTOR
    # convention, where a deposit is negative. Handing one to the other does
    # not error; it returns a plausible number with the wrong sign, which is
    # the exact trap `external_flows` documents and which was reproduced here
    # one layer up: the demo book showed Modified Dietz at 145% beside a TWR
    # of 29.6%. It stayed hidden until a book had deposits at all.
    portfolio_flows = [(day, -amount) for day, amount in flows]

    twr_result = twr(sub_periods_from_valuations(history, portfolio_flows))

    # `history` is now on TOTAL value, so Dietz's end must be too. The two ends
    # must share a basis — mixing them is what produced Dietz -38.2% beside a
    # TWR of 13.7% the moment the series was lifted onto total value, the same
    # class of error (opposite direction) as the 145%-vs-29.6% case this
    # module already records.
    begin_value = history[0][1] if history else None
    dietz = None
    if begin_value is not None and end_value is not None and history:
        # Only the flows INSIDE Dietz's own window. `flows` spans the whole
        # requested period, which starts before the first valuation date
        # whenever the book was funded before it was first valued — and a
        # contribution from outside the window is not part of the return the
        # window measures.
        window_start = history[0][0]
        dietz = modified_dietz(
            begin_value=begin_value,
            # TOTAL value, matching begin_value's basis (see above).
            end_value=end_value,
            flows=[
                (day, amount) for day, amount in portfolio_flows
                if window_start < day[:10] <= as_of[:10]
            ],
            start_date=window_start,
            end_date=as_of,
        )

    summary = summarize(twr_result, mwr, dietz_result=dietz)
    return {
        "twr": {
            "value": summary.twr.value,
            "reason": summary.twr.reason,
            "is_partial": summary.twr.is_partial,
            "covered_days": summary.twr.covered_days,
            "total_days": summary.twr.total_days,
            # Named intervals, so a partial TWR says WHICH stretch it could
            # not value rather than just admitting it is incomplete.
            "gaps": [list(g) for g in summary.twr.gaps],
            "annualized": summary.twr.annualized,
        },
        "mwr": {
            "value": summary.mwr.value,
            "reason": summary.mwr.reason,
            "method": summary.mwr.method,
            "flow_count": summary.mwr.flow_count,
            "days": summary.mwr.days,
            "annualized": summary.mwr.annualized,
        },
        "dietz": (
            {"value": dietz.value, "reason": dietz.reason} if dietz else
            {"value": None, "reason": "no_begin_value"}
        ),
        # Precomputed so the agent quotes the explanation rather than
        # improvising one from two percentages.
        "divergence_note": summary.divergence_note,
        "notes": list(summary.notes),
        "flow_count": len(flows),
        "unconvertible_flow_count": 0,
        "period_start": history[0][0] if history else period_start,
    }


def _day_change(run: ValuationRun, prior: ValuationRun | None) -> dict:
    """Difference two runs, and say when the difference is meaningless.

    ``comparable`` is the field that stops the backfill artifact: if yesterday's
    run was partial and today's is not, the delta includes a position that simply
    appeared, and reporting it as a market move is a fabrication. The usual
    consumer behaviour is to show nothing rather than a number with a caveat.
    """
    if prior is None:
        return {"amount": None, "comparable": False, "reason": "no_prior_run"}
    if run.total is None or prior.total is None:
        return {"amount": None, "comparable": False, "reason": "unvalued_run"}
    if run.total.amount is None or prior.total.amount is None:
        return {"amount": None, "comparable": False, "reason": "unvalued_total"}
    if run.is_partial != prior.is_partial or run.line_count != prior.line_count:
        return {
            "amount": None,
            "comparable": False,
            "reason": "completeness_differs",
            "from_valuation_id": prior.valuation_id,
            "to_valuation_id": run.valuation_id,
        }

    precision = precision_for(run.base_currency or "")
    delta = parse(run.total.amount) - parse(prior.total.amount)
    prior_value = parse(prior.total.amount)
    return {
        "amount": fmt(delta, precision=precision),
        "currency": run.base_currency,
        "pct": float(delta / prior_value) if prior_value else None,
        "comparable": True,
        "reason": "",
        "from_valuation_id": prior.valuation_id,
        "to_valuation_id": run.valuation_id,
    }


def _top_positions(
    priced_lines, run: ValuationRun, *, top_n: int, labels: dict[str, str] | None = None
) -> list[dict]:
    total = parse(run.total.amount) if run.total and run.total.amount else parse("0")
    ranked = sorted(
        priced_lines, key=lambda ln: parse(ln.value_base or "0"), reverse=True
    )[: max(0, top_n)]
    return [
        {
            "instrument_id": ln.instrument_id,
            "instrument": (labels or {}).get(ln.instrument_id, ln.instrument_id),
            "account_id": ln.account_id,
            "quantity": ln.quantity,
            "value": ln.value_base,
            "currency": ln.base_currency or ln.currency,
            "weight": (
                fmt(parse(ln.value_base or "0") / total, precision=6)
                if total
                else None
            ),
            "unrealized": ln.unrealized_base,
            "price": ln.price,
            "as_of": ln.price_date,
            "status": ln.status,
        }
        for ln in ranked
    ]


def _concentration(priced_lines, run: ValuationRun) -> dict:
    """Herfindahl index over priced positions, plus the effective-N reading.

    Explicitly scoped to what could be priced: a concentration figure computed
    over a partial book is not the portfolio's concentration, and the caller is
    told how much it covers rather than being left to assume it covers all.
    """
    total = parse(run.total.amount) if run.total and run.total.amount else parse("0")
    if not total or not priced_lines:
        return {
            "hhi": None, "effective_n": None, "top_1_weight": None,
            "covers_positions": len(priced_lines), "of_positions": run.line_count,
        }
    weights = sorted(
        (parse(ln.value_base or "0") / total for ln in priced_lines), reverse=True
    )
    hhi = sum(w * w for w in weights)
    return {
        "hhi": float(hhi),
        "effective_n": float(1 / hhi) if hhi else None,
        "top_1_weight": fmt(weights[0], precision=6),
        "top_5_weight": fmt(sum(weights[:5]), precision=6),
        "covers_positions": len(priced_lines),
        "of_positions": run.line_count,
    }


async def _coverage(
    ledger: InvestorLedger,
    prices: PriceStore,
    fx: FxStore | None,
    *,
    account_id: str,
) -> dict:
    """All-time extent, from DB-side MIN/MAX/COUNT on every store (Rule 20)."""
    ledger_cov = await ledger.coverage(account_id=account_id)
    price_cov = await prices.coverage()
    out = {
        "oldest_txn": ledger_cov["oldest"],
        "newest_txn": ledger_cov["newest"],
        "txn_count": ledger_cov["txn_count"],
        "account_count": ledger_cov["account_count"],
        "instrument_count": ledger_cov["instrument_count"],
        "price_oldest": price_cov["oldest"],
        "price_newest": price_cov["newest"],
        "price_row_count": price_cov["count"],
        "priced_instrument_count": price_cov["instrument_count"],
    }
    if fx is not None:
        out["fx_pairs"] = await fx.list_pairs()
    return out
