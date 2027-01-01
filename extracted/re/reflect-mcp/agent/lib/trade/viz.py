"""
Trading dashboard visualizer — generates a self-contained HTML file.

Uses plotly for interactive candlestick charts with thesis context overlaid.
No server required; open the output file in any browser.

Layout:
  Row 0 — Account header: equity, cash, buying power, market status
  Row 1 — Portfolio allocation chart: actual vs target weight per ticker
  Row 2 — Positions table
  Row 3 — Plans grid: one card per ticker (conviction, weight target, status, entry trigger)
  Row 4 — Price charts: one figure per ticker with candlestick + volume subplots
  Row 5 — Open broker orders table
  Row 6 — Local order history (reflection's decisions + rationale)
"""

from __future__ import annotations

import textwrap
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from agent.lib.roots import instance_root

_PROJECT_ROOT = instance_root()
OUTPUT_PATH = _PROJECT_ROOT / "agent" / "runtime" / "tracks" / "trading" / "visualizer" / "dashboard.html"

# Conviction color palette
_CONVICTION_COLOR = {
    "high":        "#22c55e",   # green
    "medium-high": "#84cc16",   # lime
    "medium":      "#eab308",   # amber
    "low":         "#f97316",   # orange
}

_STATUS_BADGE = {
    "gtc_placed":  ("GTC", "#3b82f6"),
    "filled":      ("FILLED", "#22c55e"),
    "cancelled":   ("CANCELLED", "#6b7280"),
    "pending":     ("PENDING", "#eab308"),
    "watching":    ("WATCHING", "#8b5cf6"),
}


# ---------------------------------------------------------------------------
# HTML helpers
# ---------------------------------------------------------------------------

def _badge(text: str, color: str) -> str:
    return (
        f'<span style="background:{color};color:#fff;border-radius:4px;'
        f'padding:2px 7px;font-size:11px;font-weight:600;">{text}</span>'
    )


def _card(plan: dict, snap: dict) -> str:
    ticker = plan.get("ticker", "?")
    conviction = plan.get("conviction", "?")
    target_w = plan.get("target_weight_pct", 0)
    status = plan.get("status", "?")
    entry_trigger = plan.get("entry_trigger") or plan.get("entry_triggers") or "—"
    exit_triggers = plan.get("exit_triggers", [])
    if isinstance(exit_triggers, str):
        import json
        try:
            exit_triggers = json.loads(exit_triggers)
        except Exception:
            exit_triggers = [exit_triggers]
    thesis_text = snap.get("thesis", {}).get(ticker, "")

    latest = snap.get("latest_price", {}).get(ticker)
    price_str = f"${latest:,.2f}" if latest else "—"

    c_color = _CONVICTION_COLOR.get(conviction, "#6b7280")
    s_label, s_color = _STATUS_BADGE.get(status, (status.upper(), "#6b7280"))

    exit_list = "".join(
        f'<li style="margin:2px 0;font-size:11px;color:#94a3b8;">{t}</li>'
        for t in (exit_triggers[:3] if exit_triggers else [])
    )
    exit_html = f'<ul style="margin:4px 0 0 14px;padding:0;">{exit_list}</ul>' if exit_list else ""

    # GTC orders for this ticker
    gtc_orders = snap.get("gtc_by_ticker", {}).get(ticker, [])
    gtc_rows = "".join(
        f'<div style="font-size:11px;color:#60a5fa;margin-top:2px;">'
        f'GTC {o.get("side","?").upper()} {o.get("qty","?")} @ '
        f'${float(o.get("limit_price",0)):,.2f}</div>'
        for o in gtc_orders
    )

    entry_short = (entry_trigger[:120] + "…") if len(str(entry_trigger)) > 120 else entry_trigger

    return f"""
<div style="background:#1e293b;border:1px solid #334155;border-radius:8px;
            padding:14px;min-width:240px;max-width:320px;flex:1;">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
    <span style="font-size:20px;font-weight:700;color:#f1f5f9;">{ticker}</span>
    <span style="font-size:14px;color:#94a3b8;">{price_str}</span>
  </div>
  <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px;">
    {_badge(conviction.upper(), c_color)}
    {_badge(f"{target_w}% target", "#475569")}
    {_badge(s_label, s_color)}
  </div>
  <div style="font-size:11px;color:#cbd5e1;margin-bottom:4px;">
    <strong style="color:#94a3b8;">ENTRY:</strong> {entry_short}
  </div>
  {gtc_rows}
  {f'<div style="font-size:11px;color:#64748b;margin-top:6px;font-style:italic;">{thesis_text[:200]}</div>' if thesis_text else ""}
  {f'<div style="margin-top:6px;"><span style="font-size:11px;color:#94a3b8;font-weight:600;">EXIT CONDITIONS:</span>{exit_html}</div>' if exit_html else ""}
</div>"""


def _account_bar(account: dict, clock: dict) -> str:
    err = account.get("_error")
    if err:
        return f'<div style="color:#f87171;padding:8px;">Alpaca unavailable: {err}</div>'

    equity = float(account.get("equity", 0))
    cash = float(account.get("cash", 0))
    buying_power = float(account.get("buying_power", 0))
    last_equity = float(account.get("last_equity", equity))
    day_pl = equity - last_equity

    is_open = clock.get("is_open", False)
    market_label = "🟢 MARKET OPEN" if is_open else "🔴 MARKET CLOSED"
    if not is_open:
        next_open = clock.get("next_open", "")
        if next_open:
            market_label += f" · next open {next_open[:16].replace('T', ' ')}Z"

    pl_color = "#22c55e" if day_pl >= 0 else "#f87171"
    pl_sign = "+" if day_pl >= 0 else ""

    return f"""
<div style="display:flex;flex-wrap:wrap;gap:24px;align-items:center;
            background:#0f172a;border:1px solid #1e293b;border-radius:8px;
            padding:14px 20px;margin-bottom:16px;">
  <div>
    <div style="font-size:11px;color:#64748b;text-transform:uppercase;">Portfolio</div>
    <div style="font-size:24px;font-weight:700;color:#f1f5f9;">${equity:,.2f}</div>
  </div>
  <div>
    <div style="font-size:11px;color:#64748b;text-transform:uppercase;">Day P&amp;L</div>
    <div style="font-size:18px;font-weight:600;color:{pl_color};">{pl_sign}${day_pl:,.2f}</div>
  </div>
  <div>
    <div style="font-size:11px;color:#64748b;text-transform:uppercase;">Cash</div>
    <div style="font-size:18px;font-weight:600;color:#94a3b8;">${cash:,.2f}</div>
  </div>
  <div>
    <div style="font-size:11px;color:#64748b;text-transform:uppercase;">Buying Power</div>
    <div style="font-size:18px;font-weight:600;color:#94a3b8;">${buying_power:,.2f}</div>
  </div>
  <div style="margin-left:auto;font-size:13px;font-weight:600;color:#94a3b8;">{market_label}</div>
</div>"""


def _orders_table(open_orders: list[dict]) -> str:
    if not open_orders:
        return '<p style="color:#64748b;font-style:italic;">No open broker orders.</p>'
    if isinstance(open_orders[0], dict) and "_error" in open_orders[0]:
        return f'<p style="color:#f87171;">Orders unavailable: {open_orders[0]["_error"]}</p>'

    rows = ""
    for o in open_orders:
        sym = o.get("symbol", "?")
        side = o.get("side", "?")
        qty = o.get("qty", "?")
        otype = o.get("type", "?")
        lp = o.get("limit_price")
        price_str = f"${float(lp):,.2f}" if lp else "market"
        tif = o.get("time_in_force", "?").upper()
        status = o.get("status", "?")
        oid = o.get("id", "")[:8]

        side_color = "#22c55e" if side == "buy" else "#f87171"
        rows += f"""
<tr style="border-bottom:1px solid #1e293b;">
  <td style="color:#64748b;font-family:monospace;font-size:11px;">{oid}</td>
  <td style="font-weight:700;color:#f1f5f9;">{sym}</td>
  <td style="color:{side_color};font-weight:600;">{side.upper()}</td>
  <td style="color:#94a3b8;">{qty}</td>
  <td style="color:#60a5fa;">{price_str}</td>
  <td style="color:#64748b;">{otype} {tif}</td>
  <td style="color:#94a3b8;">{status}</td>
</tr>"""

    return f"""
<table style="width:100%;border-collapse:collapse;font-size:13px;">
  <thead>
    <tr style="border-bottom:1px solid #334155;color:#64748b;text-transform:uppercase;font-size:10px;">
      <th style="text-align:left;padding:4px 8px;">ID</th>
      <th style="text-align:left;padding:4px 8px;">Symbol</th>
      <th style="text-align:left;padding:4px 8px;">Side</th>
      <th style="text-align:left;padding:4px 8px;">Qty</th>
      <th style="text-align:left;padding:4px 8px;">Price</th>
      <th style="text-align:left;padding:4px 8px;">Type</th>
      <th style="text-align:left;padding:4px 8px;">Status</th>
    </tr>
  </thead>
  <tbody>{rows}</tbody>
</table>"""


def _positions_table(positions: list[dict]) -> str:
    if not positions:
        return '<p style="color:#64748b;font-style:italic;">No open positions.</p>'
    if isinstance(positions[0], dict) and "_error" in positions[0]:
        return f'<p style="color:#f87171;">Positions unavailable: {positions[0]["_error"]}</p>'

    rows = ""
    for p in positions:
        sym = p.get("symbol", "?")
        qty = p.get("qty", "?")
        avg_entry = float(p.get("avg_entry_price", 0))
        mkt_val = float(p.get("market_value", 0))
        unreal_pl = float(p.get("unrealized_pl", 0))
        unreal_plpc = float(p.get("unrealized_plpc", 0)) * 100
        pl_color = "#22c55e" if unreal_pl >= 0 else "#f87171"
        pl_sign = "+" if unreal_pl >= 0 else ""
        rows += f"""
<tr style="border-bottom:1px solid #1e293b;">
  <td style="font-weight:700;color:#f1f5f9;">{sym}</td>
  <td style="color:#94a3b8;">{qty}</td>
  <td style="color:#94a3b8;">${avg_entry:,.2f}</td>
  <td style="color:#94a3b8;">${mkt_val:,.2f}</td>
  <td style="color:{pl_color};font-weight:600;">{pl_sign}${unreal_pl:,.2f} ({pl_sign}{unreal_plpc:.1f}%)</td>
</tr>"""

    return f"""
<table style="width:100%;border-collapse:collapse;font-size:13px;">
  <thead>
    <tr style="border-bottom:1px solid #334155;color:#64748b;text-transform:uppercase;font-size:10px;">
      <th style="text-align:left;padding:4px 8px;">Symbol</th>
      <th style="text-align:left;padding:4px 8px;">Qty</th>
      <th style="text-align:left;padding:4px 8px;">Avg Entry</th>
      <th style="text-align:left;padding:4px 8px;">Market Value</th>
      <th style="text-align:left;padding:4px 8px;">Unrealized P&amp;L</th>
    </tr>
  </thead>
  <tbody>{rows}</tbody>
</table>"""


def _local_orders_table(local_orders: list[dict]) -> str:
    """
    Table showing reflection's own trade decisions stored in state.db,
    including the rationale behind each order.
    """
    if not local_orders:
        return '<p style="color:#64748b;font-style:italic;">No local order history.</p>'

    rows = ""
    for o in local_orders:
        sym = o.get("ticker", o.get("symbol", "?"))
        side = o.get("side", "?")
        qty = o.get("qty", "?")
        lp = o.get("limit_price") or o.get("notional")
        price_str = f"${float(lp):,.2f}" if lp else "—"
        status = o.get("status", "?")
        plan_id = o.get("plan_id", "")
        rationale = o.get("rationale", "") or ""
        _pa = o.get("placed_at") or ""
        if isinstance(_pa, (int, float)):
            _pa = datetime.fromtimestamp(_pa, tz=timezone.utc).isoformat()
        placed_at = str(_pa)[:16].replace("T", " ")
        broker_oid = (o.get("broker_order_id") or "")[:8]

        side_color = "#22c55e" if str(side).lower() == "buy" else "#f87171"
        rationale_short = (rationale[:140] + "…") if len(rationale) > 140 else rationale

        plan_badge = (
            f'<span style="font-family:monospace;font-size:10px;color:#8b5cf6;">'
            f'{plan_id}</span>'
            if plan_id else ""
        )

        rows += f"""
<tr style="border-bottom:1px solid #1e293b;vertical-align:top;">
  <td style="color:#64748b;font-size:11px;white-space:nowrap;padding:6px 8px;">{placed_at}</td>
  <td style="font-weight:700;color:#f1f5f9;padding:6px 8px;">{sym}</td>
  <td style="color:{side_color};font-weight:600;padding:6px 8px;">{str(side).upper()}</td>
  <td style="color:#94a3b8;padding:6px 8px;">{qty}</td>
  <td style="color:#60a5fa;padding:6px 8px;">{price_str}</td>
  <td style="color:#94a3b8;padding:6px 8px;">{status}</td>
  <td style="color:#64748b;font-size:11px;padding:6px 8px;">{broker_oid}</td>
  <td style="padding:6px 8px;">{plan_badge}</td>
  <td style="color:#94a3b8;font-size:11px;max-width:380px;padding:6px 8px;">{rationale_short}</td>
</tr>"""

    return f"""
<table style="width:100%;border-collapse:collapse;font-size:13px;">
  <thead>
    <tr style="border-bottom:1px solid #334155;color:#64748b;text-transform:uppercase;font-size:10px;">
      <th style="text-align:left;padding:4px 8px;">Time</th>
      <th style="text-align:left;padding:4px 8px;">Symbol</th>
      <th style="text-align:left;padding:4px 8px;">Side</th>
      <th style="text-align:left;padding:4px 8px;">Qty</th>
      <th style="text-align:left;padding:4px 8px;">Limit</th>
      <th style="text-align:left;padding:4px 8px;">Status</th>
      <th style="text-align:left;padding:4px 8px;">Broker ID</th>
      <th style="text-align:left;padding:4px 8px;">Plan</th>
      <th style="text-align:left;padding:4px 8px;">Rationale</th>
    </tr>
  </thead>
  <tbody>{rows}</tbody>
</table>"""


# ---------------------------------------------------------------------------
# Portfolio allocation chart
# ---------------------------------------------------------------------------

def _allocation_chart_html(snap: dict) -> str:
    """
    Horizontal bar chart: actual portfolio weight vs plan target weight per ticker.
    Actual weight = position market_value / total equity.
    """
    try:
        import plotly.graph_objects as go
        import plotly.io as pio
    except ImportError:
        return '<p style="color:#f87171;">plotly not installed — run: uv add plotly</p>'

    account = snap.get("account", {})
    if "_error" in account:
        return '<p style="color:#64748b;font-style:italic;">Allocation chart unavailable (no account data).</p>'

    equity = float(account.get("equity", 0))
    positions = snap.get("positions", [])
    plans = snap.get("plans", [])

    if not equity or not plans:
        return '<p style="color:#64748b;font-style:italic;">No allocation data.</p>'

    # Build actual weight map from positions
    actual_weight: dict[str, float] = {}
    if positions and not (isinstance(positions[0], dict) and "_error" in positions[0]):
        for p in positions:
            sym = p.get("symbol", "")
            mkt_val = float(p.get("market_value", 0))
            if sym and equity:
                actual_weight[sym] = round(mkt_val / equity * 100, 2)

    tickers = [p["ticker"] for p in plans]
    target_weights = [float(p.get("target_weight_pct", 0)) for p in plans]
    actual_weights = [actual_weight.get(t, 0.0) for t in tickers]

    # Color actual bars: green if >= target, amber if within 5%, red if far below
    bar_colors = []
    for actual, target in zip(actual_weights, target_weights):
        if actual >= target:
            bar_colors.append("#22c55e")
        elif actual >= target * 0.7:
            bar_colors.append("#eab308")
        else:
            bar_colors.append("#f97316")

    fig = go.Figure()

    fig.add_trace(go.Bar(
        name="Target",
        x=tickers,
        y=target_weights,
        marker_color="#334155",
        marker_line_color="#475569",
        marker_line_width=1,
        opacity=0.7,
        hovertemplate="%{x}: %{y:.1f}% target<extra></extra>",
    ))

    fig.add_trace(go.Bar(
        name="Actual",
        x=tickers,
        y=actual_weights,
        marker_color=bar_colors,
        hovertemplate="%{x}: %{y:.1f}% actual<extra></extra>",
    ))

    fig.update_layout(
        barmode="overlay",
        template="plotly_dark",
        paper_bgcolor="#0f172a",
        plot_bgcolor="#0f172a",
        font=dict(color="#94a3b8", size=11),
        margin=dict(l=40, r=40, t=20, b=40),
        height=200,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=11),
        ),
        xaxis=dict(showgrid=False),
        yaxis=dict(
            showgrid=True,
            gridcolor="#1e293b",
            title="Weight %",
            title_font_size=10,
        ),
    )

    return pio.to_html(fig, full_html=False, include_plotlyjs="cdn")


# ---------------------------------------------------------------------------
# Plotly candlestick + volume charts (one figure per ticker)
# ---------------------------------------------------------------------------

def _build_charts_html(snap: dict) -> str:
    """
    Build one plotly figure per ticker, each with candlestick (top) + volume (bottom).
    Shared x-axes within each figure so zoom/pan links price and volume together.
    Returns a flex-wrap div embedding all figures.
    """
    try:
        import plotly.graph_objects as go
        from plotly.subplots import make_subplots
        import plotly.io as pio
    except ImportError:
        return '<p style="color:#f87171;">plotly not installed — run: uv add plotly</p>'

    bars_by_ticker = snap.get("bars", {})
    plans = {p["ticker"]: p for p in snap.get("plans", [])}
    gtc_by_ticker = snap.get("gtc_by_ticker", {})
    thesis = snap.get("thesis", {})

    tickers_with_bars = [t for t in snap.get("bars", {}) if bars_by_ticker.get(t)]
    if not tickers_with_bars:
        return '<p style="color:#64748b;">No bar data available.</p>'

    chart_divs = []
    include_plotlyjs_once = True  # only include CDN script on first figure

    for ticker in tickers_with_bars:
        bars = bars_by_ticker[ticker]

        dates = [b.get("t", "")[:10] for b in bars]
        opens  = [float(b.get("o", 0)) for b in bars]
        highs  = [float(b.get("h", 0)) for b in bars]
        lows   = [float(b.get("l", 0)) for b in bars]
        closes = [float(b.get("c", 0)) for b in bars]
        volumes = [float(b.get("v", 0)) for b in bars]

        # Hover context from plan/thesis
        plan = plans.get(ticker, {})
        conviction = plan.get("conviction", "?")
        target_w = plan.get("target_weight_pct", "?")
        plan_status = plan.get("status", "?")
        thesis_text = thesis.get(ticker, "")
        hover_extra = (
            f"Conviction: {conviction}<br>"
            f"Target: {target_w}%<br>"
            f"Status: {plan_status}"
            + (f"<br>Thesis: {thesis_text[:150]}…" if thesis_text else "")
        )

        # Volume bar colors: green for up days, red for down days
        vol_colors = [
            "#22c55e" if c >= o else "#f87171"
            for o, c in zip(opens, closes)
        ]

        fig = make_subplots(
            rows=2,
            cols=1,
            shared_xaxes=True,
            row_heights=[3, 1],
            vertical_spacing=0.03,
        )

        # Candlestick
        fig.add_trace(
            go.Candlestick(
                x=dates,
                open=opens,
                high=highs,
                low=lows,
                close=closes,
                name=ticker,
                increasing_line_color="#22c55e",
                decreasing_line_color="#f87171",
                hovertext=[hover_extra] * len(dates),
                hoverinfo="x+text",
                showlegend=False,
            ),
            row=1,
            col=1,
        )

        # Volume bars
        fig.add_trace(
            go.Bar(
                x=dates,
                y=volumes,
                name="Volume",
                marker_color=vol_colors,
                showlegend=False,
                hovertemplate="%{x}: %{y:,.0f}<extra>vol</extra>",
            ),
            row=2,
            col=1,
        )

        # GTC limit order lines on the candlestick row
        for o in gtc_by_ticker.get(ticker, []):
            lp = o.get("limit_price")
            if lp:
                lp_f = float(lp)
                label = f"GTC {o.get('side','?')} @ ${lp_f:,.2f}"
                fig.add_hline(
                    y=lp_f,
                    line_dash="dot",
                    line_color="#3b82f6",
                    annotation_text=label,
                    annotation_font_color="#3b82f6",
                    annotation_font_size=10,
                    row=1,
                    col=1,
                )

        # Conviction color for the title bar
        c_color = _CONVICTION_COLOR.get(conviction, "#6b7280")
        title_text = (
            f'<span style="color:{c_color};font-weight:700;">{ticker}</span>'
            f'  <span style="color:#64748b;font-size:11px;">{conviction} · {target_w}% target</span>'
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#0f172a",
            plot_bgcolor="#0f172a",
            font=dict(color="#94a3b8", size=10),
            margin=dict(l=50, r=20, t=36, b=20),
            height=340,
            width=420,
            title=dict(
                text=f"{ticker} · {conviction} · {target_w}% target",
                font=dict(size=12, color=c_color),
                x=0.02,
                xanchor="left",
            ),
            xaxis_rangeslider_visible=False,
            xaxis2_rangeslider_visible=False,
        )

        fig.update_xaxes(showgrid=False, zeroline=False)
        fig.update_yaxes(showgrid=True, gridcolor="#1e293b", zeroline=False)
        fig.update_yaxes(title_text="Price", row=1, col=1, title_font_size=9)
        fig.update_yaxes(title_text="Vol", row=2, col=1, title_font_size=9)

        include_js = "cdn" if include_plotlyjs_once else False
        include_plotlyjs_once = False

        chart_html = pio.to_html(
            fig,
            full_html=False,
            include_plotlyjs=include_js,
            config={"displayModeBar": True, "modeBarButtonsToRemove": ["lasso2d", "select2d"]},
        )
        chart_divs.append(
            f'<div style="flex:0 0 420px;">{chart_html}</div>'
        )

    return (
        '<div style="display:flex;flex-wrap:wrap;gap:16px;">'
        + "".join(chart_divs)
        + "</div>"
    )


# ---------------------------------------------------------------------------
# Main render
# ---------------------------------------------------------------------------

def render(snap: dict, output_path: Path | None = None) -> Path:
    """
    Render the full dashboard to HTML. Returns the output path.
    """
    out = output_path or OUTPUT_PATH
    out.parent.mkdir(parents=True, exist_ok=True)

    generated_at = snap.get("generated_at", datetime.now(timezone.utc).isoformat())

    account_html = _account_bar(snap.get("account", {}), snap.get("clock", {}))
    allocation_html = _allocation_chart_html(snap)
    plans_html = "".join(_card(p, snap) for p in snap.get("plans", []))
    charts_html = _build_charts_html(snap)
    orders_html = _orders_table(snap.get("open_orders", []))
    positions_html = _positions_table(snap.get("positions", []))
    local_orders_html = _local_orders_table(snap.get("local_orders", []))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Trading Dashboard — reflection</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: #020617;
      color: #e2e8f0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      padding: 20px;
    }}
    h2 {{
      font-size: 13px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: #475569;
      margin: 20px 0 10px;
      border-bottom: 1px solid #1e293b;
      padding-bottom: 6px;
    }}
    .section {{ margin-bottom: 24px; }}
  </style>
</head>
<body>
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
    <div style="font-size:22px;font-weight:700;color:#f1f5f9;">reflection · trading dashboard</div>
    <div style="font-size:11px;color:#475569;">generated {generated_at[:16].replace("T", " ")}Z</div>
  </div>

  <div class="section">
    {account_html}
  </div>

  <h2>Portfolio Allocation — Actual vs Target</h2>
  <div class="section">
    {allocation_html}
  </div>

  <h2>Positions</h2>
  <div class="section">
    {positions_html}
  </div>

  <h2>Plans &amp; Theses</h2>
  <div class="section" style="display:flex;flex-wrap:wrap;gap:12px;">
    {plans_html}
  </div>

  <h2>45-Day Price Charts · Candlestick + Volume</h2>
  <div class="section">
    {charts_html}
  </div>

  <h2>Open Broker Orders</h2>
  <div class="section">
    {orders_html}
  </div>

  <h2>Order History — Reflection's Decisions</h2>
  <div class="section" style="overflow-x:auto;">
    {local_orders_html}
  </div>

  <div style="margin-top:32px;font-size:10px;color:#1e293b;text-align:center;">
    reflection trading dashboard · auto-generated · not financial advice
  </div>
</body>
</html>"""

    out.write_text(html)
    return out
