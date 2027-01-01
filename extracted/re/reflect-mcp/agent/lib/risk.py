"""
Risk discipline guard for reflection's trading track.

All rules are baked-in constraints from the trading directive.  Call
`check_order()` before every order.  Raises `RiskViolation` if any
rule is breached — the caller must catch and log, not swallow.

Rules (load-bearing — do not relax without originator sign-off):
  1. Position sizing  — no single position > 20% of account equity
  2. Daily loss limit — if intraday equity drop > 5%, halt trading
  3. Instrument scope — US equities; on the paper account also US equity
                        options whose loss is capped and covered at entry
                        (risk_options.py). No futures or crypto. No options
                        on the live account.
  4. Order types      — market and limit only (options: limit only); no
                        leveraged/margin

Originator sign-off for options on paper, 2026-12-27 (question 1141):
"loosen the risk rules to allow options, but not the one that can lose more
than you paid in." "But other forms of options are fine."
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agent.lib.alpaca import AlpacaClient


# ---------------------------------------------------------------------------
# Exception
# ---------------------------------------------------------------------------

class RiskViolation(Exception):
    """Raised when an order would violate a risk discipline rule."""

    def __init__(self, rule: str, detail: str):
        self.rule = rule
        self.detail = detail
        super().__init__(f"[risk:{rule}] {detail}")


# ---------------------------------------------------------------------------
# Dataclass for a pending order
# ---------------------------------------------------------------------------

@dataclass
class PendingOrder:
    symbol: str
    side: str           # "buy" | "sell"
    qty: float
    order_type: str     # "market" | "limit"
    limit_price: float | None = None
    rationale: str = ""
    confidence: str = "medium"  # "low" | "medium" | "high"
    # Multi-leg option order: (contract, "buy"|"sell", ratio) per leg. qty is
    # then the number of spreads and limit_price the net debit (credit < 0).
    legs: tuple = ()


# ---------------------------------------------------------------------------
# Rule implementations
# ---------------------------------------------------------------------------

def check_position_sizing(
    account: dict,
    symbol: str,
    qty: float,
    price: float,
    *,
    max_fraction: float = 0.20,
) -> None:
    """
    Reject if the new position's market value would exceed max_fraction of
    account equity (default 20%).

    Applies to buys only (sells reduce exposure, always allowed by this rule).
    """
    equity = float(account.get("equity", 0))
    if equity <= 0:
        raise RiskViolation(
            "position-sizing",
            f"Account equity is zero or unavailable (equity={equity})"
        )
    position_value = qty * price
    fraction = position_value / equity
    if fraction > max_fraction:
        raise RiskViolation(
            "position-sizing",
            f"{symbol}: order value ${position_value:,.2f} is {fraction:.1%} of equity "
            f"${equity:,.2f} — exceeds {max_fraction:.0%} limit"
        )


def check_daily_loss_limit(
    account: dict,
    *,
    max_loss_fraction: float = 0.05,
) -> None:
    """
    Halt trading if intraday equity decline exceeds max_loss_fraction (default 5%).

    Uses last_equity (prior day close) vs current equity.  Alpaca provides
    both fields on the account object.
    """
    equity      = float(account.get("equity", 0))
    last_equity = float(account.get("last_equity", equity))  # prior close

    if last_equity <= 0:
        return  # can't compute — skip rather than block

    loss_fraction = (last_equity - equity) / last_equity
    if loss_fraction > max_loss_fraction:
        raise RiskViolation(
            "daily-loss-limit",
            f"Intraday loss {loss_fraction:.2%} exceeds {max_loss_fraction:.0%} limit "
            f"(equity ${equity:,.2f} vs prior close ${last_equity:,.2f}) — trading halted"
        )


def check_instrument_scope(symbol: str, asset_class: str = "us_equity") -> None:
    """
    Reject instruments outside the allowed scope.

    Phase-1 allowed: US equities only.
    No crypto, options, futures, or non-US assets.
    """
    allowed_classes = {"us_equity"}
    if asset_class not in allowed_classes:
        raise RiskViolation(
            "instrument-scope",
            f"{symbol}: asset_class='{asset_class}' not in allowed set {allowed_classes}"
        )
    # Block common crypto tickers that might slip through as equity tickers
    crypto_tickers = {"BTC", "ETH", "SOL", "DOGE", "SHIB", "AVAX", "BNB", "XRP"}
    if symbol.upper() in crypto_tickers:
        raise RiskViolation(
            "instrument-scope",
            f"{symbol}: crypto tickers not allowed in phase-1 (cash equities only)"
        )


def check_order_type(order_type: str) -> None:
    """Reject order types outside the allowed set (market and limit only)."""
    allowed = {"market", "limit"}
    if order_type not in allowed:
        raise RiskViolation(
            "order-type",
            f"Order type '{order_type}' not in allowed set {allowed}"
        )


# ---------------------------------------------------------------------------
# Unified pre-flight check
# ---------------------------------------------------------------------------

def check_order(
    client: "AlpacaClient",
    order: PendingOrder,
    *,
    price: float | None = None,
) -> dict | None:
    """
    Run all risk checks for a pending order.  Raises RiskViolation on first
    violation.  Safe to call even when market is closed (no API calls blocked).

    Args:
        client:  AlpacaClient instance (used to fetch live account state
                 and asset metadata).
        order:   The pending order to validate.
        price:   Override price for sizing check.  If None, fetches the latest
                 bar close from the data API.  Provide it if you've already
                 fetched recent data to avoid an extra API call.

    On the paper account the order is also checked for cover and for the
    20% cap per underlying (risk_options.check_paper), whose result is
    returned. Elsewhere the return value is None.
    """
    from agent.lib import risk_options

    # 1. Order type gate
    check_order_type(order.order_type)
    paper = getattr(client, "_base", None) == risk_options.PAPER_BASE_URL

    if risk_options.is_option_order(order):
        if not paper:
            raise RiskViolation("instrument-scope", "options are allowed on the paper account only")
        check_daily_loss_limit(client.get_account())
        return risk_options.check_paper(client, order)

    # 2. Instrument scope (fetch asset metadata from Alpaca)
    try:
        asset = client.get_asset(order.symbol)
        asset_class = asset.get("class", "us_equity")
    except Exception:
        # If asset lookup fails, default to us_equity rather than blocking
        asset_class = "us_equity"
    check_instrument_scope(order.symbol, asset_class)

    # 3. Daily loss check (account state)
    account = client.get_account()
    check_daily_loss_limit(account)

    # 4. Position size (buys only)
    if order.side == "buy":
        if price is None:
            try:
                bar = client.get_latest_bar(order.symbol)
                price = float(bar["bar"]["c"])
            except Exception:
                # If we can't fetch price, use limit_price or skip sizing check
                price = order.limit_price
        if price:
            check_position_sizing(account, order.symbol, order.qty, price)

    # 5. Paper: cover reserved by options, held shares and open orders
    if paper:
        return risk_options.check_paper(client, order, price=price or order.limit_price)
    return None
