# @scry.entry
# id: code.md-render-email~2f8ab093
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:reflect", "reflect", "topic:email", "email",
#        "topic:markdown", "markdown", "topic:inbox", "inbox",
#        "md-render", "email-html", "inline-styles", "markdown-it"]
# summary: >
#   Shared Markdown-to-email-HTML renderer. render_markdown_email() converts
#   Markdown to inline-styled HTML suitable for Gmail/Apple Mail on mobile.
#   truncate_at_block_boundary() cuts long messages cleanly at paragraph
#   breaks. Used by inbox_notifier._build_body(). html=False throughout to
#   block raw HTML injection from message content. Also: md_render,
#   render_markdown_email, truncate_at_block_boundary, inline styles email,
#   MarkdownIt email, gmail html, email dark mode, inbox notification html.
# rationale: >
#   Centralises the MarkdownIt instance and inline-style logic so inbox_notifier
#   and any future email surface share one renderer. Without this, each caller
#   would independently reinvent the MD setup and risk diverging config.
# applies: >
#   rendering Markdown in email, adding new email notification surfaces,
#   testing inline-styled HTML output, debugging Gmail rendering of reflect
#   notifications
# seeded_questions:
#   - "How does reflect render Markdown in email?"
#   - "shared Markdown email renderer reflect"
#   - "render_markdown_email"
#   - "truncate_at_block_boundary"
#   - "MarkdownIt email inline styles"
# @scry.entry.end
"""
Shared Markdown-to-email-HTML renderer for the reflect substrate.

Produces inline-styled HTML suitable for email clients (Gmail, Apple Mail
on iPhone) that strip <style> blocks. Styles are inlined per element after
rendering so the email displays correctly without a stylesheet.

html=False throughout — raw HTML tags in messages are escaped, not rendered.
This prevents XSS from untrusted message content.
"""
from __future__ import annotations

import re

from markdown_it import MarkdownIt

# One module-level MarkdownIt instance; config matches the dashboard (MD in
# agent/scripts/reflect_dashboard.py) so both surfaces render identically.
_MD = MarkdownIt("commonmark", {"html": False, "linkify": True}).enable(
    ["table", "strikethrough", "linkify"]
)

# ---------------------------------------------------------------------------
# Per-element inline styles
# ---------------------------------------------------------------------------
# Keep background colors neutral and avoid a hard-coded white page background
# so the email degrades gracefully in Gmail dark mode.

_H1 = "font-size:20px;font-weight:bold;margin:16px 0 8px;line-height:1.3"
_H2 = "font-size:18px;font-weight:bold;margin:14px 0 6px;line-height:1.3"
_H3 = "font-size:16px;font-weight:bold;margin:12px 0 4px;line-height:1.3"
_P  = "margin:0 0 12px;line-height:1.6"
_UL = "margin:0 0 12px;padding-left:24px"
_OL = "margin:0 0 12px;padding-left:24px"
_LI = "margin-bottom:4px;line-height:1.6"
_CODE = (
    "font-family:ui-monospace,SFMono-Regular,monospace;"
    "background:#f0f0f0;padding:1px 4px;border-radius:3px;font-size:14px"
)
_PRE = (
    "font-family:ui-monospace,SFMono-Regular,monospace;"
    "background:#f0f0f0;padding:12px;border-radius:4px;"
    "overflow-x:auto;font-size:13px;line-height:1.4;margin:0 0 12px"
)
_BQ    = "border-left:3px solid #aaa;margin:0 0 12px;padding:4px 12px"
_TABLE = "border-collapse:collapse;width:100%;margin:0 0 12px"
_TH    = (
    "border:1px solid #ccc;padding:6px 10px;"
    "background:#f5f5f5;text-align:left;font-size:14px"
)
_TD    = "border:1px solid #ccc;padding:6px 10px;font-size:14px"
_A     = "color:#0066cc"
_HR    = "border:none;border-top:1px solid #ddd;margin:16px 0"


def _apply_styles(h: str) -> str:
    """
    Add inline styles to markdown-it rendered HTML.

    Order matters: pre-code blocks are handled first (before the generic
    <code> replacement) so inner <code> inside <pre> gets
    font-family:inherit rather than the inline-code background colour.
    """
    # 1. fenced code blocks: <pre><code class="language-X">
    #    markdown-it emits this pattern for ```lang blocks.
    #    Strip the class (no syntax highlighting in email) and neutralise
    #    the inner code element so it inherits pre's font without background.
    h = re.sub(
        r'<pre><code[^>]*>',
        f'<pre style="{_PRE}"><code style="font-family:inherit;background:none">',
        h,
    )

    # 2. simple open-tag replacements (markdown-it emits clean tags here,
    #    no existing attributes on these elements)
    for tag, style in [
        ("h1", _H1), ("h2", _H2), ("h3", _H3),
        ("p",  _P),  ("ul", _UL), ("ol", _OL), ("li", _LI),
        ("code", _CODE),  # standalone inline code (not inside pre — already handled)
        ("blockquote", _BQ),
        ("table", _TABLE), ("th", _TH), ("td", _TD),
        ("hr", _HR),
    ]:
        if style:
            h = h.replace(f"<{tag}>", f'<{tag} style="{style}">')

    # 3. <a href="..."> — markdown-it always produces href as the first attr
    h = re.sub(
        r'<a href=(["\'][^"\']*["\'])>',
        lambda m: f'<a href={m.group(1)} style="{_A}">',
        h,
    )

    return h


def render_markdown_email(text: str) -> str:
    """
    Render *text* (Markdown) to email-safe inline-styled HTML.

    Returns a bare HTML fragment (no <html>/<body> wrapper). The caller
    is responsible for wrapping it in an outer <div> with font and width.
    html=False prevents raw HTML injection from untrusted message content.
    """
    raw = _MD.render(text)
    return _apply_styles(raw)


def truncate_at_block_boundary(text: str, limit: int = 4000) -> tuple[str, bool]:
    """
    Truncate *text* at the last blank line within *limit* characters.

    Returns ``(possibly-truncated text, was_truncated)``.  A blank line
    (``\\n\\n``) is a paragraph break in Markdown; cutting there avoids
    leaving a broken table row, code fence, or mid-sentence cut.

    If no blank line exists within *limit*, falls back to cutting at
    *limit* directly.
    """
    if len(text) <= limit:
        return text, False
    chunk = text[:limit]
    last_break = chunk.rfind("\n\n")
    if last_break > 100:          # don't cut before the first 100 chars
        return chunk[:last_break], True
    return chunk, True
