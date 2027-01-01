"""The /demo-boxes page: who signed up, whose box is up, who is here, send.

One form. Each person is a card with a tick box for "here today" (all
ticked at first; the originator unticks no-shows). Three buttons act on
the whole list: save the ticks, check every box, and email a sign-in to
every ticked person whose box is ready and who has not been sent one.
The routes are in app.py; this module draws the body.
"""
from __future__ import annotations

import html
import time
from typing import Any



def _esc(s: object) -> str:
    return html.escape(str(s), quote=True)


def _ago(ts: "float | None", now: float) -> str:
    if not ts:
        return ""
    s = max(0, int(now - ts))
    return f"{s}s ago" if s < 90 else (f"{s // 60} min ago" if s < 5400 else f"{s // 3600} h ago")


def _status_line(r: "dict[str, Any]", now: float) -> "tuple[str, str]":
    """``(tone, text)`` for a person's box."""
    st = r["status"]
    if st == "failed":
        return "bad", f"Box failed: {r['detail']}"
    if st == "ready":
        if r["check_ok"] is None:
            return "warn", "Box ready, not checked yet"
        if r["check_ok"]:
            return "ok", f"Box up, checked {_ago(r['check_at'], now)}"
        return "bad", f"Check failed: {r['check_detail']} ({_ago(r['check_at'], now)})"
    return "warn", {"signed_up": "No box yet", "provisioning": "Box is being made",
                    "destroyed": "Box destroyed"}.get(st, st)


def _sent_line(r: "dict[str, Any]", now: float) -> "tuple[str, str]":
    if r["send_error"]:
        return "bad", f"Send failed: {r['send_error']}"
    if r["sent_at"]:
        return "ok", f"Sign-in sent {_ago(r['sent_at'], now)}"
    return "muted", "Not sent"


def render_body(rows: "list[dict[str, Any]]", *, msg: str = "", now: "float | None" = None) -> str:
    now = time.time() if now is None else now
    live = [r for r in rows if r["status"] != "destroyed"]
    ready = [r for r in live if r["status"] == "ready"]
    to_send = [r for r in ready if r["present"] and not r["sent_at"]]
    cards = []
    for r in live:
        tone, line = _status_line(r, now)
        stone, sline = _sent_line(r, now)
        cards.append(
            '<label class="card dbx-row" style="display:flex;gap:12px;align-items:flex-start;'
            'min-height:44px;margin:8px 0">'
            f'<input type="checkbox" name="present" value="{_esc(r["email"])}" '
            f'{"checked" if r["present"] else ""} style="width:24px;height:24px;flex:none;margin-top:2px">'
            '<span style="min-width:0;flex:1">'
            f'<b>{_esc(r["name"] or r["email"])}</b>'
            f'<span class="muted" style="display:block;overflow-wrap:anywhere">{_esc(r["email"])}</span>'
            f'<span style="display:block;color:var(--{tone if tone != "muted" else "muted"})">{_esc(line)}</span>'
            f'<span class="muted" style="display:block;color:var(--{stone if stone != "muted" else "muted"})">'
            f'{_esc(sline)}</span></span></label>')
    note = f'<div class="card" role="status">{_esc(msg)}</div>' if msg else ""
    empty = ('<div class="card muted">No sign-ups yet. Run Read sign-ups to load the list.</div>'
             if not live else "")
    btn = ('style="min-height:44px;font-size:16px;padding:0 16px;margin:4px 8px 4px 0"')
    return (
        '<h2>Demo boxes</h2>'
        f'{note}'
        f'<div class="muted">{len(live)} signed up, {len(ready)} boxes ready, '
        f'{len(to_send)} still to send.</div>'
        '<form method="post" action="/demo-boxes" autocomplete="off">'
        f'<div style="margin:12px 0">'
        f'<button type="submit" name="action" value="sync" {btn}>Read sign-ups</button>'
        f'<button type="submit" name="action" value="save" {btn}>Save ticks</button>'
        f'<button type="submit" name="action" value="check" {btn}>Check boxes</button>'
        f'<button type="submit" name="action" value="send" {btn} '
        f'onclick="return confirm(\'Email a sign-in to every ticked person now?\')">'
        f'Send sign-ins ({len(to_send)})</button></div>'
        f'{empty}{"".join(cards)}</form>'
        '<div class="muted">Ticked people whose box is ready get an email with a one-tap '
        'sign-in to their own box. The link works once, for about 3 hours. Make the boxes '
        'before the demo with <code>bin/demo-boxes provision</code>.</div>'
        '<div class="kv"><a href="/">Back to the dashboard</a></div>')
