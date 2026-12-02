"""Everything the instrument dashboard shows, assembled once.

THE shared helper for one holding (Rule 25), the sibling of
`summary.build_portfolio_summary` for the whole book: the route, the agent tool
and the ambient prompt block all read this, so the weight on screen and the
weight the agent says out loud cannot disagree.

**The weight is computed from the same valuation run the portfolio page uses.**
That is not an optimisation. A per-instrument page that derived its own
denominator would eventually disagree with the portfolio page about what
percentage of the book a position is — and since the user's own max-position
rule is checked against exactly that number, the two pages would render
different verdicts for the same holding on the same day. One run, one
denominator, one answer.

**A missing panel is a stated gap, never an empty one.** Fundamentals arrive
only if the user has connected a provider that answers them; with none
connected the panel reports that no source is configured, alongside the button
that fixes it. Rendering a blank card would say "this company has no ratios",
which is a claim about the company rather than about our configuration.
"""

from __future__ import annotations

import logging
from dataclasses import asdict
from typing import TYPE_CHECKING, Any

from agntspace.infra.money import fmt, fmt_money, fmt_qty, parse
from agntspace.investor.verdict import build_position_verdict, load_verdict_rules

if TYPE_CHECKING:
    from collections.abc import Mapping

log = logging.getLogger(__name__)

__all__ = ["build_instrument_research"]


def _pct_of(value: str, total: str) -> str:
    """Percent of book as a decimal string, or "" when it cannot be computed.

    Empty rather than "0": a position whose weight is unknown and a position
    that is genuinely 0% of the book are different facts, and the verdict
    engine treats them differently — one is unchecked, the other complies.
    """
    try:
        t = parse(total or "0")
        if not t:
            return ""
        return fmt(parse(value or "0") / t * parse("100"), precision=4)
    except Exception:  # noqa: BLE001 — an uncomputable weight is "", never 0
        log.debug("weight computation failed (non-fatal)", exc_info=True)
        return ""


async def build_instrument_research(
    *,
    instrument: Any,
    valuation_run: Any,
    ledger: Any,
    thesis_store: Any = None,
    market: Any = None,
    fundamentals_store: Any = None,
    skill_loader: Any = None,
    policy: Mapping[str, Any] | None = None,
    as_of: str,
    fetch_fundamentals: bool = False,
) -> dict:
    """Assemble one instrument's research view.

    ``fetch_fundamentals`` is OFF by default and the reason is quota, not
    caution: a page that reaches a metered third party on every render burns a
    free tier in an afternoon. The route turns it on for an explicit refresh.
    """
    instrument_id = getattr(instrument, "instrument_id", "") or ""

    # ── Position, from the SAME run the portfolio page valued ────────────
    lines = [
        ln for ln in (getattr(valuation_run, "lines", None) or [])
        if getattr(ln, "instrument_id", "") == instrument_id
    ]
    total = getattr(getattr(valuation_run, "total", None), "amount", "") or ""

    # A holding split across accounts is ONE position to a sizing rule — the
    # user's "no more than 15% of the book" does not reset per broker.
    #
    # `fmt_qty` and `fmt_money` rather than a bare `fmt`: a quantity carries the
    # INSTRUMENT's precision (0 for most equities, 8 for crypto) and an amount
    # carries the CURRENCY's. Formatting a fractional share at a currency's two
    # places silently truncates it.
    base_ccy = getattr(valuation_run, "base_currency", "") or ""
    quantity = fmt_qty(
        sum((parse(ln.quantity or "0") for ln in lines), parse("0")),
        precision=int(getattr(instrument, "quantity_precision", 4) or 4),
    )
    priced = [ln for ln in lines if getattr(ln, "status", "") != "unpriced"]
    has_price = bool(priced) if lines else False
    value = (
        fmt_money(sum((parse(ln.value_base or "0") for ln in lines), parse("0")), base_ccy)
        if base_ccy else ""
    )

    unrealized = (
        fmt_money(
            sum((parse(ln.unrealized_base or "0") for ln in priced), parse("0")),
            base_ccy,
        )
        if priced and base_ccy else ""
    )

    position = {
        "held": bool(lines),
        "quantity": quantity if lines else "0",
        "value": value if has_price else "",
        "unrealized": unrealized,
        "currency": base_ccy,
        "weight_pct": _pct_of(value, total) if has_price else "",
        "has_price": has_price,
        "accounts": sorted({getattr(ln, "account_id", "") for ln in lines if getattr(ln, "account_id", "")}),
        "last_price": (priced[0].price if priced else ""),
        "last_price_date": (priced[0].price_date if priced else ""),
        "last_price_note": (
            f"{priced[0].price} on {priced[0].price_date}" if priced
            else "none recorded"
        ),
        # A position with no trades at all is a WATCHLIST entry — the user is
        # researching it, not holding it. Making that a first-class state is
        # what lets "analyse AMD before I buy" have a home on this page.
        "watchlist": not lines,
    }

    # ── Thesis + falsifiers ──────────────────────────────────────────────
    thesis: dict | None = None
    falsifiers: list[dict] = []
    if thesis_store is not None:
        try:
            # Ordered opened_date DESC by the store, so the first is the
            # current one. Taking the newest rather than filtering on status
            # keeps a CLOSED thesis visible: "you sold out of this in March and
            # wrote why" is exactly what someone re-considering a name needs to
            # read, and hiding it would let them re-buy a mistake they had
            # already documented.
            page = await thesis_store.list_theses(instrument_id=instrument_id, limit=1)
            items = page.get("items") or []
            if items:
                thesis = asdict(items[0])
                rows = await thesis_store.list_falsifiers(
                    thesis_id=thesis.get("thesis_id", "")
                )
                falsifiers = [asdict(f) for f in rows]
        except Exception:  # noqa: BLE001 — a thesis read failure must not blank the page
            log.debug("thesis read failed for %s (non-fatal)", instrument_id, exc_info=True)

    # ── Fundamentals: stored, freshly fetched, or absent-with-a-reason ───
    #
    # The STORE is consulted first even when not fetching, so the page shows
    # the last known figures instead of an empty panel on every visit — and so
    # the verdict can evaluate a structured falsifier without anyone spending
    # quota to re-read a quarterly filing that has not changed.
    fundamentals: dict = {"ok": False, "reason": "not_requested", "metrics": {}}
    if fundamentals_store is not None:
        try:
            stored = await fundamentals_store.latest(instrument_id)
            if stored:
                fundamentals = stored
        except Exception:  # noqa: BLE001 — a store read must not blank the page
            log.debug("fundamentals store read failed", exc_info=True)

    if fetch_fundamentals and market is not None:
        symbol = getattr(instrument, "symbol", "") or ""
        if not symbol:
            fundamentals = {
                "ok": False, "reason": "no_symbol", "metrics": {},
                "detail": "This instrument has no ticker, so no provider can be asked.",
            }
        else:
            try:
                fetched = await market.fundamentals(symbol)
                if fetched.get("ok"):
                    fundamentals = fetched
                    # Keep it. Without this the falsifier watch has nothing to
                    # read and can only ever report `skipped_unmeasurable` —
                    # it is forbidden from fetching on its own, deliberately.
                    if fundamentals_store is not None:
                        try:
                            await fundamentals_store.put(
                                instrument_id=instrument_id,
                                as_of=str(fetched.get("as_of") or ""),
                                metrics=dict(fetched.get("metrics") or {}),
                                provider=str(
                                    (fetched.get("provenance") or {}).get("provider") or ""
                                ),
                            )
                        except Exception:  # noqa: BLE001 — a failed store is not a failed fetch
                            log.debug("fundamentals store write failed", exc_info=True)
                elif not fundamentals.get("ok"):
                    # A FAILED fetch must not erase what we already had. The
                    # stored snapshot is still the best available truth, and
                    # replacing it with an error would make a rate limit look
                    # like the company reporting nothing.
                    fundamentals = fetched
            except Exception as exc:  # noqa: BLE001
                log.debug("fundamentals fetch failed (non-fatal)", exc_info=True)
                fundamentals = {
                    "ok": False, "reason": "fetch_failed", "metrics": {},
                    "error": f"{type(exc).__name__}: {exc}",
                }

    # ── Verdict: the user's own rules, applied ───────────────────────────
    #
    # Fundamentals are passed ONLY when the fetch actually succeeded. Handing
    # the engine an empty metric map from a failed fetch would let a structured
    # falsifier read as "not measurable" when the truth is "we did not look" —
    # both produce a caveat, but they are different caveats and the user can
    # act on only one of them.
    verdict = build_position_verdict(
        rules=load_verdict_rules(skill_loader),
        policy=policy or {},
        thesis=thesis,
        falsifiers=falsifiers,
        position=position,
        fundamentals=fundamentals if fundamentals.get("ok") else None,
        today=as_of,
    )

    return {
        "instrument": {
            "instrument_id": instrument_id,
            "symbol": getattr(instrument, "symbol", "") or "",
            "name": getattr(instrument, "name", "") or "",
            "isin": getattr(instrument, "isin", "") or "",
            "currency": getattr(instrument, "currency", "") or "",
            "kind": getattr(getattr(instrument, "kind", None), "value", "") or "",
        },
        "position": position,
        "thesis": thesis,
        "falsifiers": falsifiers,
        "fundamentals": fundamentals,
        "verdict": verdict,
        "as_of": as_of,
    }
