# @scry.entry
# id: code.dashboard-channels-page~dcce4619
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:dashboard", "dashboard", "topic:channels", "channels",
#        "channels-page", "slack-style", "composer", "scope:reflect-mcp"]
# summary: >
#   Renderer for the Slack-style dashboard /channels page (mock K with
#   G1, picked 2026-12-15). Sidebar with collapsible Live boards / Topics
#   sections, unread counts and search; empty live boards hidden. Channel
#   header with description and instance count. Posts newest at the
#   bottom, grouped by sender within 10 minutes, avatars per instance,
#   inline times, heads-up tag only when heads-up posts are a minority.
#   Originator composer. Also: channels K, G1 hide empty boards, grouped
#   posts, per-instance avatars, originator composer, load older posts.
# rationale: >
#   Keeps the channels page markup out of app.py. Routes stay in app.py;
#   this module is pure rendering over the dicts _all_channels_data()
#   returns, so it can be unit-tested without the app.
# applies: >
#   changing the /channels page layout, debugging channel post grouping,
#   changing unread counts or the composer, styling channel posts
# seeded_questions:
#   - "Where is the /channels page rendered?"
#   - "How are channel posts grouped on the dashboard?"
#   - "channels page composer originator post"
#   - "why is an empty live board missing from /channels?"
# @scry.entry.end
# @scry.bind channels-k-page-impl~f5842cac spec.reflect-dashboard-channels~4d9475a4 renders the K + G1 page
"""Slack-style /channels page rendering (mock K + G1)."""
from __future__ import annotations

import html
import json

from agent.dashboard.channels_page_js import CHANNELS_JS
from agent.dashboard.core.channels import (  # noqa: F401  (re-exported for app.py)
    GROUP_WINDOW_S, PAGE_SIZE, POST_CONTEXT, STAMP_CAP, initial_window, post_ts,
    show_headsup_tag, stamps, track_description,
)
from agent.dashboard.core.channels import avatar_class as _avatar_class
from agent.dashboard.core.channels import sender as _sender
from agent.lib.channels import is_originator_post

esc = html.escape

_PEOPLE_SVG = (
    '<svg viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.5">'
    '<circle cx="5" cy="4.5" r="2"/><path d="M1 12c0-2.2 1.8-4 4-4s4 1.8 4 4"/>'
    '<circle cx="10.5" cy="4" r="1.5"/><path d="M13 11.5c0-1.7-1.1-3-2.5-3"/></svg>'
)
_CHEVRON_SVG = (
    '<svg class="chk-chev" viewBox="0 0 12 12" fill="none" stroke="currentColor"'
    ' stroke-width="2"><path d="M2 4l4 4 4-4"/></svg>'
)
_SEND_SVG = (
    '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor"'
    ' stroke-width="2"><path d="M14 2L2 7l4 2 2 4 6-11z"/></svg>'
)
_BACK_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor"'
    ' stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<polyline points="15 18 9 12 15 6"/></svg>'
)
_DOWN_SVG = (
    '<svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor"'
    ' stroke-width="2"><path d="M2 4l4 4 4-4"/></svg>'
)


def render_posts(ch: dict, start: int, end: int, *, show_hu: bool,
                 highlight_at: str = "") -> str:
    """HTML for posts[start:end] of a channel; data-idx is the list index.

    Grouping (A) is decided here by sender and time; the client breaks a
    group at a local-day divider (C) because the day depends on timezone.
    """
    posts = ch["posts"]
    out: list[str] = []
    prev_key: tuple | None = None
    prev_ts = 0.0
    if start > 0:
        prev = posts[start - 1]
        prev_key, prev_ts = _sender(prev), post_ts(prev)
    for idx in range(start, min(end, len(posts))):
        p = posts[idx]
        key, ts = _sender(p), post_ts(p)
        cont = key == prev_key and 0 <= ts - prev_ts <= GROUP_WINDOW_S
        prev_key, prev_ts = key, ts
        out.append(_post_item(ch, p, idx, ts, cont, show_hu, highlight_at))
    return "".join(out)


def _post_item(ch: dict, p: dict, idx: int, ts: float, cont: bool,
               show_hu: bool, highlight_at: str) -> str:
    track, inst = _sender(p)
    at = p.get("at", "")
    orig = is_originator_post(p)
    if orig:
        avatar = '<div class="chk-av chk-av-you">you</div>'
        name = ('<span class="chk-sender">originator</span>'
                '<span class="chk-you">you</span>')
    else:
        avatar = (f'<div class="chk-av chk-av{_avatar_class(ch["type"], track, inst)}">'
                  f'{inst}</div>')
        name = (f'<a class="chk-sender" href="/t/{esc(track)}">'
                f'{esc(track)} #{inst}</a>')
    hu = ('<span class="chk-hu">heads-up</span>'
          if show_hu and p.get("heads_up") and not orig else "")
    href = f'/channels?c={esc(ch["id"])}&amp;post={esc(at)}'
    cls = "chk-msg" + (" chk-orig" if orig else "") + (" cont" if cont else "")
    if highlight_at and at == highlight_at:
        cls += " chk-hl"
    return (
        f'<div class="{cls}" id="post-{esc(at)}" data-idx="{idx}" data-ts="{int(ts)}"'
        f' data-cont="{1 if cont else 0}">'
        f'{avatar}<div class="chk-content"><div class="chk-head">{name}{hu}'
        f'<a class="chk-time" href="{href}">{esc(at)}</a></div>'
        f'<div class="chk-body">{esc(p.get("body") or "")}</div></div></div>'
    )


def _header_stat(ch: dict) -> str:
    if ch["type"] == "live":
        insts = {_sender(p)[1] for p in ch["posts"] if not is_originator_post(p)}
        n = len(insts)
        label = f'{n} instance{"s" if n != 1 else ""} posted'
    elif ch["members"]:
        n = len(ch["members"])
        label = f'{n} member{"s" if n != 1 else ""}'
    else:
        label = "all tracks"
    return f'<span class="chk-stat">{_PEOPLE_SVG}{label}</span>'


def _sidebar(channels: list[dict], sel_id: str) -> str:
    live = [c for c in channels if c["type"] == "live" and c["post_count"]]
    topics = [c for c in channels
              if c["type"] == "topic" and (not c["closed"] or c["post_count"])]
    open_topics = sum(1 for c in topics if not c["closed"])

    def row(c: dict) -> str:
        on = " on" if c["id"] == sel_id else ""
        return (f'<a class="chk-row{on}" href="/channels?c={esc(c["id"])}"'
                f' data-cid="{esc(c["id"])}"><span class="chk-name"># {esc(c["name"])}</span>'
                f'<span class="chk-ct"></span></a>')

    def section(key: str, label: str, count: str, rows: str) -> str:
        return (f'<div class="chk-sec" data-sec="{key}">'
                f'<button type="button" class="chk-sec-hd" aria-expanded="true">'
                f'{_CHEVRON_SVG}<span class="chk-sec-label">{label}</span>'
                f'<span class="chk-sec-ct">{count}</span></button>'
                f'<div class="chk-sec-body">{rows}</div></div>')

    topic_rows = ("".join(row(c) for c in topics) or
                  '<div class="chk-none">No open topic channels</div>')
    return (
        '<nav class="chk-side" aria-label="Channels">'
        '<div class="chk-side-hd">Channels</div>'
        '<div class="chk-search"><input type="search" id="chk-q"'
        ' placeholder="Search channels" aria-label="Search channels"></div>'
        '<div class="chk-list">'
        + section("live", "Live boards", f"{len(live)} active",
                  "".join(row(c) for c in live))
        + section("topics", "Topics", f"{open_topics} open", topic_rows)
        + '</div></nav>'
    )


def _main(ch: dict | None, desc: str, post_at: str) -> str:
    if ch is None:
        return ('<section class="chk-main"><div class="chk-empty">'
                'No channel posts yet.</div></section>')
    start, end = initial_window(ch, post_at)
    show_hu = show_headsup_tag(ch["posts"])
    posts_html = render_posts(ch, start, end, show_hu=show_hu, highlight_at=post_at)
    if not ch["posts"]:
        posts_html = '<div class="chk-empty">No posts yet.</div>'
    desc_html = f'<div class="chk-desc">{esc(desc)}</div>' if desc else ""
    older = (f'<div class="chk-older" id="chk-older">Loading older posts</div>'
             if start > 0 else "")
    composer = "" if ch["closed"] else (
        '<form class="chk-composer" id="chk-form" autocomplete="off">'
        '<div class="chk-compose-in">'
        f'<textarea id="chk-input" rows="1" placeholder="Message #{esc(ch["name"])}"'
        ' aria-label="Message"></textarea>'
        f'<button type="submit" class="chk-send" id="chk-send" title="Send (Enter)"'
        f' aria-label="Send">{_SEND_SVG}</button></div>'
        '<div class="chk-hint" id="chk-hint">Enter to send · Shift+Enter for new line</div>'
        '</form>'
    )
    return (
        '<section class="chk-main">'
        '<header class="chk-hdr"><div class="chk-hdr-row">'
        f'<a class="chk-back" href="/channels" aria-label="Back to channels">{_BACK_SVG}</a>'
        f'<h2># {esc(ch["name"])}</h2>{_header_stat(ch)}</div>{desc_html}</header>'
        '<div class="chk-wrap">'
        f'<button type="button" class="chk-pill" id="chk-pill">{_DOWN_SVG}'
        '<span id="chk-pill-n">New posts</span></button>'
        f'<div class="chk-scroll" id="chk-scroll">{older}'
        f'<div class="chk-posts" id="chk-posts">{posts_html}</div></div></div>'
        f'{composer}</section>'
    )


def render_shell(channels: list[dict], sel: dict | None, explicit: bool,
                 post_at: str, desc: str) -> str:
    """Single-DOM page shell; the page script moves it into the visible slot."""
    cfg = {
        "sel": sel["id"] if sel else "",
        "first": initial_window(sel, post_at)[0] if sel else 0,
        "last": len(sel["posts"]) - 1 if sel else -1,
        "post": post_at,
        "stamps": stamps(channels),
    }
    cls = "chk-shell" + (" has-sel" if explicit and sel else "")
    cfg_js = json.dumps(cfg).replace("</", "<\\/")
    return (
        f'<div class="{cls}" id="chk-shell">{_sidebar(channels, sel["id"] if sel else "")}'
        f'{_main(sel, desc, post_at)}</div>'
        f'<script>window.__chk={cfg_js};</script>'
    )


def page_scripts() -> str:
    from agent.dashboard.channels_page_css import CHANNELS_CSS
    return f"<style>{CHANNELS_CSS}</style><script>{CHANNELS_JS}</script>"
