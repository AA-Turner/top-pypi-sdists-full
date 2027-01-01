"""
Alpaca Markets API client for reflection's trading track.

Alpaca is the chosen broker: free paper trading (no KYC), clean REST API,
$100k virtual starting balance, commission-free.

Paper trading keys live at:
    agent/secrets/alpaca.paper_api_key
    agent/secrets/alpaca.paper_api_secret

Live trading keys (once KYC + funded):
    agent/secrets/alpaca.live_api_key
    agent/secrets/alpaca.live_api_secret

Usage (once paper keys arrive):
    from agent.lib.alpaca import AlpacaClient, paper_client
    ac = paper_client()              # reads keys from standard paths
    account = ac.get_account()      # buying power, portfolio value, etc.
    ac.market_order("AAPL", 1)      # buy 1 share at market
    positions = ac.get_positions()  # open positions

Quick sanity-check (requires paper API keys):
    uv run python -m agent.lib.alpaca ping
    uv run python -m agent.lib.alpaca account
    uv run python -m agent.lib.alpaca positions
    uv run python -m agent.lib.alpaca orders

API reference: https://docs.alpaca.markets/reference/
Auth: APCA-API-KEY-ID / APCA-API-SECRET-KEY headers

Security note: NEVER send keys to any domain other than *.alpaca.markets
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

if not __package__:  # started by path: put the code on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agent.lib.roots import instance_root  # noqa: E402

# ---------------------------------------------------------------------------
# Standard paths
# ---------------------------------------------------------------------------

_PROJECT_ROOT = instance_root()
_SECRETS = _PROJECT_ROOT / "agent" / "secrets"

# Primary key files (separate plaintext — one value each)
_PAPER_KEY_FILE   = _SECRETS / "alpaca.paper_api_key"
_PAPER_SEC_FILE   = _SECRETS / "alpaca.paper_api_secret"
_LIVE_KEY_FILE    = _SECRETS / "alpaca.live_api_key"
_LIVE_SEC_FILE    = _SECRETS / "alpaca.live_api_secret"

# Alternate: originator-created env file with ALPACA_API_KEY_ID / ALPACA_API_SECRET_KEY
_ENV_FILE         = _SECRETS / "alpaca.env"

_PAPER_BASE_URL = "https://paper-api.alpaca.markets"
_LIVE_BASE_URL  = "https://api.alpaca.markets"
_DATA_BASE_URL  = "https://data.alpaca.markets"


def _parse_env_file(path: Path) -> dict[str, str]:
    """Parse a KEY=VALUE env file, skip blank lines and comments."""
    result: dict[str, str] = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            k, _, v = line.partition("=")
            result[k.strip()] = v.strip()
    return result


# ---------------------------------------------------------------------------
# Dependency guard
# ---------------------------------------------------------------------------

def _require_httpx():
    try:
        import httpx
        return httpx
    except ImportError:
        raise RuntimeError(
            "httpx is required for AlpacaClient. Add it: uv add httpx"
        )


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class AlpacaClient:
    """
    Thin REST wrapper around the Alpaca Markets v2 API.

    Works for both paper trading (default) and live trading — just pass
    the appropriate base_url and credentials.

    All methods return parsed dicts/lists. Raises AlpacaError on non-2xx
    responses — never silently swallows errors.

    Paper API base: https://paper-api.alpaca.markets
    Live API base:  https://api.alpaca.markets
    Data API base:  https://data.alpaca.markets (market data, shared for both)
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        *,
        base_url: str = _PAPER_BASE_URL,
        data_url: str = _DATA_BASE_URL,
        timeout: float = 30.0,
    ):
        self._key    = api_key.strip()
        self._secret = api_secret.strip()
        self._base   = base_url.rstrip("/")
        self._data   = data_url.rstrip("/")
        self._timeout = timeout

    # -----------------------------------------------------------------------
    # Internal
    # -----------------------------------------------------------------------

    def _headers(self) -> dict:
        return {
            "APCA-API-KEY-ID":     self._key,
            "APCA-API-SECRET-KEY": self._secret,
            "Content-Type":        "application/json",
        }

    def _request(
        self,
        method: str,
        path: str,
        *,
        base: str | None = None,
        params: dict | None = None,
        json_body: Any = None,
    ) -> Any:
        httpx = _require_httpx()
        root = (base or self._base).rstrip("/")
        url  = f"{root}/{path.lstrip('/')}"
        with httpx.Client(timeout=self._timeout) as client:
            resp = client.request(
                method, url,
                headers=self._headers(),
                params=params,
                json=json_body,
            )
        if not resp.is_success:
            raise AlpacaError(resp.status_code, resp.text, url=url)
        if resp.content:
            return resp.json()
        return None

    # -----------------------------------------------------------------------
    # Account
    # -----------------------------------------------------------------------

    def get_account(self) -> dict:
        """
        Account status: buying_power, portfolio_value, cash, equity,
        pattern_day_trader flag, trading_blocked flag.
        """
        return self._request("GET", "/v2/account")

    def ping(self) -> dict:
        """Alias for get_account() — verify auth."""
        return self.get_account()

    def get_account_config(self) -> dict:
        """Account-level configuration (fractional shares, short selling, etc.)."""
        return self._request("GET", "/v2/account/configurations")

    def update_account_config(self, **kwargs) -> dict:
        """Update account configuration. Common keys: no_shorting, fractional_trading."""
        return self._request("PATCH", "/v2/account/configurations", json_body=kwargs)

    def get_portfolio_history(
        self,
        *,
        period: str = "1D",
        timeframe: str = "1Min",
        extended_hours: bool = False,
    ) -> dict:
        """
        Portfolio equity curve over time.
        period: 1D, 1W, 1M, 3M, 6M, 1A, all
        timeframe: 1Min, 5Min, 15Min, 1H, 1D
        """
        return self._request(
            "GET", "/v2/account/portfolio/history",
            params={"period": period, "timeframe": timeframe,
                    "extended_hours": str(extended_hours).lower()},
        )

    # -----------------------------------------------------------------------
    # Orders
    # -----------------------------------------------------------------------

    def market_order(
        self,
        symbol: str,
        qty: float,
        *,
        side: str = "buy",
        time_in_force: str = "day",
        fractional: bool = False,
    ) -> dict:
        """
        Submit a market order.

        Args:
            symbol: Ticker symbol (e.g. "AAPL", "SPY")
            qty: Number of shares. Use float for fractional shares.
            side: "buy" or "sell"
            time_in_force: "day" (default), "gtc", "ioc", "fok"
            fractional: Set True if qty < 1 share
        """
        payload: dict[str, Any] = {
            "symbol":        symbol.upper(),
            "qty":           str(qty),
            "side":          side,
            "type":          "market",
            "time_in_force": time_in_force,
        }
        return self._request("POST", "/v2/orders", json_body=payload)

    def limit_order(
        self,
        symbol: str,
        qty: float,
        limit_price: float,
        *,
        side: str = "buy",
        time_in_force: str = "day",
    ) -> dict:
        """Submit a limit order."""
        payload: dict[str, Any] = {
            "symbol":        symbol.upper(),
            "qty":           str(qty),
            "side":          side,
            "type":          "limit",
            "limit_price":   str(limit_price),
            "time_in_force": time_in_force,
        }
        return self._request("POST", "/v2/orders", json_body=payload)

    def mleg_order(
        self,
        legs: list[tuple[str, str, int]],
        qty: int,
        limit_price: float,
        *,
        time_in_force: str = "day",
    ) -> dict:
        """
        Multi-leg option limit order. legs: (contract, "buy"|"sell", ratio).
        limit_price is the net per share: a debit above zero, a credit below.
        """
        payload: dict[str, Any] = {
            "order_class":   "mleg",
            "qty":           str(qty),
            "type":          "limit",
            "limit_price":   str(limit_price),
            "time_in_force": time_in_force,
            "legs": [{"symbol": s.upper(), "side": side, "ratio_qty": str(r)}
                     for s, side, r in legs],
        }
        return self._request("POST", "/v2/orders", json_body=payload)

    def get_option_contract(self, symbol: str) -> dict:
        """Contract terms: underlying_symbol, expiration_date, type, strike_price, size."""
        return self._request("GET", f"/v2/options/contracts/{symbol.upper()}")

    def bracket_order(
        self,
        symbol: str,
        qty: float,
        entry_price: float,
        take_profit_price: float,
        stop_loss_price: float,
        *,
        side: str = "buy",
    ) -> dict:
        """
        Bracket order: entry limit + attached take-profit + stop-loss.
        Useful for risk-managed entries.
        """
        payload: dict[str, Any] = {
            "symbol":        symbol.upper(),
            "qty":           str(qty),
            "side":          side,
            "type":          "limit",
            "limit_price":   str(entry_price),
            "time_in_force": "gtc",
            "order_class":   "bracket",
            "take_profit":   {"limit_price": str(take_profit_price)},
            "stop_loss":     {"stop_price":  str(stop_loss_price)},
        }
        return self._request("POST", "/v2/orders", json_body=payload)

    def get_orders(
        self,
        *,
        status: str = "open",
        limit: int = 50,
        direction: str = "desc",
    ) -> list[dict]:
        """
        List orders.
        status: "open", "closed", "all"
        direction: "asc" or "desc" (by created_at)
        """
        result = self._request(
            "GET", "/v2/orders",
            params={"status": status, "limit": limit, "direction": direction},
        )
        return result or []

    def get_order(self, order_id: str) -> dict:
        """Get a single order by ID."""
        return self._request("GET", f"/v2/orders/{order_id}")

    def cancel_order(self, order_id: str) -> None:
        """Cancel an open order."""
        self._request("DELETE", f"/v2/orders/{order_id}")

    def cancel_all_orders(self) -> list[dict]:
        """Cancel all open orders. Returns list of cancellation results."""
        result = self._request("DELETE", "/v2/orders")
        return result or []

    # -----------------------------------------------------------------------
    # Positions
    # -----------------------------------------------------------------------

    def get_positions(self) -> list[dict]:
        """All open positions: symbol, qty, avg_entry_price, unrealized_pl, market_value."""
        result = self._request("GET", "/v2/positions")
        return result or []

    def get_position(self, symbol: str) -> dict:
        """Get open position for a specific symbol."""
        return self._request("GET", f"/v2/positions/{symbol.upper()}")

    def close_position(self, symbol: str, *, qty: float | None = None) -> dict:
        """
        Close (or reduce) a position.
        If qty is None, closes the entire position.
        """
        params = {}
        if qty is not None:
            params["qty"] = str(qty)
        return self._request(
            "DELETE", f"/v2/positions/{symbol.upper()}",
            params=params or None,
        )

    def close_all_positions(self, *, cancel_orders: bool = True) -> list[dict]:
        """Liquidate all positions. By default also cancels open orders first."""
        result = self._request(
            "DELETE", "/v2/positions",
            params={"cancel_orders": str(cancel_orders).lower()},
        )
        return result or []

    # -----------------------------------------------------------------------
    # Assets (universe / tradability)
    # -----------------------------------------------------------------------

    def get_asset(self, symbol: str) -> dict:
        """
        Asset metadata: tradable, fractionable, shortable, marginable,
        asset_class (us_equity / crypto).
        """
        return self._request("GET", f"/v2/assets/{symbol.upper()}")

    def list_assets(
        self,
        *,
        status: str = "active",
        asset_class: str = "us_equity",
    ) -> list[dict]:
        """List tradable assets. status='active' excludes delisted tickers."""
        result = self._request(
            "GET", "/v2/assets",
            params={"status": status, "asset_class": asset_class},
        )
        return result or []

    # -----------------------------------------------------------------------
    # Market data (via data.alpaca.markets)
    # -----------------------------------------------------------------------

    def get_latest_quote(self, symbol: str) -> dict:
        """Latest NBBO quote (bid/ask) for a symbol."""
        return self._request(
            "GET", f"/v2/stocks/{symbol.upper()}/quotes/latest",
            base=self._data,
        )

    def get_latest_bar(self, symbol: str) -> dict:
        """Latest OHLCV bar for a symbol."""
        return self._request(
            "GET", f"/v2/stocks/{symbol.upper()}/bars/latest",
            base=self._data,
        )

    def get_bars(
        self,
        symbol: str,
        *,
        timeframe: str = "1Day",
        start: str | None = None,
        end: str | None = None,
        limit: int = 100,
        adjustment: str = "raw",
        feed: str = "iex",
    ) -> list[dict]:
        """
        Historical OHLCV bars.
        timeframe: 1Min, 5Min, 15Min, 1Hour, 1Day, 1Week, 1Month
        start/end: ISO8601 strings (e.g. "2025-01-01")
        adjustment: raw, split, dividend, all

        Note: Alpaca's data API returns null bars when no start date is given
        with limit alone. We default start to (limit * 2) calendar days ago so
        the API returns data reliably. Callers can override start explicitly.
        """
        from datetime import datetime, timedelta, timezone

        params: dict[str, Any] = {
            "timeframe":  timeframe,
            "limit":      limit,
            "adjustment": adjustment,
            "feed":       feed,
        }
        if start:
            params["start"] = start
        elif timeframe in ("1Day", "1Week", "1Month"):
            # We need the most recent `limit` trading days.
            # Strategy: fetch a window ~1.6× wider than needed (converts trading
            # days to calendar days with margin), then trim to the last `limit` bars.
            # This avoids the bug where start = limit*2 days ago makes the API
            # return the *oldest* `limit` bars in the window, not the most recent.
            days_back = max(int(limit * 1.6) + 7, 14)  # +7 holiday buffer
            default_start = (
                datetime.now(timezone.utc) - timedelta(days=days_back)
            ).strftime("%Y-%m-%d")
            params["start"] = default_start
            # Fetch enough bars to cover the window; trim after
            params["limit"] = max(limit * 2, limit + 30)
        if end:
            params["end"] = end
        result = self._request(
            "GET", f"/v2/stocks/{symbol.upper()}/bars",
            base=self._data,
            params=params,
        )
        if isinstance(result, dict):
            bars = result.get("bars") or []
            # Trim to the most recent `limit` bars (see start-date strategy above)
            return bars[-limit:] if len(bars) > limit else bars
        raw = result or []
        return raw[-limit:] if len(raw) > limit else raw

    def get_clock(self) -> dict:
        """
        Market clock: is_open (bool), next_open, next_close (ISO timestamps).
        Use this before submitting orders.
        """
        return self._request("GET", "/v2/clock")

    def get_calendar(self, *, start: str | None = None, end: str | None = None) -> list[dict]:
        """Market calendar (trading days, open/close times)."""
        params: dict[str, Any] = {}
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        result = self._request("GET", "/v2/calendar", params=params or None)
        return result or []

    # -----------------------------------------------------------------------
    # Portfolio snapshot (convenience)
    # -----------------------------------------------------------------------

    def snapshot(self) -> dict:
        """
        Single-call portfolio snapshot: account summary + open positions.
        Returns dict with 'account' and 'positions' keys.
        """
        account   = self.get_account()
        positions = self.get_positions()
        clock     = self.get_clock()
        return {
            "account":   account,
            "positions": positions,
            "clock":     clock,
        }


# ---------------------------------------------------------------------------
# Error
# ---------------------------------------------------------------------------

class AlpacaError(Exception):
    def __init__(self, status_code: int, body: str, url: str = ""):
        self.status_code = status_code
        self.body = body
        self.url = url
        loc = f" (at {url})" if url else ""
        super().__init__(f"Alpaca API error {status_code}{loc}: {body}")


# ---------------------------------------------------------------------------
# Factory functions
# ---------------------------------------------------------------------------

def _load_key(path: Path, label: str) -> str:
    if not path.exists():
        raise FileNotFoundError(
            f"Alpaca {label} not found at {path}.\n"
            f"See agent/design/trading-api.md for signup instructions."
        )
    val = path.read_text().strip()
    if not val:
        raise ValueError(f"Alpaca key file is empty: {path}")
    return val


def _load_from_env_file() -> tuple[str, str, str] | None:
    """
    Try to load keys from alpaca.env (ALPACA_API_KEY_ID / ALPACA_API_SECRET_KEY).
    Returns (key, secret, base_url) or None if file absent or keys empty.
    """
    if not _ENV_FILE.exists():
        return None
    env = _parse_env_file(_ENV_FILE)
    key    = env.get("ALPACA_API_KEY_ID", "").strip()
    secret = env.get("ALPACA_API_SECRET_KEY", "").strip()
    base   = env.get("ALPACA_API_BASE", _PAPER_BASE_URL).strip()
    if key and secret:
        return key, secret, base
    return None


def paper_client(
    key_file: Path | str | None = None,
    secret_file: Path | str | None = None,
) -> AlpacaClient:
    """
    Build an AlpacaClient pointed at the paper trading environment.

    Key resolution order:
      1. alpaca.paper_api_key + alpaca.paper_api_secret (separate files, preferred)
      2. alpaca.env  (ALPACA_API_KEY_ID / ALPACA_API_SECRET_KEY / ALPACA_API_BASE)

    Raises FileNotFoundError with signup instructions if no keys are found.
    """
    if key_file or secret_file:
        key    = _load_key(Path(key_file)    if key_file    else _PAPER_KEY_FILE,  "paper API key")
        secret = _load_key(Path(secret_file) if secret_file else _PAPER_SEC_FILE,  "paper API secret")
        return AlpacaClient(key, secret, base_url=_PAPER_BASE_URL)

    # Try primary separate files first
    if _PAPER_KEY_FILE.exists() and _PAPER_SEC_FILE.exists():
        key    = _load_key(_PAPER_KEY_FILE, "paper API key")
        secret = _load_key(_PAPER_SEC_FILE, "paper API secret")
        return AlpacaClient(key, secret, base_url=_PAPER_BASE_URL)

    # Fall back to env file
    env_creds = _load_from_env_file()
    if env_creds:
        key, secret, base = env_creds
        return AlpacaClient(key, secret, base_url=base)

    raise FileNotFoundError(
        "Alpaca paper keys not found. Provide one of:\n"
        f"  {_PAPER_KEY_FILE} + {_PAPER_SEC_FILE}\n"
        f"  {_ENV_FILE}  (with ALPACA_API_KEY_ID and ALPACA_API_SECRET_KEY)\n"
        "See agent/design/trading-api.md for signup instructions."
    )


def live_client(
    key_file: Path | str | None = None,
    secret_file: Path | str | None = None,
) -> AlpacaClient:
    """
    Build an AlpacaClient pointed at live trading.

    WARNING: Live trades use real money. Only call after full KYC + funding.

    Keys read from:
        agent/secrets/alpaca.live_api_key
        agent/secrets/alpaca.live_api_secret
    """
    key    = _load_key(Path(key_file)    if key_file    else _LIVE_KEY_FILE,  "live API key")
    secret = _load_key(Path(secret_file) if secret_file else _LIVE_SEC_FILE,  "live API secret")
    return AlpacaClient(key, secret, base_url=_LIVE_BASE_URL)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cli(args: list[str]) -> None:
    cmd = args[0] if args else "help"

    if cmd == "help":
        print(__doc__)
        return

    if cmd == "ping":
        ac = paper_client()
        result = ac.get_account()
        print(f"OK — portfolio_value=${float(result.get('portfolio_value', 0)):,.2f} "
              f"buying_power=${float(result.get('buying_power', 0)):,.2f}")
        return

    if cmd == "account":
        ac = paper_client()
        result = ac.get_account()
        print(json.dumps(result, indent=2))
        return

    if cmd == "positions":
        ac = paper_client()
        positions = ac.get_positions()
        if not positions:
            print("No open positions.")
            return
        print(f"{len(positions)} open position(s):")
        for p in positions:
            sym  = p.get("symbol", "?")
            qty  = p.get("qty", "?")
            pnl  = p.get("unrealized_pl", "?")
            val  = p.get("market_value", "?")
            print(f"  {sym:6s} qty={qty:>8}  mkt=${float(val):>10,.2f}  P&L=${float(pnl):>+,.2f}")
        return

    if cmd == "orders":
        ac = paper_client()
        orders = ac.get_orders(status="open")
        if not orders:
            print("No open orders.")
            return
        print(f"{len(orders)} open order(s):")
        for o in orders:
            print(f"  [{o.get('id', '?')[:8]}] {o.get('side','?')} {o.get('qty','?')} "
                  f"{o.get('symbol','?')} {o.get('type','?')} @ {o.get('limit_price','mkt')}")
        return

    if cmd == "snapshot":
        ac = paper_client()
        snap = ac.snapshot()
        acct = snap["account"]
        pos  = snap["positions"]
        clock = snap["clock"]
        print(f"Market: {'OPEN' if clock.get('is_open') else 'CLOSED'}  "
              f"next_open={clock.get('next_open', '?')[:16]}")
        print(f"Portfolio: ${float(acct.get('portfolio_value', 0)):,.2f}  "
              f"cash=${float(acct.get('cash', 0)):,.2f}  "
              f"P&L(day)=${float(acct.get('unrealized_pl', 0)):+,.2f}")
        if pos:
            print(f"Positions ({len(pos)}):")
            for p in pos:
                print(f"  {p.get('symbol', '?'):6s} qty={p.get('qty', '?'):>8}  "
                      f"P&L=${float(p.get('unrealized_pl', 0)):>+,.2f}")
        else:
            print("No open positions.")
        return

    if cmd == "clock":
        ac = paper_client()
        result = ac.get_clock()
        print(json.dumps(result, indent=2))
        return

    if cmd == "bars":
        if len(args) < 2:
            print("Usage: bars <SYMBOL> [timeframe] [limit]")
            sys.exit(1)
        symbol    = args[1]
        timeframe = args[2] if len(args) > 2 else "1Day"
        limit     = int(args[3]) if len(args) > 3 else 10
        ac = paper_client()
        bars = ac.get_bars(symbol, timeframe=timeframe, limit=limit)
        print(f"{len(bars)} bar(s) for {symbol} ({timeframe}):")
        for b in bars:
            print(f"  {b.get('t','?')[:10]}  O={b.get('o','?'):>8}  H={b.get('h','?'):>8}  "
                  f"L={b.get('l','?'):>8}  C={b.get('c','?'):>8}  V={b.get('v','?'):>10}")
        return

    print(f"Unknown command: {cmd}")
    print("Commands: ping, account, positions, orders, snapshot, clock, bars")
    sys.exit(1)


if __name__ == "__main__":
    _cli(sys.argv[1:])
