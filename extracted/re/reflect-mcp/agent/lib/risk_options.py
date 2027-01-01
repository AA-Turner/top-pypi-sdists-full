# @scry.entry
# id: code.trading-risk-options~27657046
# kind: code
# status: active
# weight: 0.7
# tags: ["trading", "scope:trading", "risk", "topic:risk", "options", "topic:options", "paper-trading", "topic:paper-trading"]
# summary: >
#   The risk checks for the Alpaca paper account, called by check_order() in
#   agent/lib/risk.py. Allows a US equity option order only when its worst-case
#   loss is computed and covered by cash or shares at entry, keeps one share or
#   dollar from covering two positions, and applies the 20% cap per underlying
#   to shares, premium and cover together. Refuses uncovered calls and puts,
#   mixed expiries, adjusted contracts, market orders on options and short
#   share sales. Also: covered call, cash-secured put, debit spread, credit
#   spread, iron condor, naked option, max loss, assignment.
# rationale: >
#   The originator allowed options on paper only where the account can never
#   lose more than it has put up.
# applies: >
#   placing a paper option order, changing what option structures are
#   allowed, debugging an options-cover or short-shares refusal
# seeded_questions:
#   - "Which option orders may the paper account place?"
#   - "options worst case loss cover check"
# @scry.entry.end
"""Paper-account risk checks: options must be covered, one cover per position.

The originator, 2026-12-27: "loosen the risk rules to allow options, but not
the one that can lose more than you paid in." And: "But other forms of
options are fine."
"""

from __future__ import annotations

import re
from collections import defaultdict
from typing import TYPE_CHECKING

from agent.lib.risk import PendingOrder, RiskViolation

if TYPE_CHECKING:
    from agent.lib.alpaca import AlpacaClient

PAPER_BASE_URL = "https://paper-api.alpaca.markets"
MAX_FRACTION = 0.20
# OCC symbol. Adjusted contracts have a digit in the root and do not match.
OCC = re.compile(r"^[A-Z]{1,6}\d{6}[CP]\d{8}$")


def is_option_order(order: PendingOrder) -> bool:
    return bool(order.legs) or bool(OCC.match(order.symbol.upper()))


def is_option_row(row: dict) -> bool:
    """True for an Alpaca position or order that involves an option."""
    return (row.get("asset_class") == "us_option" or row.get("order_class") == "mleg"
            or bool(OCC.match(row.get("symbol") or "")))


def _contract(client, symbol: str) -> dict:
    try:
        c = client.get_option_contract(symbol)
        out = dict(underlying=c["underlying_symbol"], expiry=c["expiration_date"],
                   type=c["type"], strike=float(c["strike_price"]))
        size = float(c["size"])
    except Exception as e:
        raise RiskViolation("options-cover", f"{symbol}: cannot read the contract ({e})")
    if size != 100 or out["type"] not in ("call", "put"):
        raise RiskViolation("options-cover", f"{symbol}: not a standard 100-share contract")
    return out


def _order_legs(order: PendingOrder) -> list[tuple[str, str, int]]:
    """The order as (contract, side, signed contracts)."""
    if order.order_type != "limit" or order.limit_price is None:
        raise RiskViolation("order-type", "option orders must be limit orders: "
                            "the worst case is unknown at market")
    if order.qty < 1 or order.qty != int(order.qty):
        raise RiskViolation("options-cover", f"contracts must be a whole number, got {order.qty}")
    legs = order.legs or ((order.symbol, order.side, 1),)
    if order.legs and not 2 <= len(legs) <= 4:
        raise RiskViolation("options-cover", "a multi-leg order has 2 to 4 legs")
    if not order.legs and order.limit_price <= 0:
        raise RiskViolation("order-type", "premium must be above zero")
    out = []
    for symbol, side, ratio in legs:
        symbol = symbol.upper()
        if side not in ("buy", "sell") or ratio < 1 or ratio != int(ratio) or not OCC.match(symbol):
            raise RiskViolation("options-cover", f"bad leg: {side} {ratio} {symbol}")
        out.append((symbol, side, int(order.qty * ratio) * (1 if side == "buy" else -1)))
    if len({s for s, _, _ in out}) != len(out):
        raise RiskViolation("options-cover", "a contract appears in two legs")
    return out


def cover_needed(holdings: dict[str, int], contracts: dict[str, dict]) -> dict[str, tuple[int, float]]:
    """
    {underlying: (shares, cash)} that must be set aside for these option
    holdings (contract symbol -> signed contracts). Each expiry is covered on
    its own, so a later long leg never covers an earlier short one. Uncovered
    short calls take shares, lowest strike first; what is left of each expiry
    takes cash equal to its worst loss at expiry.
    """
    groups: dict[tuple[str, str], list] = defaultdict(list)
    for symbol, qty in holdings.items():
        if qty:
            c = contracts[symbol]
            groups[(c["underlying"], c["expiry"])].append([c["type"], c["strike"], qty])
    need: dict[str, tuple[int, float]] = {}
    for (underlying, _), legs in groups.items():
        lots = max(0, -sum(q for t, _, q in legs if t == "call"))
        left = lots
        for leg in sorted((l for l in legs if l[0] == "call" and l[2] < 0), key=lambda l: l[1]):
            take = min(left, -leg[2])
            leg[2] += take
            left -= take

        def payoff(price):
            return sum(q * max(price - k if t == "call" else k - price, 0) for t, k, q in legs)

        # Net calls are now >= 0, so the minimum is at zero or at a strike.
        worst = min(payoff(p) for p in [0.0] + [k for _, k, _ in legs])
        shares, cash = need.get(underlying, (0, 0.0))
        need[underlying] = (shares + lots * 100, cash + max(0.0, -worst) * 100)
    return need


def check_paper(client: "AlpacaClient", order: PendingOrder, *, price: float | None = None) -> dict:
    """
    Cover and 20% cap checks on the account as it would be after this order.
    Returns the underlying, option_max_loss (premium paid plus cash set aside
    for it), cash_reserved (all underlyings) and shares_reserved.
    """
    account = client.get_account()
    equity, cash = float(account.get("equity", 0)), float(account.get("cash", 0))
    positions = client.get_positions()
    open_orders = client.get_orders(status="open", limit=500)
    options = is_option_order(order)

    # One open order at a time once options are involved: pending legs can
    # neither cover each other nor spend the same cash twice.
    if options and open_orders:
        raise RiskViolation("options-cover", "no option order while another order is open")
    if any(is_option_row(o) for o in open_orders):
        raise RiskViolation("options-cover", "no order while an option order is open")

    holdings: dict[str, int] = {}
    premium: dict[str, float] = defaultdict(float)
    shares: dict[str, float] = defaultdict(float)
    share_value: dict[str, float] = defaultdict(float)
    contracts: dict[str, dict] = {}
    for p in positions:
        symbol = p["symbol"]
        if is_option_row(p):
            if not OCC.match(symbol):
                raise RiskViolation("options-cover", f"{symbol}: unrecognised option position")
            contracts[symbol] = _contract(client, symbol)
            holdings[symbol] = int(float(p["qty"]))
            premium[contracts[symbol]["underlying"]] += float(p["cost_basis"])
        else:
            shares[symbol] += float(p["qty"])
            share_value[symbol] += float(p["market_value"])

    open_cost = 0.0  # cash already committed to open share buys
    open_value: dict[str, float] = defaultdict(float)
    open_sold: dict[str, float] = defaultdict(float)
    for o in open_orders:
        symbol, qty = o["symbol"], float(o.get("qty") or 0)
        if o["side"] == "sell":
            open_sold[symbol] += qty
        elif o.get("limit_price") and qty:
            open_cost += qty * float(o["limit_price"])
            open_value[symbol] += qty * float(o["limit_price"])
        else:
            raise RiskViolation("options-cover", f"{symbol}: an open buy has no known cost")

    before = cover_needed(holdings, contracts)
    exposure_before = {
        u: share_value[u] + open_value[u] + max(premium[u], 0) + before.get(u, (0, 0))[1]
        for u in set(share_value) | set(premium) | set(open_value) | set(before)
    }

    debit = 0.0  # cash this order pays out
    if options:
        legs = _order_legs(order)
        for symbol, _, _ in legs:
            contracts.setdefault(symbol, _contract(client, symbol))
        if len({(contracts[s]["underlying"], contracts[s]["expiry"]) for s, _, _ in legs}) != 1:
            raise RiskViolation("options-cover", "legs must share one underlying and one expiry")
        underlying = contracts[legs[0][0]]["underlying"]
        for symbol, _, delta in legs:
            holdings[symbol] = holdings.get(symbol, 0) + delta
        if order.legs:  # net price per share: above zero is a debit
            net = order.limit_price * 100 * int(order.qty)
            debit = net
        else:  # a single sale's premium is not counted toward its own cover
            net = order.limit_price * 100 * int(order.qty) * (1 if order.side == "buy" else -1)
            debit = max(net, 0.0)
        premium[underlying] += net
    else:
        underlying = order.symbol.upper()
        if order.side == "buy":
            if price is None or price <= 0:
                raise RiskViolation("position-sizing", f"{underlying}: no price to size the order")
            debit = value = order.qty * price
            share_value[underlying] += value
            shares[underlying] += order.qty
        else:
            held = shares[underlying]
            share_value[underlying] *= max(held - order.qty, 0) / held if held > 0 else 0
            shares[underlying] -= order.qty

    need = cover_needed(holdings, contracts)

    for u in set(need) | ({underlying} if not options and order.side == "sell" else set()):
        reserved = need.get(u, (0, 0))[0]
        have = shares[u] - open_sold[u]
        if have < reserved - 1e-9:
            raise RiskViolation("options-cover", f"{u}: needs {reserved} shares as cover, "
                                f"would hold {have:g} (no uncovered calls or short shares)")

    reserve = sum(c for _, c in need.values())
    free = cash - open_cost - debit
    closing_shares = not options and order.side == "sell"
    if not closing_shares and free < reserve - 0.005:
        raise RiskViolation("options-cover", f"needs ${reserve:,.2f} cash set aside plus "
                            f"${debit:,.2f} to pay, has ${cash - open_cost:,.2f}")

    exposure = (share_value[underlying] + open_value[underlying]
                + max(premium[underlying], 0) + need.get(underlying, (0, 0))[1])
    grows = exposure > exposure_before.get(underlying, 0) + 0.005
    if grows and exposure > MAX_FRACTION * equity + 0.005:
        raise RiskViolation("position-sizing", f"{underlying}: shares, premium and cover come to "
                            f"${exposure:,.2f}, over {MAX_FRACTION:.0%} of ${equity:,.2f}")
    return {
        "underlying": underlying,
        "option_max_loss": round(max(premium[underlying], 0) + need.get(underlying, (0, 0))[1], 2),
        "cash_reserved": round(reserve, 2),
        "shares_reserved": need.get(underlying, (0, 0))[0],
    }
