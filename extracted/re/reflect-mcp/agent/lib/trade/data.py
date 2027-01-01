"""
Data fetching layer for the trading visualizer.

Pulls from three sources:
  - Alpaca paper API (live positions, open orders, OHLCV bars, account)
  - state.db trading__plans (plans, conviction, targets, triggers)
  - agent/research/trading/{ticker}.md (thesis prose for hover context)
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from agent.lib.roots import instance_root

_PROJECT_ROOT = instance_root()
_STATE_DB = _PROJECT_ROOT / "agent" / "runtime" / "state.db"
_RESEARCH_DIR = _PROJECT_ROOT / "agent" / "research" / "trading"

WATCHLIST = ["NVDA", "MSFT", "GOOGL", "AMZN", "SPY", "QQQ", "META"]


# ---------------------------------------------------------------------------
# state.db helpers
# ---------------------------------------------------------------------------

def get_plans() -> list[dict]:
    """Return all rows from trading__plans."""
    if not _STATE_DB.exists():
        return []
    conn = sqlite3.connect(str(_STATE_DB))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT * FROM trading__plans ORDER BY id")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    # Parse JSON fields
    for r in rows:
        for field in ("exit_triggers",):
            val = r.get(field)
            if val and isinstance(val, str):
                try:
                    r[field] = json.loads(val)
                except json.JSONDecodeError:
                    r[field] = [val]
    return rows


def get_local_orders() -> list[dict]:
    """Return recent rows from trading__orders (local log, not broker state)."""
    if not _STATE_DB.exists():
        return []
    conn = sqlite3.connect(str(_STATE_DB))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT * FROM trading__orders ORDER BY placed_at DESC LIMIT 50")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Thesis prose extraction
# ---------------------------------------------------------------------------

def _extract_thesis_summary(ticker: str) -> str:
    """Pull first non-header paragraph from the ticker's research doc."""
    path = _RESEARCH_DIR / f"{ticker}.md"
    if not path.exists():
        return ""
    text = path.read_text()
    # Strip @scry.entry markers
    text = re.sub(r"<!-- @scry\.doc.*?@scry\.doc\.end -->", "", text, flags=re.DOTALL)
    lines = text.strip().splitlines()
    para_lines = []
    in_para = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            if in_para:
                break
            continue
        if stripped:
            in_para = True
            para_lines.append(stripped)
            if len(para_lines) >= 4:
                break
        elif in_para:
            break
    return " ".join(para_lines)[:300]


def get_thesis_summaries() -> dict[str, str]:
    """Return {ticker: short_thesis_text} for all tickers with research docs."""
    result = {}
    for ticker in WATCHLIST:
        summary = _extract_thesis_summary(ticker)
        if summary:
            result[ticker] = summary
    return result


# ---------------------------------------------------------------------------
# Alpaca data
# ---------------------------------------------------------------------------

def _alpaca_client():
    from agent.lib.alpaca import paper_client
    return paper_client()


def get_account() -> dict:
    try:
        ac = _alpaca_client()
        return ac.get_account()
    except Exception as e:
        return {"_error": str(e)}


def get_positions() -> list[dict]:
    try:
        ac = _alpaca_client()
        return ac.get_positions()
    except Exception as e:
        return [{"_error": str(e)}]


def get_open_orders() -> list[dict]:
    try:
        ac = _alpaca_client()
        return ac.get_orders(status="open", limit=50)
    except Exception as e:
        return [{"_error": str(e)}]


def get_bars_for_tickers(
    tickers: list[str],
    *,
    limit: int = 45,
) -> dict[str, list[dict]]:
    """
    Fetch 45-day daily bars for each ticker.
    Returns {ticker: [bar, ...]} where each bar has keys t, o, h, l, c, v.
    """
    try:
        ac = _alpaca_client()
    except Exception as e:
        return {t: [] for t in tickers}

    result: dict[str, list[dict]] = {}
    for ticker in tickers:
        try:
            bars = ac.get_bars(ticker, timeframe="1Day", limit=limit)
            result[ticker] = bars
        except Exception:
            result[ticker] = []
    return result


def get_clock() -> dict:
    try:
        ac = _alpaca_client()
        return ac.get_clock()
    except Exception as e:
        return {"_error": str(e), "is_open": False}


# ---------------------------------------------------------------------------
# Assembled snapshot
# ---------------------------------------------------------------------------

def full_snapshot() -> dict[str, Any]:
    """
    Single call returning everything the visualizer needs.
    Gracefully degrades if Alpaca is unavailable.
    """
    plans = get_plans()
    plan_tickers = [p["ticker"] for p in plans]
    tickers = list(dict.fromkeys(plan_tickers + WATCHLIST))  # deduplicate, preserve order

    account = get_account()
    positions = get_positions()
    open_orders = get_open_orders()
    local_orders = get_local_orders()
    bars = get_bars_for_tickers(tickers)
    clock = get_clock()
    thesis = get_thesis_summaries()

    # Build a lookup: ticker → latest close price (from bars)
    latest_price: dict[str, float] = {}
    for ticker, bar_list in bars.items():
        if bar_list:
            latest_price[ticker] = float(bar_list[-1].get("c", 0))

    # Build a lookup: ticker → open GTC limit orders (from broker)
    gtc_by_ticker: dict[str, list[dict]] = {}
    if not (open_orders and isinstance(open_orders[0], dict) and "_error" in open_orders[0]):
        for o in open_orders:
            sym = o.get("symbol", "")
            lp = o.get("limit_price")
            if sym and lp:
                gtc_by_ticker.setdefault(sym, []).append(o)

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "clock": clock,
        "account": account,
        "positions": positions,
        "open_orders": open_orders,
        "local_orders": local_orders,
        "plans": plans,
        "bars": bars,
        "thesis": thesis,
        "latest_price": latest_price,
        "gtc_by_ticker": gtc_by_ticker,
    }
