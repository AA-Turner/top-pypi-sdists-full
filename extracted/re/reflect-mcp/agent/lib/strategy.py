"""
Trading strategy primitives for reflection's self-funding track.

These are stateless functions — they compute signals from historical bars,
produce decisions, and let agent/lib/alpaca.py execute them.  Nothing here
touches the broker directly.

Current strategies
------------------
momentum_sma
    Classic price-vs-moving-average momentum.  Buy when close > SMA(n),
    sell when close < SMA(n).  Filter with minimum % deviation to avoid
    noise-trading near the boundary.

mean_reversion
    Buy when price is > threshold% below SMA (oversold).
    Sell when price is > threshold% above SMA (overbought).
    Opposite of momentum — better for range-bound instruments.

Usage
-----
    from agent.lib.alpaca import paper_client
    from agent.lib.strategy import momentum_sma, Signal

    ac = paper_client()
    bars = ac.get_bars("SPY", limit=30)
    signal = momentum_sma(bars)
    if signal == Signal.BUY:
        ac.market_order("SPY", 1)
"""

from __future__ import annotations

import statistics
from enum import Enum
from typing import Sequence


# ---------------------------------------------------------------------------
# Signal enum
# ---------------------------------------------------------------------------

class Signal(Enum):
    BUY  = "buy"
    SELL = "sell"
    HOLD = "hold"


# ---------------------------------------------------------------------------
# Bar helper
# ---------------------------------------------------------------------------

def _closes(bars: Sequence[dict]) -> list[float]:
    """Extract close prices from a list of Alpaca bar dicts."""
    return [float(b["c"]) for b in bars]


def sma(values: list[float], n: int) -> float | None:
    """
    Simple moving average of the last `n` values.
    Returns None if fewer than `n` values are available.
    """
    if len(values) < n:
        return None
    return statistics.mean(values[-n:])


# ---------------------------------------------------------------------------
# Momentum (trend-following)
# ---------------------------------------------------------------------------

def momentum_sma(
    bars: Sequence[dict],
    *,
    period: int = 20,
    min_deviation: float = 0.005,  # 0.5% minimum distance from SMA to act
) -> Signal:
    """
    Price vs. simple moving average momentum signal.

    Returns:
        Signal.BUY  if latest close > SMA(period) by at least min_deviation
        Signal.SELL if latest close < SMA(period) by at least min_deviation
        Signal.HOLD otherwise (within band, ambiguous)

    Args:
        bars: List of Alpaca OHLCV bar dicts (each has 'c' for close).
              Must have at least `period` bars for a valid signal.
        period: Lookback window for SMA (default 20 bars).
        min_deviation: Fraction of SMA price that close must exceed to act.
                       Filters noise near the crossover boundary.

    Example:
        bars = ac.get_bars("SPY", timeframe="1Day", limit=30)
        signal = momentum_sma(bars, period=20, min_deviation=0.01)
    """
    closes = _closes(bars)
    moving_avg = sma(closes, period)
    if moving_avg is None or not closes:
        return Signal.HOLD

    latest = closes[-1]
    band = moving_avg * min_deviation

    if latest > moving_avg + band:
        return Signal.BUY
    if latest < moving_avg - band:
        return Signal.SELL
    return Signal.HOLD


# ---------------------------------------------------------------------------
# Mean reversion
# ---------------------------------------------------------------------------

def mean_reversion(
    bars: Sequence[dict],
    *,
    period: int = 20,
    threshold: float = 0.03,  # 3% deviation from SMA to act
) -> Signal:
    """
    Mean reversion signal — opposite of momentum.

    Returns:
        Signal.BUY  if latest close is threshold% BELOW SMA (oversold, expect bounce)
        Signal.SELL if latest close is threshold% ABOVE SMA (overbought, expect fade)
        Signal.HOLD if within band

    Best suited for range-bound instruments (e.g. sector ETFs in sideways markets).
    NOT recommended for trending markets — can fight strong momentum.

    Args:
        bars: List of Alpaca OHLCV bar dicts.
        period: Lookback window for SMA.
        threshold: Fractional deviation from SMA required to signal.
    """
    closes = _closes(bars)
    moving_avg = sma(closes, period)
    if moving_avg is None or not closes:
        return Signal.HOLD

    latest = closes[-1]
    band = moving_avg * threshold

    if latest < moving_avg - band:  # oversold → buy
        return Signal.BUY
    if latest > moving_avg + band:  # overbought → sell
        return Signal.SELL
    return Signal.HOLD


# ---------------------------------------------------------------------------
# Position sizing
# ---------------------------------------------------------------------------

def position_size(
    portfolio_value: float,
    price: float,
    *,
    risk_fraction: float = 0.05,
    max_shares: int | None = None,
) -> int:
    """
    Compute integer share count to buy given a risk fraction of portfolio.

    Args:
        portfolio_value: Total portfolio value in USD.
        price: Current price per share.
        risk_fraction: Fraction of portfolio to deploy (default 5%).
        max_shares: Hard cap on shares (optional safety limit).

    Returns:
        Integer share count (may be 0 if price exceeds allocation).

    Example:
        price = float(ac.get_latest_bar("SPY")["bar"]["c"])
        qty = position_size(portfolio_value=100000, price=price)
    """
    if price <= 0:
        return 0
    allocation = portfolio_value * risk_fraction
    shares = int(allocation / price)
    if max_shares is not None:
        shares = min(shares, max_shares)
    return max(0, shares)


# ---------------------------------------------------------------------------
# Multi-symbol scan
# ---------------------------------------------------------------------------

def scan(
    symbols: list[str],
    bars_by_symbol: dict[str, list[dict]],
    *,
    strategy: str = "momentum",
    **kwargs,
) -> dict[str, Signal]:
    """
    Apply a strategy to a universe of symbols.

    Args:
        symbols: Tickers to evaluate.
        bars_by_symbol: Pre-fetched bars keyed by ticker.
        strategy: "momentum" or "mean_reversion"
        **kwargs: Passed to the underlying signal function.

    Returns:
        Dict[symbol → Signal]

    Example:
        universe = ["SPY", "QQQ", "IWM", "GLD", "TLT"]
        bars = {sym: ac.get_bars(sym, limit=30) for sym in universe}
        signals = scan(universe, bars, strategy="momentum", period=20)
        buys = [sym for sym, sig in signals.items() if sig == Signal.BUY]
    """
    fn = momentum_sma if strategy == "momentum" else mean_reversion
    return {
        sym: fn(bars_by_symbol.get(sym, []), **kwargs)
        for sym in symbols
    }


# ---------------------------------------------------------------------------
# Summary helper (for logging)
# ---------------------------------------------------------------------------

def signal_summary(
    bars: Sequence[dict],
    symbol: str,
    *,
    period: int = 20,
) -> str:
    """
    Return a one-line human-readable summary of the current signal state.
    Useful for logging in wake reports.
    """
    closes = _closes(bars)
    moving_avg = sma(closes, period)
    if moving_avg is None or not closes:
        return f"{symbol}: insufficient data (need {period} bars, have {len(bars)})"

    latest = closes[-1]
    pct = (latest - moving_avg) / moving_avg * 100
    momentum = momentum_sma(bars, period=period)
    return (
        f"{symbol}: close=${latest:.2f}  SMA{period}=${moving_avg:.2f}  "
        f"dev={pct:+.2f}%  signal={momentum.value.upper()}"
    )
