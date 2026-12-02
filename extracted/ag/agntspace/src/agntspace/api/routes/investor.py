"""HTTP surface for the Investor subsystem.

Thin by design. Every read goes through ``build_portfolio_summary`` or a ledger
method that already owns its own aggregation — this layer resolves services off
``app.state``, validates, and translates exceptions into status codes. Business
logic living here would be a second copy of it, and the agent tool would then be
reading a different one (the exact Rule 25 failure the shared helper exists to
prevent).

List endpoints return ``{items, total, has_more}`` with ``total`` from a real
``COUNT(*)`` over the same filter as the page — never ``len(items)`` after
slicing, which is the silent-cap bug wearing a paginated disguise (Rule 20).
"""

from __future__ import annotations

import logging
from dataclasses import replace
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from agntspace.automation.remediation import annotate_remediation
from agntspace.infra.money import MoneyError, parse
from agntspace.investor.ledger import LedgerValidationError
from agntspace.investor.summary import build_portfolio_summary
from agntspace.investor.types import (
    Account,
    Instrument,
    InstrumentKind,
    InvestorTransaction,
    RecordSource,
    TxnType,
)

log = logging.getLogger(__name__)

router = APIRouter(prefix="/investor", tags=["investor"])

# Structural clamp, not a preference: a page larger than this is a client bug,
# and the true count always comes back in `total` regardless.
_MAX_LIMIT = 500  # arch:deterministic — page-size ceiling


def _svc(request: Request, name: str):
    service = getattr(request.app.state, name, None)
    if service is None:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "investor_not_wired",
                "message": (
                    "The Investor subsystem is not available on this server. "
                    "This usually means the vault is still initialising."
                ),
                "component": name,
            },
        )
    return service


class AccountIn(BaseModel):
    slug: str = ""
    display_name: str = ""
    institution: str = ""
    account_type: str = ""
    tax_regime_id: str = ""
    base_currency: str
    basis_method: str = ""
    notes: str = ""


class InstrumentIn(BaseModel):
    symbol: str = ""
    isin: str = ""
    name: str = ""
    kind: str = "equity"
    currency: str = ""
    quantity_precision: int = 4
    price_precision: int = 4
    is_benchmark: bool = False


class TransactionIn(BaseModel):
    account_id: str
    txn_type: str
    trade_date: str
    instrument_id: str = ""
    quantity: str = "0"
    unit_price: str = ""
    gross_amount: str = ""
    fees: str = "0"
    currency: str = ""
    fx_rate: str = ""
    fx_date: str = ""
    sequence_no: int = 0
    split_ratio: str = ""
    note: str = ""


class MarkIn(BaseModel):
    instrument_id: str
    price_date: str
    close: str
    currency: str = ""
    source: str = "manual"
    kind: str = "manual"
    note: str = ""


class FxRateIn(BaseModel):
    base: str
    quote: str
    rate_date: str
    rate: str
    source: str = "manual"


class SummaryQuery(BaseModel):
    as_of: str
    base_currency: str = ""
    account_id: str = ""
    top_n: int = Field(default=5, ge=1, le=50)


@router.get("/summary")
async def investor_summary(
    request: Request,
    as_of: str,
    base_currency: str = "",
    account_id: str = "",
    top_n: int = 5,
) -> dict:
    """The portfolio summary. THE shared helper — see investor/summary.py.

    ``as_of`` is required rather than defaulted to today: a portfolio value is
    meaningless without the date it is good for, and letting the server pick
    silently is how a cached answer becomes a wrong one.
    """
    try:
        return await build_portfolio_summary(
            _svc(request, "investor_ledger"),
            _svc(request, "investor_prices"),
            _svc(request, "investor_engine"),
            fx=getattr(request.app.state, "investor_fx", None),
            lots=getattr(request.app.state, "investor_lots", None),
            valuations=getattr(request.app.state, "investor_valuations", None),
            as_of=as_of,
            base_currency=base_currency or _declared_base(request),
            account_id=account_id,
            top_n=max(1, min(50, top_n)),
        )
    except MoneyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/positions")
async def list_positions(
    request: Request, account_id: str = "", as_of: str = "", include_zero: bool = False
) -> dict:
    """Open positions. Derived from the ledger, never a stored table.

    # arch:bounded-by-domain — a position count is bounded by the user's real
    # holdings; there is no limit and therefore no cap to misreport.
    """
    ledger = _svc(request, "investor_ledger")
    positions = await ledger.positions(
        account_id=account_id, as_of=as_of, include_zero=include_zero
    )
    items = [
        {
            "account_id": p.account_id,
            "instrument_id": p.instrument_id,
            "quantity": p.quantity,
            "currency": p.currency,
            "txn_count": p.txn_count,
            "first_trade_date": p.first_trade_date,
            "last_trade_date": p.last_trade_date,
        }
        for p in positions
    ]
    return {"items": items, "total": len(items), "has_more": False}


@router.get("/accounts")
async def list_accounts(request: Request, include_closed: bool = False) -> dict:
    """# arch:bounded-by-domain — bounded by the user's real institutions."""
    accounts = await _svc(request, "investor_ledger").list_accounts(
        include_closed=include_closed
    )
    items = [
        {
            "account_id": a.account_id, "slug": a.slug,
            "display_name": a.display_name, "institution": a.institution,
            "account_type": a.account_type, "tax_regime_id": a.tax_regime_id,
            "base_currency": a.base_currency, "basis_method": a.basis_method,
            "status": a.status,
        }
        for a in accounts
    ]
    return {"items": items, "total": len(items), "has_more": False}


@router.get("/instruments")
async def list_instruments(
    request: Request,
    limit: int = 200,
    offset: int = 0,
    include_benchmarks: bool = True,
) -> dict:
    page = await _svc(request, "investor_ledger").list_instruments(
        include_benchmarks=include_benchmarks,
        limit=max(1, min(_MAX_LIMIT, limit)),
        offset=max(0, offset),
    )
    return {
        "items": [
            {
                "instrument_id": i.instrument_id, "symbol": i.symbol, "isin": i.isin,
                "name": i.name, "kind": i.kind.value, "currency": i.currency,
                "quantity_precision": i.quantity_precision,
                "price_precision": i.price_precision, "is_benchmark": i.is_benchmark,
            }
            for i in page["items"]
        ],
        "total": page["total"],
        "has_more": page["has_more"],
    }


@router.get("/transactions")
async def list_transactions(
    request: Request,
    limit: int = 100,
    offset: int = 0,
    account_id: str = "",
    instrument_id: str = "",
    txn_type: str = "",
    since: str = "",
    until: str = "",
) -> dict:
    """Trades, dividends, fees and corporate actions.

    The ``total`` is a real ``COUNT(*)`` over the same filters as the page — the
    two share one clause builder in the ledger precisely so a filter cannot land
    on one side only.
    """
    page = await _svc(request, "investor_ledger").list_transactions(
        limit=max(1, min(_MAX_LIMIT, limit)),
        offset=max(0, offset),
        account_id=account_id,
        instrument_id=instrument_id,
        txn_type=txn_type,
        since=since,
        until=until,
    )
    return {
        "items": [
            {
                "txn_id": t.txn_id, "account_id": t.account_id,
                "instrument_id": t.instrument_id, "txn_type": t.txn_type.value,
                "trade_date": t.trade_date, "quantity": t.quantity,
                "unit_price": t.unit_price, "gross_amount": t.gross_amount,
                "fees": t.fees, "currency": t.currency,
                "is_external_flow": t.is_external_flow,
                "basis_status": t.basis_status.value, "note": t.note,
            }
            for t in page["items"]
        ],
        "total": page["total"],
        "has_more": page["has_more"],
    }


@router.get("/lots")
async def list_lots(request: Request, account_id: str = "", instrument_id: str = "") -> dict:
    """Open tax lots — the cost-basis audit trail.

    # arch:bounded-by-domain — bounded by real holdings and their trade history.
    """
    lots = await _svc(request, "investor_lots").list_open_lots(
        account_id=account_id, instrument_id=instrument_id
    )
    items = [
        {
            "lot_id": lot.lot_id, "account_id": lot.account_id,
            "instrument_id": lot.instrument_id, "open_date": lot.open_date,
            "qty_opened": lot.qty_opened, "qty_remaining": lot.qty_remaining,
            # NULL, not 0.00 — an unknown basis stays unknown all the way out.
            "cost_total": lot.cost_total,
            "cost_ccy": lot.cost_ccy, "basis_status": lot.basis_status,
        }
        for lot in lots
    ]
    return {
        "items": items,
        "total": len(items),
        "has_more": False,
        "unknown_basis_count": sum(1 for lot in lots if lot.cost_total is None),
    }


@router.post("/accounts")
async def create_account(request: Request, body: AccountIn) -> dict:
    ledger = _svc(request, "investor_ledger")
    try:
        account_id = await ledger.upsert_account(
            Account(
                account_id="", slug=body.slug, display_name=body.display_name,
                institution=body.institution, account_type=body.account_type,
                tax_regime_id=body.tax_regime_id, base_currency=body.base_currency,
                basis_method=body.basis_method, notes=body.notes,
            )
        )
    except LedgerValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"account_id": account_id}


@router.post("/instruments")
async def create_instrument(request: Request, body: InstrumentIn) -> dict:
    try:
        kind = InstrumentKind(body.kind)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"unknown instrument kind {body.kind!r}; one of "
            f"{sorted(k.value for k in InstrumentKind)}",
        ) from exc
    instrument_id = await _svc(request, "investor_ledger").upsert_instrument(
        Instrument(
            instrument_id="", symbol=body.symbol, isin=body.isin, name=body.name,
            kind=kind, currency=body.currency,
            quantity_precision=body.quantity_precision,
            price_precision=body.price_precision, is_benchmark=body.is_benchmark,
        )
    )
    return {"instrument_id": instrument_id}


@router.post("/transactions")
async def record_transaction(request: Request, body: TransactionIn) -> dict:
    """Record a trade, dividend, fee or corporate action.

    The product's verb is RECORD, not submit: nothing here reaches a broker, and
    there is deliberately no order-placement path.

    Recording anything re-derives lots for that account. Replay is total because
    a backdated row re-parents every later match, and there is no correct
    incremental repair.
    """
    ledger = _svc(request, "investor_ledger")
    replay = _svc(request, "investor_replay")
    try:
        txn_type = TxnType(body.txn_type)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"unknown transaction type {body.txn_type!r}; one of "
            f"{sorted(t.value for t in TxnType)}",
        ) from exc
    try:
        txn_id = await ledger.record_transaction(
            InvestorTransaction(
                txn_id="", account_id=body.account_id, txn_type=txn_type,
                trade_date=body.trade_date, instrument_id=body.instrument_id,
                quantity=body.quantity, unit_price=body.unit_price,
                gross_amount=body.gross_amount, fees=body.fees,
                currency=body.currency, fx_rate=body.fx_rate, fx_date=body.fx_date,
                sequence_no=body.sequence_no, split_ratio=body.split_ratio,
                note=body.note, source=RecordSource.MANUAL,
            )
        )
    except (LedgerValidationError, MoneyError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    result = await replay.rebuild_account(body.account_id)
    return {
        "txn_id": txn_id,
        "replay": {
            "lots_opened": result.lots_opened,
            "lots_closed": result.lots_closed,
            "consumptions": result.consumptions,
            "is_clean": result.is_clean,
            # Surfaced rather than swallowed: an oversell or an unknown-basis lot
            # is a reviewable discrepancy, not a silent one.
            "oversells": result.oversells,
            "pnl_gaps": result.pnl_gaps,
            "split_residuals": result.split_residuals,
        },
    }


@router.delete("/transactions/{txn_id}")
async def delete_transaction(request: Request, txn_id: str, account_id: str = "") -> dict:
    ledger = _svc(request, "investor_ledger")
    existing = await ledger.get_transaction(txn_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"no transaction {txn_id}")
    removed = await ledger.delete_transaction(txn_id)
    # Deleting a buy changes every subsequent lot match; a replay is mandatory.
    await _svc(request, "investor_replay").rebuild_account(
        account_id or existing.account_id
    )
    return {"deleted": removed, "txn_id": txn_id}


@router.post("/prices")
async def record_mark(request: Request, body: MarkIn) -> dict:
    """Record a manual price mark, with its date and source.

    In Phase 1 this is how a portfolio gets valued at all. A mark is not a
    lesser kind of price — a provider close is the same row with a different
    ``source``.
    """
    try:
        await _svc(request, "investor_prices").put_price(
            instrument_id=body.instrument_id, price_date=body.price_date,
            close=body.close, currency=body.currency, source=body.source,
            kind=body.kind, note=body.note,
        )
    except MoneyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "instrument_id": body.instrument_id}


@router.post("/fx-rates")
async def record_fx_rate(request: Request, body: FxRateIn) -> dict:
    try:
        await _svc(request, "investor_fx").put_rate(
            base=body.base, quote=body.quote, rate_date=body.rate_date,
            rate=body.rate, source=body.source,
        )
    except MoneyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "pair": f"{body.base.upper()}/{body.quote.upper()}"}


# ── Chart series ─────────────────────────────────────────────────────
#
# Both endpoints return the series as RECORDED, with gaps intact. Nothing here
# interpolates, forward-fills or resamples: a week with no observation is a
# week with no observation, and a smooth line drawn across it would be a
# picture of data that does not exist. The renderer decides how to show a gap;
# it never gets to decide what happened during one.


@router.get("/history")
async def valuation_history(
    request: Request,
    account_id: str = "",
    since: str = "",
    until: str = "",
    base_currency: str = "",
) -> dict:
    """Dated portfolio totals — the portfolio-value line.

    A run that could not be valued comes back as `value: null` rather than
    being dropped. That null is the honest shape: dropping it would join the
    two dates either side into one straight segment and imply a continuous
    valuation that never happened.

    # arch:bounded-by-domain — the full history IS the series; a paged value
    # chart is a different chart, not a truncated one.
    """
    # Resolve ONCE, before the first use: flows, growth and risk below all
    # read this — resolving later would hand them different bases.
    base_currency = base_currency or _declared_base(request)
    store = _svc(request, "investor_valuations")
    rows = await store.history(account_id=account_id, since=since, until=until)
    points = [{"date": date, "value": value} for date, value in rows]
    valued = [p for p in points if p["value"] is not None]
    from agntspace.investor.benchmark import (
        benchmark_for_book,
        flows_in_base,
        history_on_total_value,
    )
    from agntspace.investor.performance import DrawdownResult, growth_series
    from agntspace.investor.performance import drawdown as compute_drawdown
    from agntspace.investor.risk import build_risk_view

    series = [(p["date"], p["value"]) for p in points]

    # ── The benchmark-comparable line ────────────────────────────────
    #
    # TIME-WEIGHTED growth, never the value line: value rises when money is
    # paid in, which is not performance, and plotting that beside an index
    # turns a year of steady saving into apparent skill. The flow signs are
    # inverted from the ledger's convention inside `flows_in_base` — see the
    # module docstring; getting it wrong returns a plausible number.
    flows: list[tuple[str, float]] = []
    unconvertible = 0
    ledger = getattr(request.app.state, "investor_ledger", None)
    if ledger is not None:
        try:
            flows, unconvertible = flows_in_base(
                await ledger.external_flows(account_id=account_id),
                base_currency=base_currency,
            )
        except Exception:  # noqa: BLE001 — the value line above is what this
            # endpoint exists for; a missing growth line degrades it, not it.
            log.debug("external flows unavailable", exc_info=True)

    # The growth line runs on TOTAL value (holdings + cash), the same lift the
    # summary's TWR uses — `benchmark.history_on_total_value`, one
    # implementation so the chart and the headline figure cannot disagree
    # (Rule 25). On a holdings-only series a purchase moves money from cash into
    # holdings with no flow to offset it and reads as a gain: that is what
    # produced a 593.9% "return" on the demo book and kept this chart withheld.
    if not base_currency:
        # WITHOUT a base there is no way to add cash into the series, and
        # `history_on_total_value` returns it UNCHANGED — holdings-only, the
        # basis on which a purchase reads as a gain. Silently computing on it
        # is what put "latest 693.89" back on the page after the underlying
        # bug was fixed. Refuse and name it instead.
        unconvertible_cash = 0
        growth = growth_series([], [])
        growth = type(growth)(reason="no_base_currency")
    else:
        lifted, unconvertible_cash = await history_on_total_value(
            series, ledger=ledger,
            fx=getattr(request.app.state, "investor_fx", None),
            base=base_currency, account_id=account_id,
            # Match the valuation engine's own FX budget — see the helper's
            # docstring; a stricter one here puts holes in the derived line
            # that the value line does not have.
            fx_staleness_days=getattr(
                getattr(request.app.state, "investor_engine", None),
                "_fx_budget", None,
            ),
        )
        growth = growth_series(lifted, flows)
    # ── Drawdown, on the GROWTH line and never on value ──────────────
    #
    # A drawdown is a PERFORMANCE claim, so it has to be measured on the
    # flow-adjusted line — which is what `drawdown()`'s own docstring requires
    # of its caller, and what this route did not do. On the raw value line a
    # CONTRIBUTION sets a new peak, because paying money in raises value; every
    # later date is then measured as a fall from a high that was never earned.
    # That is not hypothetical on a real book: monthly contributions reset the
    # peak on the 4th of six consecutive months in the owner's own history, so
    # the figure being reported as "max drawdown" was really "how far below the
    # last deposit are we".
    #
    # It stayed invisible because the card only renders once a base currency is
    # set — so the wrong number was waiting behind the one-click fix the page
    # itself offers, which is the worst place for it to have been hiding.
    #
    # When the growth line is unavailable the drawdown is unavailable, and it
    # says so with the SAME reason rather than quietly falling back to the value
    # line: a refusal that degrades into a different measurement is not a
    # refusal. This is also what keeps chart and figure on one basis (Rule 25) —
    # the figure now describes the line drawn beside it.
    dd = (
        compute_drawdown(list(growth.points))
        if growth.points
        else DrawdownResult(max_drawdown=None, reason=growth.reason or "no_growth_series")
    )

    bench = await benchmark_for_book(
        ledger,
        getattr(request.app.state, "investor_prices", None),
        start_date=points[0]["date"] if points else "",
    )

    return {
        "points": points,
        "total": len(points),
        # Named so a caller can say "8 of 11 dates could be valued" instead of
        # quietly plotting 8 and implying that is all there was (Rule 20).
        "valued_count": len(valued),
        "gap_count": len(points) - len(valued),
        "drawdown": {
            # null with a reason, never 0.0 — "no data" and "never fell" are
            # different facts and a bare zero reads as the second.
            "max": dd.max_drawdown,
            "reason": dd.reason,
            "peak_date": dd.peak_date,
            "trough_date": dd.trough_date,
            "recovered": dd.recovered,
            "gaps": dd.gaps,
            "series": [{"date": d, "value": v} for d, v in dd.series],
        },
        "growth": {
            "points": [{"date": d, "value": v} for d, v in growth.points],
            "reason": growth.reason,
            "breaks": growth.breaks,
            # A growth line computed from an incomplete flow list is measuring
            # something other than what it claims, so the count is part of the
            # answer rather than a log line.
            "unconvertible_flows": unconvertible,
            # Dates whose CASH could not be converted to the base currency.
            # Those points are gaps in the line rather than holdings-only
            # substitutes, so the count belongs in the answer.
            "unconvertible_cash_dates": unconvertible_cash,
        },
        "benchmark": {
            "label": bench.label,
            "points": [{"date": d, "value": v} for d, v in bench.points],
            "reason": bench.reason,
        },
        # Risk lives HERE rather than behind its own route, and that is a
        # Rule-25 decision rather than convenience: it must be computed from
        # the SAME growth series the chart draws. A parallel route would build
        # its own, and the two would eventually disagree about the same book on
        # the same day — with the risk figures being the ones nobody would
        # think to cross-check.
        # Does this series describe ONE book?
        #
        # A valuation run whose lines reference instruments that no longer
        # exist came from a different generation of the ledger — a re-seeded
        # demo, a factory reset, a bulk re-import. Every figure derived from
        # the series then compares across that boundary: a holding vanishes
        # with no sale and the growth line reads it as a loss, attribution
        # reports it as a -100% detractor, and the risk metrics inherit both.
        #
        # Detected here, at the one place the series is assembled, so every
        # consumer gets the same warning rather than each discovering it.
        # NOT auto-repaired: deleting a user's valuation history is their
        # decision, and the runs may be the only record of what a book looked
        # like before an import.
        "coherence": await _series_coherence(request),
        "risk": build_risk_view(
            list(growth.points),
            benchmark_points=list(bench.points),
            risk_free_rate=_policy_risk_free_rate(request),
            today=(rows[-1][0] if rows else ""),
        ),
    }


@router.get("/prices/{instrument_id}/series")
async def price_series(
    request: Request, instrument_id: str, since: str = "", until: str = ""
) -> dict:
    """One instrument's recorded marks, oldest first.

    Each point keeps its `source` and `kind`, so a chart can distinguish a
    provider's close from a price the user typed. They are different kinds of
    evidence and a line that hides the difference asks for more trust than it
    has earned.

    # arch:bounded-by-domain — one instrument's own history IS the series.
    """
    rows = await _svc(request, "investor_prices").series(
        instrument_id=instrument_id, since=since, until=until
    )
    return {"instrument_id": instrument_id, "points": rows, "total": len(rows)}


# ── Market data (Phase 2) ────────────────────────────────────────────
#
# Three routes with a deliberate split: reading the CONFIGURATION is free and
# touches nothing outside this machine, so it is a plain GET. Anything that
# reaches the network — including the "cheap" liveness probe — is a POST behind
# `fetch_market_data`. A health check exempted because it is small is exactly
# how a gate becomes a formality.


class RefreshIn(BaseModel):
    fx: bool = True
    prices: bool = True
    # Empty means "whatever the live book needs", derived from the positions
    # themselves. An explicit list is for the user who wants one symbol now.
    instrument_ids: list[str] = Field(default_factory=list)
    pairs: list[str] = Field(default_factory=list)  # "USD/SEK"


@router.get("/data-sources")
async def market_data_sources(request: Request) -> dict:
    """What is connected, what it can answer, and where the gaps are.

    Reads configuration only — no provider is contacted. `gaps` names the
    capabilities nothing answers, because a capability that is merely absent
    from the matrix reads as an oversight rather than as something the user can
    act on.
    """
    market = getattr(request.app.state, "market_data", None)
    if market is None:
        # Not an error: a server booted before the provider layer, or a vault
        # whose skill config did not load. Reported as "nothing connected"
        # rather than as a 503, because that is exactly what it means for the
        # user — and the valuation still works from manual marks.
        return {
            "configured": False,
            "providers": [],
            "provider_count": 0,
            "capability_matrix": {},
            "gaps": [],
            "warnings": ["the market-data layer is not wired on this server"],
            "limits": {},
        }
    return await market.data_sources()


class ProviderCredentialIn(BaseModel):
    # "" CLEARS the stored key. Absent is not accepted — a settings call that
    # means "leave it alone" should not be a call at all.
    api_key: str


class ProviderEnableIn(BaseModel):
    enabled: bool


def _rebuild_market(request: Request) -> None:
    """Re-read the YAML and rebuild the registry so a toggle takes effect NOW.

    Without this a user enables a provider, sees it "on", refreshes, and gets
    nothing — because the registry was built at boot. A settings change that
    needs a restart to work is a settings change that reads as broken.
    """
    from agntspace.integrations.market.config import (
        build_registry,
        credential_lookup_for,
        load_market_config,
    )
    from agntspace.integrations.market.service import MarketDataService

    state = request.app.state
    config = load_market_config(getattr(state, "skills", None))
    # The app's OWN store, not a fresh one: a key written a moment ago through
    # `state.credential_store` has to be visible to the registry we build here,
    # or the provider we just configured comes back up with no credential.
    lookup = credential_lookup_for(getattr(state, "credential_store", None))
    registry = build_registry(config, credential_lookup=lookup)
    state.market_config = config
    state.market_registry = registry
    state.market_data = MarketDataService(
        registry, config,
        prices=getattr(state, "investor_prices", None),
        fx=getattr(state, "investor_fx", None),
        ledger=getattr(state, "investor_ledger", None),
        credential_lookup=lookup,
        valuation_engine=getattr(state, "investor_engine", None),
    )
    # The agent's tool holds the service object directly (Rule 25 shared path),
    # so it has to be re-pointed or the agent keeps answering from the OLD
    # registry while the page shows the new one.
    executor = getattr(state, "tool_executor", None)
    if executor is not None:
        executor._market_data = state.market_data  # noqa: SLF001


@router.post("/market/providers/{name}/credential")
async def set_provider_credential(
    request: Request, name: str, body: ProviderCredentialIn
) -> dict:
    """Store (or clear) a provider's API key in the ENCRYPTED store.

    The key never lands in `providers.yaml` — that file carries the credential
    NAME only (Rule 7). It is never echoed back either: the response says
    whether one is stored, which is the only thing a settings page needs.
    """
    market = _svc(request, "market_data")
    spec = next(
        (p for p in market.config.providers if p.name == name), None
    )
    if spec is None:
        raise HTTPException(status_code=404, detail=f"no provider named {name!r}")
    credential_name = spec.credential_name
    if not credential_name:
        raise HTTPException(
            status_code=400,
            detail=(
                f"{name} takes no API key — it declares no `auth.credential`. "
                f"Nothing to store."
            ),
        )

    from agntspace.infra.credentials import CredentialStore

    store = getattr(request.app.state, "credential_store", None) or CredentialStore.default()
    key = (body.api_key or "").strip()
    if key:
        store.set(credential_name, {"api_key": key})
    else:
        store.delete(credential_name)
    _rebuild_market(request)
    return {"provider": name, "has_credential": bool(key)}


@router.post("/market/providers/{name}/enable")
async def enable_provider(request: Request, name: str, body: ProviderEnableIn) -> dict:
    """Switch a provider on or off, by editing one line of the skill YAML.

    Refuses to enable a provider whose key is missing. The alternative — let it
    enable and fail on every fetch — turns one clear error here into a
    confusing vendor error later, at a moment when the user is asking about
    their portfolio rather than about configuration.
    """
    from agntspace.integrations.market.settings import (
        ProviderToggleError,
        set_provider_enabled,
    )

    market = _svc(request, "market_data")
    spec = next((p for p in market.config.providers if p.name == name), None)
    if spec is None:
        raise HTTPException(status_code=404, detail=f"no provider named {name!r}")
    row = next((r for r in market.catalog() if r["name"] == name), None)
    if body.enabled and row is not None and not row["ready"]:
        raise HTTPException(
            status_code=400,
            detail=(
                f"{name} needs an API key before it can be enabled. Add the key "
                f"first — enabling it without one would fail on every fetch."
            ),
        )

    settings = getattr(request.app.state, "settings", None)
    path = None
    if settings is not None:
        path = (
            Path(settings.skills_dir)
            / "investing" / "market-data" / "config" / "providers.yaml"
        )
    if path is None or not path.is_file():
        raise HTTPException(
            status_code=503,
            detail="the market-data skill config is not present in this vault",
        )

    try:
        changed = set_provider_enabled(path, name, body.enabled)
    except ProviderToggleError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    _rebuild_market(request)
    return {"provider": name, "enabled": body.enabled, "changed": changed}


class ScheduleIn(BaseModel):
    enabled: bool


@router.post("/market/schedule")
async def set_market_schedule(request: Request, body: ScheduleIn) -> dict:
    """Turn the unattended refresh on or off.

    Registers (or removes) the cron job immediately as well as editing the
    YAML, so the switch means something before the next restart. Removing on
    "off" is the half that matters: cron jobs are persisted, so a flag flipped
    without de-registering would leave the timer running with nothing in the
    config admitting it.

    A schedule still cannot fetch anything the contract has not granted — the
    handler asks for `fetch_market_data` on every tick and reports the refusal.
    Enabling this is therefore safe to do before adopting that action; it just
    will not fetch yet, and it says so.
    """
    from agntspace.integrations.market.settings import (
        ProviderToggleError,
        set_auto_refresh,
    )

    market = _svc(request, "market_data")
    settings = getattr(request.app.state, "settings", None)
    path = None
    if settings is not None:
        path = (
            Path(settings.skills_dir)
            / "investing" / "market-data" / "config" / "providers.yaml"
        )
    if path is None or not path.is_file():
        raise HTTPException(
            status_code=503,
            detail="the market-data skill config is not present in this vault",
        )
    if body.enabled and not market.config.schedule:
        raise HTTPException(
            status_code=400,
            detail=(
                "no `refresh.schedule` is set, so there is no cadence to run on. "
                "Add one to the market-data skill config first."
            ),
        )

    try:
        changed = set_auto_refresh(path, body.enabled)
    except ProviderToggleError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    _rebuild_market(request)
    config = request.app.state.market_config
    cron = getattr(request.app.state, "cron", None)
    if cron is not None:
        if config.scheduled:
            await cron.add_job(
                "market-refresh", config.schedule, "market_refresh",
                deliver_to="observations",
            )
        else:
            await cron.remove_job("market-refresh")
    return {
        "enabled": config.auto_refresh,
        "schedule": config.schedule,
        "scheduled": config.scheduled,
        "changed": changed,
    }


@router.post("/market/probe")
async def market_probe(request: Request) -> dict:
    """Liveness-check every configured provider. Reaches the network."""
    market = _svc(request, "market_data")
    return await market.data_sources(probe=True)


@router.post("/market/refresh")
async def market_refresh(request: Request, body: RefreshIn) -> dict:
    """Fetch and store current prices and FX for the live book.

    Returns the run's own honest report: what was written, what was skipped
    because we already held it, what the ceiling cut off, and every failure
    with the provider's own reason. A run that stored nothing because nothing
    is configured is reported as ``ran: false`` with the reason — never as a
    successful refresh of zero things.
    """
    market = _svc(request, "market_data")
    pairs: list[tuple[str, str]] | None = None
    if body.pairs:
        pairs = []
        for raw in body.pairs:
            base, _, quote = str(raw).partition("/")
            if not base.strip() or not quote.strip():
                raise HTTPException(
                    status_code=400,
                    detail=f"pair {raw!r} is not in BASE/QUOTE form, e.g. USD/SEK",
                )
            pairs.append((base.strip().upper(), quote.strip().upper()))
    report = await market.refresh(
        fx=body.fx,
        prices=body.prices,
        pairs=pairs,
        instrument_ids=body.instrument_ids or None,
    )
    # Rule 26 — a provider's reason code is not an explanation. `unsupported:
    # daily_close` and `not_found:NVDA` mean nothing to a reader; both become a
    # sentence plus what can be done about it, from the SAME catalog /pipeline
    # and /logs read, so one failure never gets two different answers.
    catalog = getattr(request.app.state, "remediation_catalog", None)
    for leg in ("fx", "prices"):
        rows = (report.get(leg) or {}).get("failures") or []
        annotate_remediation(
            rows, catalog, signal_keys=("error",), error_keys=("error",)
        )
    return report


@router.post("/accounts/{account_id}/replay")
async def replay_account(request: Request, account_id: str) -> dict:
    """Rebuild tax lots for one account from its full transaction history.

    Exposed because the discrepancies it reports (oversells, unknown-basis lots,
    split residuals) are the user's to review, and because a replay is the repair
    for any lot state that has drifted.
    """
    result = await _svc(request, "investor_replay").rebuild_account(account_id)
    return {
        "account_id": account_id,
        "txns_replayed": result.txns_replayed,
        "lots_opened": result.lots_opened,
        "lots_closed": result.lots_closed,
        "consumptions": result.consumptions,
        "unknown_basis_lots": result.unknown_basis_lots,
        "is_clean": result.is_clean,
        "oversells": result.oversells,
        "pnl_gaps": result.pnl_gaps,
        "split_residuals": result.split_residuals,
    }

# ── Decision journal ─────────────────────────────────────────────────
#
# Thin, like the rest of this module. Every refusal the store makes
# (`ThesisValidationError`) becomes a 400 carrying the store's own sentence, so
# the user reads WHY it was refused rather than a generic validation error — the
# refusal is the feature, and swallowing its wording would waste it.


class ThesisIn(BaseModel):
    instrument_id: str
    rationale: str
    title: str = ""
    body_md: str = ""
    account_id: str = ""
    opened_date: str = ""
    txn_id: str = ""


class FalsifierIn(BaseModel):
    thesis_id: str
    statement: str
    cadence_days: int = 90


class ReviewIn(BaseModel):
    thesis_id: str
    verdict: str
    rationale: str
    review_date: str = ""


class FalsifierMarkIn(BaseModel):
    status: str = "tripped"
    rationale: str
    note: str = ""
    checked_on: str = ""


class ReviseIn(BaseModel):
    thesis_id: str
    body_md: str
    rationale: str
    title: str = ""


async def _snapshot(request: Request) -> dict:
    """A valuation snapshot to stamp on a journal entry.

    Fail-open: an unavailable valuation must never block writing down the
    reasoning, because the reasoning is the part that cannot be reconstructed
    later. A missing snapshot costs context; a missing rationale costs the
    entry's whole purpose.
    """
    ledger = getattr(request.app.state, "investor_ledger", None)
    engine = getattr(request.app.state, "investor_engine", None)
    if ledger is None or engine is None:
        return {}
    try:
        from agntspace.infra.timezone import local_today

        body = await build_portfolio_summary(
            ledger,
            getattr(request.app.state, "investor_prices", None),
            engine,
            fx=getattr(request.app.state, "investor_fx", None),
            lots=getattr(request.app.state, "investor_lots", None),
            valuations=getattr(request.app.state, "investor_valuations", None),
            as_of=local_today(),
        )
        value = body.get("value") or {}
        return {
            "as_of": body.get("as_of", ""),
            "value": value.get("amount"),
            "currency": value.get("currency", ""),
            "is_partial": value.get("is_partial", False),
        }
    except Exception:  # noqa: BLE001 — never block the journal
        log.debug("thesis snapshot unavailable (non-fatal)", exc_info=True)
        return {}


async def _mirror_thesis(request: Request, thesis_id: str) -> None:
    """Materialise the markdown mirror and fold the thesis into the graph.

    Called after every journal write. Both halves are fail-soft: a mirror or
    graph problem must never lose the user's reasoning, which is already
    committed to SQL by the time we get here. But they ARE called — a mirror
    with no caller is a feature that exists only in its own tests.
    """
    store = getattr(request.app.state, "investor_thesis", None)
    if store is None:
        return
    try:
        from agntspace.investor.storage import materialize_theses

        await materialize_theses(
            store,
            getattr(request.app.state, "writer", None),
            vault_dir=getattr(
                getattr(request.app.state, "vault", None), "vault_dir", "."
            ),
        )
    except Exception:  # noqa: BLE001
        log.debug("investor: thesis mirror failed (non-fatal)", exc_info=True)

    graph = getattr(request.app.state, "knowledge_graph", None)
    ledger = getattr(request.app.state, "investor_ledger", None)
    if graph is None or ledger is None:
        return
    try:
        from agntspace.investor.graph_fold import emit_thesis_facts

        thesis = await store.get_thesis(thesis_id)
        if thesis is None:
            return
        instrument = await ledger.get_instrument(thesis.instrument_id)
        emit_thesis_facts(graph, thesis, instrument)
    except Exception:  # noqa: BLE001
        log.debug("investor: thesis graph fold failed (non-fatal)", exc_info=True)


@router.get("/theses")
async def list_theses(
    request: Request,
    instrument_id: str = "",
    status: str = "",
    limit: int = 50,
    offset: int = 0,
) -> dict:
    store = _svc(request, "investor_thesis")
    page = await store.list_theses(
        instrument_id=instrument_id, status=status,
        limit=max(1, min(_MAX_LIMIT, limit)), offset=max(0, offset),
    )
    items = []
    for thesis in page["items"]:
        items.append({
            "thesis_id": thesis.thesis_id,
            "instrument_id": thesis.instrument_id,
            "account_id": thesis.account_id,
            "title": thesis.title,
            "body_md": thesis.body_md,
            "status": thesis.status,
            "opened_date": thesis.opened_date,
            "closed_date": thesis.closed_date,
            "falsifiers": [
                {
                    "falsifier_id": f.falsifier_id,
                    "statement": f.statement,
                    "status": f.status,
                    "cadence_days": f.cadence_days,
                    "last_checked": f.last_checked,
                    "tripped_at": f.tripped_at,
                }
                for f in await store.list_falsifiers(thesis_id=thesis.thesis_id)
            ],
        })
    return {"items": items, "total": page["total"], "has_more": page["has_more"]}


@router.get("/theses/{thesis_id}/entries")
async def list_thesis_entries(request: Request, thesis_id: str) -> dict:
    """The immutable journal for one thesis, oldest first.

    # arch:bounded-by-domain — one thesis's full history IS the artefact; a
    # paged decision journal is a different, less useful document.
    """
    entries = await _svc(request, "investor_thesis").list_entries(thesis_id=thesis_id)
    items = [
        {
            "entry_id": e.entry_id, "entry_date": e.entry_date, "kind": e.kind,
            "rationale": e.rationale, "verdict": e.verdict,
            "valuation_snapshot": e.valuation_snapshot,
            "txn_id": e.txn_id, "falsifier_id": e.falsifier_id,
        }
        for e in entries
    ]
    return {"items": items, "total": len(items), "has_more": False}


@router.get("/attention")
async def thesis_attention(request: Request, today: str = "") -> dict:
    """Tripped falsifiers + reviews now due.

    # arch:bounded-by-domain — the queue is bounded by the user's own theses.
    """
    from agntspace.infra.timezone import local_today

    return await _svc(request, "investor_thesis").attention(
        today=today or local_today()
    )


@router.post("/theses")
async def create_thesis(request: Request, body: ThesisIn) -> dict:
    from agntspace.investor.thesis import ThesisValidationError

    try:
        thesis_id = await _svc(request, "investor_thesis").create_thesis(
            instrument_id=body.instrument_id, rationale=body.rationale,
            title=body.title, body_md=body.body_md, account_id=body.account_id,
            opened_date=body.opened_date, txn_id=body.txn_id,
            valuation_snapshot=await _snapshot(request),
        )
    except ThesisValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    await _mirror_thesis(request, thesis_id)
    return {"thesis_id": thesis_id}


@router.post("/theses/falsifiers")
async def add_falsifier(request: Request, body: FalsifierIn) -> dict:
    from agntspace.investor.thesis import ThesisValidationError

    try:
        falsifier_id = await _svc(request, "investor_thesis").add_falsifier(
            thesis_id=body.thesis_id, statement=body.statement,
            cadence_days=body.cadence_days,
        )
    except ThesisValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"falsifier_id": falsifier_id}


@router.post("/theses/falsifiers/{falsifier_id}/mark")
async def mark_falsifier(
    request: Request, falsifier_id: str, body: FalsifierMarkIn
) -> dict:
    from agntspace.investor.thesis import ThesisValidationError

    try:
        entry_id = await _svc(request, "investor_thesis").mark_falsifier(
            falsifier_id=falsifier_id, status=body.status,
            rationale=body.rationale, note=body.note, checked_on=body.checked_on,
        )
    except ThesisValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "entry_id": entry_id,
        # Said out loud so no surface presents this as a sell signal.
        "note": (
            "Recorded. A tripped falsifier says a stated reason no longer "
            "holds; it does not sell anything and is not a recommendation."
        ),
    }


@router.post("/theses/review")
async def review_thesis(request: Request, body: ReviewIn) -> dict:
    """Three exits — still_holds / revise / falsified. There is no dismiss."""
    from agntspace.investor.thesis import ThesisValidationError

    try:
        entry_id = await _svc(request, "investor_thesis").record_review(
            thesis_id=body.thesis_id, verdict=body.verdict,
            rationale=body.rationale, review_date=body.review_date,
            valuation_snapshot=await _snapshot(request),
        )
    except ThesisValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    await _mirror_thesis(request, body.thesis_id)
    return {"entry_id": entry_id, "verdict": body.verdict}


@router.post("/theses/revise")
async def revise_thesis(request: Request, body: ReviseIn) -> dict:
    from agntspace.investor.thesis import ThesisValidationError

    try:
        entry_id = await _svc(request, "investor_thesis").revise_body(
            thesis_id=body.thesis_id, body_md=body.body_md,
            rationale=body.rationale, title=body.title,
        )
    except ThesisValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    await _mirror_thesis(request, body.thesis_id)
    return {"entry_id": entry_id}


# ── Research: find it, confirm it, then look at it ───────────────────
#
# The three routes behind "I just want to analyse AMD". They exist because the
# module could previously only be TOLD what an instrument was — a blank form
# with a symbol box — so the first thing a user did on this page was type
# reference data the vendor already knows, and get no confirmation they had
# typed the right listing.


class InstrumentSearchIn(BaseModel):
    query: str = ""


@router.post("/instruments/search")
async def search_instruments(request: Request, body: InstrumentSearchIn) -> dict:
    """Resolve a typed symbol to the listings that could be meant.

    POST rather than GET, following `/market/probe`: it reaches a third party
    and can spend metered quota, and a "free" read is exactly the kind of
    exception that turns the `fetch_market_data` gate into a formality.

    Returns CANDIDATES, plural, always — even for an exact ticker match. AMD is
    listed in several venues in several currencies, and silently picking one
    would attach the user's ledger to a security they do not own. The confirm
    step is the product, not a speed bump.
    """
    market = _svc(request, "market_data")
    result = await market.instrument_search(body.query)

    # Rule 26 — `unsupported: instrument_search` is a reason code, not an
    # explanation. Same catalog every other investor failure reads from, so
    # "no provider is configured to answer this" gets ONE wording app-wide
    # and arrives with the button that fixes it.
    if not result.get("ok"):
        rows = [{"error": result.get("error", "")}]
        annotate_remediation(
            rows,
            getattr(request.app.state, "remediation_catalog", None),
            signal_keys=("error",),
            error_keys=("error",),
        )
        result["remediation"] = rows[0]
    return result


class AdoptInstrumentIn(BaseModel):
    """A candidate the user has LOOKED AT and confirmed.

    The fields are echoed back from the search result rather than re-fetched,
    so what gets written is exactly what was on the card the user approved —
    not whatever the vendor happens to return on a second call.
    """

    symbol: str
    name: str = ""
    isin: str = ""
    currency: str = ""
    kind: str = "equity"
    exchange: str = ""


@router.post("/instruments/adopt")
async def adopt_instrument(request: Request, body: AdoptInstrumentIn) -> dict:
    """Create the instrument the user just confirmed.

    Deliberately separate from `POST /instruments`: that one takes whatever it
    is given, this one records something a human verified against a named
    source. Idempotent on symbol — adopting AMD twice returns the existing
    instrument rather than creating a second one the ledger would then have to
    reconcile.
    """
    symbol = (body.symbol or "").strip().upper()
    if not symbol:
        raise HTTPException(status_code=400, detail="a symbol is required")
    try:
        kind = InstrumentKind(body.kind)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"unknown instrument kind {body.kind!r}; one of "
            f"{sorted(k.value for k in InstrumentKind)}",
        ) from exc

    ledger = _svc(request, "investor_ledger")
    page = await ledger.list_instruments(limit=_MAX_LIMIT)
    for existing in page["items"]:
        if (existing.symbol or "").strip().upper() != symbol:
            continue

        # ENRICH the row we already have, filling only what is BLANK.
        #
        # A symbol can pre-exist as a bare stub — created by an import, a
        # hand-typed trade, or the old add-instrument form, which asked for a
        # ticker and nothing else. Returning that stub untouched is what made
        # confirming "AMD / Advanced Micro Devices Inc / NASDAQ / USD" produce a
        # page headed "AMD" with no name and no currency: the user supplied the
        # identity and we discarded it.
        #
        # Blanks only, never an overwrite. Anything already recorded is the
        # user's own answer — possibly deliberately different from the vendor's
        # (a local name, a different listing's currency) — and a "helpful"
        # correction that silently replaces it is the product overruling them.
        patch = {
            "name": body.name.strip(),
            "isin": body.isin.strip(),
            "currency": (body.currency or "").strip().upper(),
        }
        filled = {
            field: value for field, value in patch.items()
            if value and not (getattr(existing, field, "") or "").strip()
        }
        if filled:
            await ledger.upsert_instrument(
                replace(existing, **filled)
            )
        return {
            "instrument_id": existing.instrument_id,
            "symbol": existing.symbol,
            "created": False,
            "enriched": sorted(filled),
            "note": (
                "You already track this symbol — filled in "
                f"{', '.join(sorted(filled))} and opening it."
                if filled
                else "You already track this symbol; opening the one you have."
            ),
        }

    instrument_id = await ledger.upsert_instrument(
        Instrument(
            instrument_id="", symbol=symbol, isin=body.isin.strip(),
            name=body.name.strip(), kind=kind,
            currency=(body.currency or "").strip().upper(),
        )
    )
    return {"instrument_id": instrument_id, "symbol": symbol, "created": True}


class PruneValuationsIn(BaseModel):
    """Remove valuation runs that reference instruments which no longer exist.

    ``dry_run`` DEFAULTS TO TRUE, following the finance-retype precedent. This
    deletes a record of what the book looked like at a past moment — it cannot
    be recomputed, because the prices and holdings behind it are gone — so the
    reporting path is the one you get unless you deliberately ask otherwise.
    """

    dry_run: bool = True


@router.post("/valuations/prune-incoherent")
async def prune_incoherent_valuations(
    request: Request, body: PruneValuationsIn,
) -> dict:
    """Preview (default) or remove valuation runs from an earlier ledger.

    A run whose lines reference deleted instruments came from a previous
    generation of the book — a re-seed, a factory reset, a bulk re-import.
    Keeping them makes every derived figure compare across that boundary;
    removing them shortens the history to one coherent book.

    Neither is obviously right, which is exactly why this reports first. A
    valuation run is the only record of what a portfolio was worth on a day
    that has passed; unlike almost everything else in this module it cannot be
    rebuilt from the ledger.
    """
    db = getattr(request.app.state, "investor_db", None)
    db_read = getattr(request.app.state, "investor_db_read", None) or db
    if db is None:
        raise HTTPException(status_code=503, detail="investor db not ready")

    try:
        async with db_read.execute(
            "SELECT DISTINCT instrument_id FROM investor_valuation_lines"
        ) as cur:
            in_lines = {r[0] for r in await cur.fetchall()}
        async with db_read.execute(
            "SELECT instrument_id FROM investor_instruments"
        ) as cur:
            known = {r[0] for r in await cur.fetchall()}
    except Exception:  # noqa: BLE001 — a vault that has never valued anything
        # has no table yet. That is "nothing to prune", not a server error.
        log.debug("prune: valuation tables unavailable", exc_info=True)
        return {
            "dry_run": body.dry_run,
            "affected_runs": 0,
            "note": "No valuations have been stored yet, so there is nothing to prune.",
        }
    orphans = sorted(in_lines - known)
    if not orphans:
        return {
            "dry_run": body.dry_run,
            "affected_runs": 0,
            "note": "Every stored valuation references live instruments.",
        }

    placeholders = ",".join("?" * len(orphans))
    async with db_read.execute(
        f"SELECT DISTINCT valuation_id FROM investor_valuation_lines "
        f"WHERE instrument_id IN ({placeholders})",
        tuple(orphans),
    ) as cur:
        doomed = [r[0] for r in await cur.fetchall()]

    # What the user is actually giving up, stated in the terms they think in:
    # dates, not row counts. "32 runs" means nothing; "your history would start
    # on 2026-08-03 instead of 2026-01-05" is the decision.
    async with db_read.execute(
        "SELECT MIN(valuation_date) a, MAX(valuation_date) b FROM investor_valuations"
    ) as cur:
        before = await cur.fetchone()
    keep_placeholders = ",".join("?" * len(doomed)) if doomed else "''"
    async with db_read.execute(
        f"SELECT MIN(valuation_date) a, MAX(valuation_date) b, COUNT(*) n "
        f"FROM investor_valuations WHERE valuation_id NOT IN ({keep_placeholders})",
        tuple(doomed),
    ) as cur:
        after = await cur.fetchone()

    preview = {
        "dry_run": body.dry_run,
        "affected_runs": len(doomed),
        "orphan_instruments": len(orphans),
        "history_now": {"first": before["a"], "last": before["b"]},
        "history_after": {
            "first": after["a"], "last": after["b"], "runs_remaining": int(after["n"] or 0),
        },
        # The note is written from the MEASURED outcome, not the assumed one.
        # The first draft always said "your history would start at X instead of
        # Y" — and on the real book the answer was "2026-01-05 instead of
        # 2026-01-05", because the coherent runs already cover the whole range.
        # A sentence describing a cost that is not being paid is worse than no
        # sentence: it argues against an action the user should probably take.
        "coverage_unchanged": before["a"] == after["a"] and before["b"] == after["b"],
        "note": (
            (
                f"{len(doomed)} run(s) would be removed and your date coverage "
                f"would NOT change — {after['n']} coherent run(s) already span "
                f"{after['a']} to {after['b']}. You would lose duplicate "
                f"valuations from an earlier version of the book, not history."
            )
            if before["a"] == after["a"] and before["b"] == after["b"]
            else (
                f"{len(doomed)} run(s) would be removed. Your history would then "
                f"start at {after['a'] or 'nothing'} instead of {before['a']}. "
                f"A valuation cannot be recomputed — the prices and holdings "
                f"behind it are gone — so this is not reversible."
            )
        ),
    }
    if body.dry_run:
        preview["applied"] = False
        return preview

    async with db.execute("BEGIN"):
        pass
    await db.execute(
        f"DELETE FROM investor_valuation_lines WHERE valuation_id IN ({keep_placeholders})",
        tuple(doomed),
    )
    await db.execute(
        f"DELETE FROM investor_valuations WHERE valuation_id IN ({keep_placeholders})",
        tuple(doomed),
    )
    await db.commit()

    # `activity_logger` is the name main.py assigns. Reading `activity` here
    # returned None on every call, so the guard below never ran and the ONE
    # irreversible action in this module deleted valuation history with no
    # audit trail at all — the failure mode `test_app_state_names` exists to
    # catch, because a wrong attribute name raises nothing.
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        # Rule 13: a user action the agent must know happened. Losing history
        # silently would leave every later reading of the book unexplained.
        try:
            activity.log(
                category="investor",
                action="valuations_pruned",
                summary=f"Removed {len(doomed)} valuation run(s) from an earlier ledger",
                details=preview,
                importance="high",
            )
        except Exception:  # noqa: BLE001 — the delete already happened
            log.debug("prune activity log failed", exc_info=True)

    preview["applied"] = True
    return preview


@router.get("/attribution")
async def return_attribution(
    request: Request, since: str, as_of: str, base_currency: str = "",
) -> dict:
    """Which holdings drove the return between two dates.

    Contribution SUBTRACTS money paid in over the period. Buying more of
    something raises its value without contributing return, and every naive
    attribution names whatever you bought most as your best performer — the
    same "value moved, performance did not" trap that produced a 593.9% chart
    and a -18.2% drawdown on this book.

    # arch:bounded-by-domain — one row per holding the user actually has.
    """
    from agntspace.investor.attribution import build_attribution

    ledger = _svc(request, "investor_ledger")
    store = _svc(request, "investor_valuations")
    if not base_currency:
        base_currency = _declared_base(request) or await _modal_account_currency(ledger)

    start_run = await store.latest(on_or_before=since)
    end_run = await store.latest(on_or_before=as_of)

    # No run at or before `since` usually means the window opens BEFORE the
    # book does — asking for year-to-date on a book that started on 5 January.
    # Clamp to the earliest run rather than refusing: the response echoes the
    # dates actually used and the panel renders those, so the period is never
    # misreported. Third time today this exact boundary has bitten (TTM with no
    # period; YTD in the risk table) — a window earlier than the history is a
    # normal state, not an error.
    if start_run is None:
        rows_hist = await store.history()
        if rows_hist:
            start_run = await store.latest(on_or_before=rows_hist[0][0])

    if start_run is None or end_run is None:
        return {
            "rows": [],
            "refusal": "no_valuation",
            "note": (
                "There are no stored valuations to compare. They are written "
                "when the portfolio summary runs, so open the book at two "
                "different dates and this fills in."
            ),
        }

    # Per-INSTRUMENT flows: what was paid into (or taken out of) each holding
    # inside the window. `external_flows` is portfolio-level — money crossing
    # the boundary — and is the wrong question here.
    page = await ledger.list_transactions(
        limit=_MAX_LIMIT, since=start_run.valuation_date, until=end_run.valuation_date
    )
    flows: dict[str, Any] = {}
    skipped_fx = 0
    for txn in page["items"]:
        if not txn.instrument_id or txn.txn_type.value not in ("buy", "sell"):
            continue
        # A flow in another currency needs a rate to be comparable with a
        # base-currency value. Rather than convert at today's rate — inventing
        # a historical one — it is SKIPPED and counted, so the residual carries
        # it instead of a silently wrong contribution.
        if (txn.currency or "").upper() != (base_currency or "").upper():
            skipped_fx += 1
            continue
        amount = parse(txn.gross_amount or "0")
        signed = amount if txn.txn_type.value == "buy" else -amount
        flows[txn.instrument_id] = parse(
            str(flows.get(txn.instrument_id, "0"))
        ) + signed

    labels: dict[str, str] = {}
    try:
        from agntspace.investor.summary import _instrument_labels

        labels = await _instrument_labels(ledger)
    except Exception:  # noqa: BLE001 — a real id beats an invented name
        log.debug("attribution: labels unavailable", exc_info=True)

    if start_run.valuation_id == end_run.valuation_id:
        return {
            "rows": [],
            "refusal": "single_valuation",
            "note": (
                f"Only one valuation ({start_run.valuation_date}) falls in this "
                f"window, so there is no period to attribute across."
            ),
        }

    view = build_attribution(
        start_lines=start_run.lines,
        end_lines=end_run.lines,
        start_total=getattr(start_run.total, "amount", ""),
        end_total=getattr(end_run.total, "amount", ""),
        flows_by_instrument={k: str(v) for k, v in flows.items()},
        labels=labels,
        start_date=start_run.valuation_date,
        end_date=end_run.valuation_date,
    )
    if skipped_fx:
        view.setdefault("residual_causes", []).append(
            f"{skipped_fx} trade(s) in another currency were not converted, so "
            f"their effect sits in the residual rather than in a row"
        )
    return view


@router.get("/income")
async def dividend_income(
    request: Request, as_of: str, horizon_days: int = 180,
) -> dict:
    """Dividends received, and announced payments a holding entitles you to.

    Two different kinds of number, computed separately and labelled differently:
    RECEIVED is a fact from the ledger; UPCOMING is a projection built only from
    dividends a provider has actually declared. Nothing is extrapolated — a
    company that cut its dividend last week would still be projected at the old
    rate by any "yield x 4" approach, and the figure would look exactly as
    authoritative as a real one.

    # arch:bounded-by-domain — bounded by the user's real holdings and a date
    # horizon, both of which are their own data.
    """
    from agntspace.investor.income import build_income_view

    ledger = _svc(request, "investor_ledger")
    page = await ledger.list_transactions(limit=_MAX_LIMIT, txn_type="dividend")
    positions = await ledger.positions(as_of=as_of, include_zero=False)

    labels: dict[str, str] = {}
    try:
        from agntspace.investor.summary import _instrument_labels

        labels = await _instrument_labels(ledger)
    except Exception:  # noqa: BLE001 — a real id beats an invented name
        log.debug("income: labels unavailable", exc_info=True)

    # Announced dividends come from whatever answers the `dividends` capability.
    # With nothing configured this stays None and the view reports
    # `has_announced_source: false` — an empty upcoming list must not read as
    # "this book pays nothing", which is a claim about the holdings rather than
    # about our configuration.
    announced: dict[str, list] | None = None
    market = getattr(request.app.state, "market_data", None)
    if market is not None and hasattr(market, "dividends"):
        announced = {}
        instruments = await ledger.list_instruments(limit=_MAX_LIMIT)
        by_id = {i.instrument_id: i for i in instruments["items"]}
        for pos in positions:
            inst = by_id.get(pos.instrument_id)
            if inst is None or not inst.symbol:
                continue
            try:
                result = await market.dividends(inst.symbol)
            except Exception:  # noqa: BLE001 — one bad symbol must not kill the view
                log.debug("income: dividends fetch failed", exc_info=True)
                continue
            # MarketDataService returns MarketResult, whose ok property also
            # requires provenance. Dividend events are its data, not a dict envelope.
            if result.ok:
                announced[pos.instrument_id] = result.data or []
        if not announced:
            announced = None

    return build_income_view(
        dividend_txns=page["items"],
        positions=positions,
        announced=announced,
        labels=labels,
        today=as_of,
        horizon_days=max(1, min(730, horizon_days)),
    )


@router.get("/allocation-drift")
async def allocation_drift(request: Request, as_of: str, base_currency: str = "") -> dict:
    """The whole book against the target mix in the policy.

    Portfolio-level by construction: drift needs every position aggregated by
    class, which is why it is NOT a per-position verdict signal. Two signals
    for it were briefly declared in the per-position rules file and never
    emitted, because that engine is handed one holding and would have had to
    guess at a whole-book fact.

    # arch:bounded-by-domain — one row per declared target class, and the
    # target list is the user's own short document.
    """
    from agntspace.investor.drift import build_allocation_drift
    from agntspace.investor.policy import load_policy

    ledger = _svc(request, "investor_ledger")
    if not base_currency:
        base_currency = _declared_base(request) or await _modal_account_currency(ledger)
    run = await _svc(request, "investor_engine").value(
        as_of=as_of, base_currency=base_currency
    )
    page = await ledger.list_instruments(limit=_MAX_LIMIT)
    kinds = {i.instrument_id: i.kind.value for i in page["items"]}

    raw = load_policy(getattr(request.app.state, "skills", None))
    sections = raw.get("sections") or {}
    return build_allocation_drift(
        policy={"targets": sections.get("targets") or []},
        valuation_run=run,
        instrument_kinds=kinds,
        class_map=raw.get("asset_classes") or {},
    )


@router.get("/watchlist")
async def list_watchlist(request: Request, as_of: str) -> dict:
    """Instruments you track but do not own.

    This existed as a per-instrument BOOLEAN (`position.watchlist`) with no
    list behind it, which meant an instrument you added to research was
    reachable only by typing its URL — the state was computed, rendered on the
    detail page, and unreachable from anywhere you would actually look. A
    capability with no surface is not a shipped capability.

    Derived from the ledger rather than stored as a flag: "not owned" is a fact
    about the positions, and a separate is_watchlist column would immediately
    start disagreeing with them the first time someone bought one.
    """
    ledger = _svc(request, "investor_ledger")
    page = await ledger.list_instruments(limit=_MAX_LIMIT, include_benchmarks=False)
    positions = await ledger.positions(as_of=as_of, include_zero=False)
    held = {p.instrument_id for p in positions}

    # A benchmark is excluded above: it is tracked machinery for comparison,
    # not something the user is considering buying, and listing it here would
    # make the watchlist read as noise on day one.
    items = [
        {
            "instrument_id": i.instrument_id,
            "symbol": i.symbol,
            "name": i.name,
            "currency": i.currency,
            "kind": i.kind.value,
        }
        for i in page["items"]
        if i.instrument_id not in held
    ]
    items.sort(key=lambda r: (r["symbol"] or r["name"] or "").upper())
    # A true count over the filtered set, not the page size (Rule 20).
    return {"items": items, "total": len(items), "has_more": False}


@router.get("/instruments/{instrument_id}/research")
async def instrument_research(
    request: Request, instrument_id: str, as_of: str, base_currency: str = "",
) -> dict:
    """Everything the instrument dashboard shows, from ONE helper (Rule 25).

    Does NOT reach the network: the page must open instantly and must not spend
    a metered quota on every render. `POST .../research/refresh` is the
    explicit, gated fetch.
    """
    return await _research_view(
        request, instrument_id, as_of=as_of, base_currency=base_currency, fetch=False,
    )


class ResearchRefreshIn(BaseModel):
    """The instrument travels in the BODY, and that is a gating requirement.

    `_find_action` matches contract actions with a plain `startswith` and has
    no placeholder support, so `/instruments/{id}/research/refresh` could only
    ever inherit the `/instruments` prefix — silently taking `financial_entry`,
    the gate that means "write down a money fact you already know", for a call
    that reaches a third party and can spend metered quota. A static path is
    what makes the correct gate expressible.
    """

    instrument_id: str
    as_of: str
    base_currency: str = ""


@router.post("/research/refresh")
async def refresh_instrument_research(request: Request, body: ResearchRefreshIn) -> dict:
    """The same view, with a live fundamentals fetch. Gated, and it can spend."""
    return await _research_view(
        request, body.instrument_id, as_of=body.as_of,
        base_currency=body.base_currency, fetch=True,
    )


async def _series_coherence(request: Request) -> dict:
    """Whether the stored valuations describe one continuous book.

    Reports; never repairs. A run referencing a deleted instrument is evidence
    the ledger was rebuilt under it, and which runs to keep is a judgement
    about the user's own history rather than a cleanup a route may perform.
    """
    db = getattr(request.app.state, "investor_db_read", None) or getattr(
        request.app.state, "investor_db", None
    )
    if db is None:
        return {"checked": False}
    try:
        async with db.execute(
            "SELECT DISTINCT instrument_id FROM investor_valuation_lines"
        ) as cur:
            in_lines = {r[0] for r in await cur.fetchall()}
        async with db.execute("SELECT instrument_id FROM investor_instruments") as cur:
            known = {r[0] for r in await cur.fetchall()}
        orphans = sorted(in_lines - known)
        if not orphans:
            return {"checked": True, "coherent": True, "orphan_instruments": 0}
        async with db.execute(
            "SELECT COUNT(DISTINCT valuation_id) FROM investor_valuation_lines "
            f"WHERE instrument_id IN ({','.join('?' * len(orphans))})",
            tuple(orphans),
        ) as cur:
            row = await cur.fetchone()
        affected = int(row[0]) if row else 0
        return {
            "checked": True,
            "coherent": False,
            "orphan_instruments": len(orphans),
            "affected_runs": affected,
            "note": (
                f"{affected} stored valuation(s) reference {len(orphans)} "
                f"instrument(s) that no longer exist, so this series spans more "
                f"than one generation of the ledger. Returns, drawdown and "
                f"attribution across that boundary compare different books — a "
                f"holding that vanished with no sale reads as a loss. Nothing "
                f"has been changed: which history to keep is your call."
            ),
        }
    except Exception:  # noqa: BLE001 — a health check must not break the page,
        # and a vault that has never valued anything has no table to read.
        log.debug("series coherence check failed", exc_info=True)
        return {"checked": False}


def _policy_risk_free_rate(request: Request) -> float | None:
    """The user's own risk-free rate, or None.

    NO default. Assuming zero flatters every Sharpe in a positive-rate world
    and guessing "about 4%" is worse — the ratio is simply not computed, and
    the view says why. Accepts "4", "4%" or "0.04": a rate written three ways
    by three people is one the product should read rather than reject.
    """
    from agntspace.investor.policy import load_policy

    raw = load_policy(getattr(request.app.state, "skills", None))
    value = str(raw.get("risk_free_rate") or "").strip().replace("%", "")
    if not value:
        return None
    try:
        rate = float(value)
    except ValueError:
        log.debug("policy risk_free_rate unparseable: %r", value)
        return None
    # A rate above 1 was written as a percentage. 0.04 and 4 are both plausible
    # and mean the same thing; a 400% risk-free rate is not.
    return rate / 100 if rate > 1 else rate


def _declared_base(request: Request) -> str:
    """The base currency the user declared in valuation.yaml, or "".

    Consulted BEFORE the account-majority guess at every site that resolves a
    default base: a declared base is the user's own decision, so it wins
    outright — including over an account tie, which is exactly the case the
    guess cannot answer (measured live: one SEK + one USD account → "" → every
    roll-up and return figure refused with no_base_currency until the user
    passed a base by hand on every view).
    """
    engine = getattr(request.app.state, "investor_engine", None)
    return getattr(engine, "declared_base_currency", "") or ""


async def _modal_account_currency(ledger: Any) -> str:
    """The currency most of the user's accounts are denominated in.

    Deliberately derived from the user's own accounts rather than defaulted to
    a hard-coded one: a product that guesses "USD" for a Swedish book is making
    a decision it has no basis for. Returns "" when the accounts genuinely
    disagree with no majority, which lets the valuation refuse rather than pick.
    (A base the user DECLARED is not a guess — callers check `_declared_base`
    first.)
    """
    try:
        accounts = await ledger.list_accounts()
    except Exception:  # noqa: BLE001 — a base we cannot derive is "", never a guess
        log.debug("account currency scan failed (non-fatal)", exc_info=True)
        return ""
    tally: dict[str, int] = {}
    for account in accounts:
        ccy = (getattr(account, "base_currency", "") or "").upper()
        if ccy:
            tally[ccy] = tally.get(ccy, 0) + 1
    if not tally:
        return ""
    best = max(tally.items(), key=lambda kv: kv[1])
    return best[0]


async def _research_view(
    request: Request, instrument_id: str, *, as_of: str, base_currency: str, fetch: bool,
) -> dict:
    from agntspace.investor.policy import load_policy
    from agntspace.investor.research import build_instrument_research

    ledger = _svc(request, "investor_ledger")
    instrument = await ledger.get_instrument(instrument_id)
    if instrument is None:
        raise HTTPException(status_code=404, detail=f"no instrument {instrument_id}")

    # A book whose accounts are all in SEK has an obvious base, and valuing
    # with none produces an honest-but-useless refusal: no value, no weight,
    # and therefore no way to check the user's own max-position rule. The
    # portfolio page already defaults this from the accounts; deriving it HERE
    # too means the agent sees the same weight the page does, rather than the
    # page quietly having a number the agent lacks (Rule 25).
    #
    # A genuinely mixed book still refuses, which is correct — there is no
    # honest way to sum SEK and USD without a rate the user has not supplied.
    if not base_currency:
        base_currency = _declared_base(request) or await _modal_account_currency(ledger)

    # The SAME valuation run the portfolio page uses. A per-instrument page
    # with its own denominator would eventually disagree with the portfolio
    # page about what percentage of the book this is — and that number is
    # exactly what the user's max-position rule is checked against.
    run = await _svc(request, "investor_engine").value(
        as_of=as_of, base_currency=base_currency,
    )
    view = await build_instrument_research(
        instrument=instrument,
        valuation_run=run,
        ledger=ledger,
        thesis_store=getattr(request.app.state, "investor_thesis", None),
        market=getattr(request.app.state, "market_data", None),
        fundamentals_store=getattr(request.app.state, "investor_fundamentals", None),
        skill_loader=getattr(request.app.state, "skills", None),
        policy=load_policy(getattr(request.app.state, "skills", None)),
        as_of=as_of,
        fetch_fundamentals=fetch,
    )

    # Rule 26 — the card was rendering the provider's raw reason code and the
    # internal endpoint URL ("no_dated_rows: https://.../ratios-ttm: no row
    # carried 'date'"). That is a reason code, not an explanation, and the URL
    # is a detail about OUR configuration that the reader cannot act on. Route
    # it through the same catalog every other investor failure reads, so one
    # failure gets one wording everywhere.
    fundamentals = view.get("fundamentals") or {}
    if not fundamentals.get("ok") and fundamentals.get("reason") != "not_requested":
        rows = [{"error": fundamentals.get("error", "")}]
        annotate_remediation(
            rows,
            getattr(request.app.state, "remediation_catalog", None),
            signal_keys=("error",),
            error_keys=("error",),
        )
        fundamentals["remediation"] = rows[0]
    return view


class ThesisDraftIn(BaseModel):
    instrument_id: str
    as_of: str
    base_currency: str = ""


@router.post("/thesis/draft")
async def draft_instrument_thesis(request: Request, body: ThesisDraftIn) -> dict:
    """Draft a thesis + falsifiers for the user to approve, edit or reject.

    Writes NOTHING. The draft is a proposal; persisting it is a separate,
    explicit action (`POST /thesis/accept`). A draft that saved itself would be
    the product putting words in the user's mouth and then quoting them back as
    their own reasoning months later.

    Reaches the LLM and (via the research view) may reach a market-data
    provider, which is why it is gated on `fetch_market_data` rather than on a
    write action.
    """
    from agntspace.investor.draft import DraftError, draft_thesis, load_drafting_config

    view = await _research_view(
        request, body.instrument_id, as_of=body.as_of,
        base_currency=body.base_currency, fetch=True,
    )
    try:
        draft = await draft_thesis(
            llm=getattr(request.app.state, "llm", None),
            config=load_drafting_config(getattr(request.app.state, "skills", None)),
            instrument=view["instrument"],
            fundamentals=view["fundamentals"],
            position=view["position"],
        )
    except DraftError as exc:
        # A refusal with its reason, not a 500 and not an empty draft. The two
        # real causes need different actions from the user (connect a provider
        # vs. retry), so the message says which.
        raise HTTPException(
            status_code=422,
            detail={"error": "draft_refused", "message": str(exc)},
        ) from exc
    return {"draft": draft, "instrument": view["instrument"]}


class ThesisAcceptIn(BaseModel):
    """What the user actually approved — echoed back from the card they read.

    Deliberately NOT a draft id pointing at server-side state: the user may
    have edited any line before clicking, and saving a stored draft would
    persist the version they rejected. What is written is what was on screen.
    """

    instrument_id: str
    title: str = ""
    summary: str
    drivers: list[str] = []
    risks: list[str] = []
    falsifiers: list[dict] = []
    #: False when the user rewrote it — then it is THEIR thesis, not a draft.
    agent_authored: bool = True


@router.post("/thesis/accept")
async def accept_instrument_thesis(request: Request, body: ThesisAcceptIn) -> dict:
    """Persist an approved draft, marked with who actually wrote it."""
    store = _svc(request, "investor_thesis")
    if not body.summary.strip():
        raise HTTPException(status_code=400, detail="a thesis needs a rationale")

    author = "agent" if body.agent_authored else "user"
    body_md = _render_thesis_md(body)
    thesis_id = await store.create_thesis(
        instrument_id=body.instrument_id,
        rationale=body.summary.strip(),
        title=body.title.strip(),
        body_md=body_md,
        author=author,
    )

    saved = 0
    for raw in body.falsifiers:
        statement = str(raw.get("statement") or "").strip()
        if not statement:
            continue
        await store.add_falsifier(
            thesis_id=thesis_id,
            statement=statement,
            cadence_days=int(raw.get("cadence_days") or 90),
            author=author,
            metric=str(raw.get("metric") or ""),
            comparator=str(raw.get("comparator") or ""),
            threshold=str(raw.get("threshold") or ""),
        )
        saved += 1

    return {"thesis_id": thesis_id, "falsifiers": saved, "author": author}


def _render_thesis_md(body: ThesisAcceptIn) -> str:
    """The journal body. Prose, because a thesis is read years later by a human.

    Drivers and risks become SECTIONS rather than structured columns: the
    value of a thesis is in re-reading it, and a form-shaped record is one
    people stop filling in by the second entry.
    """
    parts = [body.summary.strip()]
    if body.drivers:
        bullets = "\n".join(f"- {d}" for d in body.drivers if d.strip())
        parts.append("## What has to keep being true\n" + bullets)
    if body.risks:
        bullets = "\n".join(f"- {r}" for r in body.risks if r.strip())
        parts.append("## What would break it\n" + bullets)
    return "\n\n".join(parts)


@router.get("/policy")
async def investment_policy(request: Request) -> dict:
    """The user's own policy. Read-only here — it is edited as skill YAML.

    # arch:bounded-by-domain — one document with a fixed section vocabulary.
    """
    from agntspace.investor.policy import load_policy

    return load_policy(getattr(request.app.state, "skills", None))


# ── the seeded example book ──────────────────────────────────────────
#
# A fresh vault seeds one at boot (see main.py). These exist so it can be
# SEEN as example data and REMOVED — which is the pair of properties that
# makes shipping invented financial rows defensible at all (Rule 16).


@router.get("/demo")
async def demo_status(request: Request) -> dict:
    """Whether the example book is present.

    # arch:bounded-by-domain — one boolean and a sentence.
    """
    from agntspace.investor.demo import DEMO_MARKER, is_demo_present

    ledger = getattr(request.app.state, "investor_ledger", None)
    present = await is_demo_present(ledger) if ledger is not None else False
    return {
        "present": present,
        "marker": DEMO_MARKER,
        "note": (
            "Some rows in this book are EXAMPLE DATA seeded on first run. They "
            "are not your records. Remove them whenever you like — your own "
            "entries are untouched."
            if present
            else ""
        ),
    }


@router.delete("/demo")
async def remove_demo(request: Request) -> dict:
    """Delete exactly the marked example rows.

    Membership is decided by the marker, never by a date range or a guess at
    which rows look like examples — so a user who has already begun recording
    real trades can clear the example without risking their own data.
    """
    from agntspace.investor.demo import remove_demo_book

    ledger = _svc(request, "investor_ledger")
    result = await remove_demo_book(
        ledger,
        prices=getattr(request.app.state, "investor_prices", None),
        thesis=getattr(request.app.state, "investor_thesis", None),
        replay=getattr(request.app.state, "investor_replay", None),
    )
    return result


@router.post("/demo")
async def restore_demo(request: Request) -> dict:
    """Put the example book back.

    Removal writes a sentinel so boot never silently resurrects the example —
    correct, and it left removal as a ONE-WAY DOOR: a user who cleared the demo
    to look at an empty page had no way back from any surface. An action that
    cannot be undone should be a deliberate one, and this is the undo.

    Seeding here is explicitly requested, so it clears the sentinel: that file
    exists to stop the demo returning by ACCIDENT, not to stop the user asking
    for it. Still refuses when marked rows are already present, because the
    seeder is idempotent by refusal rather than by merge — a second run would
    otherwise double every position.
    """
    from agntspace.investor.demo import seed_demo_book

    ledger = _svc(request, "investor_ledger")
    result = await seed_demo_book(
        ledger=ledger,
        prices=_svc(request, "investor_prices"),
        fx=_svc(request, "investor_fx"),
        thesis=getattr(request.app.state, "investor_thesis", None),
        replay=getattr(request.app.state, "investor_replay", None),
        engine=getattr(request.app.state, "investor_engine", None),
        valuations=getattr(request.app.state, "investor_valuations", None),
    )
    if result.get("seeded") is False:
        # Not an error — but it must not read as "restored" either.
        return result

    settings = getattr(request.app.state, "settings", None)
    if settings is not None:
        sentinel = settings.vault_dir / "system" / ".investor-demo-seeded"
        try:
            sentinel.parent.mkdir(parents=True, exist_ok=True)
            sentinel.write_text("restored via /api/investor/demo\n", encoding="utf-8")
        except OSError:
            # The rows landed; a missing sentinel only risks a re-seed attempt
            # at next boot, which the marker check already refuses.
            log.warning("could not write the demo sentinel", exc_info=True)
    return result


# ── Transaction import ───────────────────────────────────────────────
#
# Two endpoints on purpose, and the split is the feature: `preview` writes
# nothing and reports exactly what a commit would do, `commit` writes only
# what a preview showed. A single "import" button that parsed and wrote in one
# step would give the user no place to see that 3 of their 40 rows were
# refused, or that the file was read with the wrong date format.


class ImportPreviewBody(BaseModel):
    account_id: str
    content: str
    source: str = ""


@router.post("/import/preview")
async def preview_transaction_import(
    request: Request, body: ImportPreviewBody,
) -> dict:
    """Parse a broker CSV and report what would happen. WRITES NOTHING."""
    importer = _make_importer(request)
    preview = await importer.preview(
        body.content, account_id=body.account_id, source=body.source,
    )
    return preview.as_dict()


@router.post("/import/commit")
async def commit_transaction_import(
    request: Request, body: ImportPreviewBody,
) -> dict:
    """Re-parse the same content and write the importable rows.

    The content is re-parsed rather than a preview id being cached, so what is
    written is derived from the file the caller is holding right now. Caching
    a preview would let a stale one commit rows the user never saw — and the
    parse is cheap next to the ledger writes.

    Duplicate protection is re-checked per row inside `commit`, so two
    overlapping imports of one file cannot both write it.
    """
    importer = _make_importer(request)
    preview = await importer.preview(
        body.content, account_id=body.account_id, source=body.source,
    )
    if preview.fatal:
        raise HTTPException(status_code=400, detail=preview.fatal)
    result = await importer.commit(preview)
    return {**result, "preview": preview.as_dict()}


def _make_importer(request: Request):
    from agntspace.investor.import_csv import TransactionImporter

    skills = getattr(request.app.state, "skills", None)
    config: dict = {}
    if skills is not None:
        try:
            config = skills.load_skill_config_file(
                "transaction-import", "mapping.yaml",
            ) or {}
        except Exception:  # noqa: BLE001 — an unreadable config is not a crash
            log.debug("import mapping config unavailable", exc_info=True)
    return TransactionImporter(
        ledger=_svc(request, "investor_ledger"), config=config,
    )


# ── Realised-gain / tax-year export ──────────────────────────────────
#
# GET, because it computes nothing and changes nothing — it reads the
# consumption trail the lot engine already wrote. Recomputing realised gains
# here would create a second answer to a question the ledger has answered,
# and the two would diverge on the first backdated correction.


@router.get("/tax-report")
async def tax_report(
    request: Request,
    year: str = "",
    since: str = "",
    until: str = "",
    account_id: str = "",
    fmt: str = "json",
) -> Any:
    """Realised disposals for a tax year, as JSON or CSV.

    # arch:bounded-by-domain — one year of a personal book's disposals is the
    # whole answer; a paged tax report is not a tax report.
    """
    from fastapi.responses import PlainTextResponse

    from agntspace.investor.tax_export import build_tax_report, to_csv

    report = await build_tax_report(
        lots=_svc(request, "investor_lots"),
        ledger=_svc(request, "investor_ledger"),
        year=year, since=since, until=until, account_id=account_id,
    )
    if fmt.lower() == "csv":
        # NOT `year or f"{since}_{until}" or "all"` — an f-string is always
        # truthy (empty inputs still yield "_"), so the "all" arm was dead
        # and a full-history download came out as `realised-gains-_.csv`.
        stamp = year or (f"{since}_{until}" if (since or until) else "all")
        return PlainTextResponse(
            to_csv(report),
            media_type="text/csv",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="realised-gains-{stamp}.csv"'
                ),
            },
        )
    return report.as_dict()
