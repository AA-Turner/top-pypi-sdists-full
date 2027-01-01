# @scry.entry
# id: code.dashboard-md-pdf~bd35a9c6
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:pdf", "pdf",
#        "topic:markdown", "markdown", "topic:file-explorer",
#        "file-explorer", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   Makes a PDF of one Markdown file for GET /api/v1/fs/pdf. The text goes
#   through the dashboard's own renderer (the file page's body_html), into
#   a light print page, printed by headless Chromium with page scripts off
#   and every network request blocked. Images that are files on the box
#   are put in as data URIs under the same path guard as the page; remote
#   images become a link. A block that is too wide is shrunk to the page:
#   a text diagram keeps its lines, other code wraps, a table shrinks and
#   then breaks words. One render at a time. Also: Markdown to PDF,
#   Download PDF, print theme, md_pdf, render_pdf, file_pdf, Playwright
#   page.pdf, ASCII diagram fit, wide table, half-letter page, PdfBusy.
# rationale: >
#   The originator asked to download any Markdown file as a rendered PDF
#   and reads it on a phone.
# applies: >
#   changing how a downloaded PDF looks, debugging a failed or slow PDF,
#   making a PDF of other dashboard content
# seeded_questions:
#   - "How is a Markdown file turned into a PDF?"
#   - "Why is a diagram small in the downloaded PDF?"
#   - "download pdf route renderer playwright images network blocked"
# @scry.entry.end
"""A Markdown file as a PDF, drawn by the dashboard's renderer."""
from __future__ import annotations

import base64
import html as _html
import os
import posixpath
import re
import threading
from pathlib import Path
from typing import Callable
from urllib.parse import parse_qs, quote, unquote, urlsplit

from agent.dashboard.core import fs as core

MAX_TEXT_BYTES = 2 * 1024 * 1024
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGES_BYTES = 30 * 1024 * 1024
RENDER_TIMEOUT_MS = 45_000
WAIT_SECONDS = 30.0

# Half-letter: 11pt text reads on a phone without zoom and prints on Letter.
PAGE_W_IN, PAGE_H_IN, SIDE_IN = 5.5, 8.5, 0.4
CONTENT_PX = int((PAGE_W_IN - 2 * SIDE_IN) * 96)

_ONE_AT_A_TIME = threading.BoundedSemaphore(1)


class PdfBusy(RuntimeError):
    """Another PDF has been rendering for too long to wait for."""


_IMG_RE = re.compile(r"<img\b[^>]*?>")
_ATTR_RE = re.compile(r'\b(src|alt)="([^"]*)"')
_HREF_RE = re.compile(r'(<a\b[^>]*?\bhref=")([^"]*)(")')


def _local_image(src: str, root: Path, folder: Path) -> Path | None:
    """The image file an <img src> names on this box, or None."""
    parts = urlsplit(src)
    path = unquote(parts.path)
    if parts.scheme or parts.netloc or not path:
        return None
    if path == "/api/v1/fs/raw":
        path = "/" + (parse_qs(parts.query).get("path") or [""])[0]
    elif path.startswith("/fs/"):
        path = path[3:]
    if "\x00" in path:
        return None
    if path.startswith("/"):
        p = Path(path) if path.startswith(str(root) + "/") else root / path.lstrip("/")
    else:
        p = folder / path
    if p.suffix.lower() not in core.IMAGE_TYPES or not core.allowed(p, root) or not p.is_file():
        return None
    return p


def inline_images(body: str, root: Path, folder: Path) -> str:
    """Every <img> as a data URI, or as words where its bytes cannot be had."""
    spent = 0

    def one(m: re.Match) -> str:
        nonlocal spent
        attrs = {k: _html.unescape(v) for k, v in _ATTR_RE.findall(m.group(0))}
        src, alt = attrs.get("src", ""), attrs.get("alt", "")
        if src.startswith("data:image/"):
            return m.group(0)
        if src.startswith(("http://", "https://")):
            return (f'<a class="noimg" href="{_html.escape(src)}">'
                    f'Image on the web: {_html.escape(alt or src)}</a>')
        p = _local_image(src, root, folder)
        if p is not None:
            size = p.stat().st_size
            if size <= MAX_IMAGE_BYTES and spent + size <= MAX_IMAGES_BYTES:
                spent += size
                data = base64.b64encode(p.read_bytes()).decode("ascii")
                return (f'<img alt="{_html.escape(alt)}" '
                        f'src="data:{core.IMAGE_TYPES[p.suffix.lower()]};base64,{data}">')
        return f'<span class="noimg">Image not included: {_html.escape(alt or src)}</span>'

    return _IMG_RE.sub(one, body)


def absolute_links(body: str, base: str, folder_rel: str) -> str:
    """Links that only work on the dashboard, made to work from a saved file."""
    def one(m: re.Match) -> str:
        href = _html.unescape(m.group(2))
        parts = urlsplit(href)
        if parts.scheme or parts.netloc or href.startswith("#") or not href:
            return m.group(0)
        if href.startswith("/"):
            full = base + href
        else:
            joined = posixpath.normpath(posixpath.join(folder_rel, parts.path))
            full = f"{base}/fs/{quote(unquote(joined), safe='/~')}"
            if parts.fragment:
                full += "#" + parts.fragment
        return m.group(1) + _html.escape(full) + m.group(3)

    return _HREF_RE.sub(one, body)


_CSS = """
html { font-size: 11pt; }
body { margin: 0; color: #1c1b19; background: #fff; line-height: 1.45;
  font-family: "Liberation Serif", "DejaVu Serif", serif; overflow-wrap: break-word; }
h1, h2, h3, h4, h5, h6 { font-family: "Liberation Sans", "DejaVu Sans", sans-serif;
  line-height: 1.2; margin: 1.1em 0 .45em; break-after: avoid; }
h1 { font-size: 1.55rem; border-bottom: 1.5px solid #1c1b19; padding-bottom: .2em; }
h2 { font-size: 1.28rem; border-bottom: .75px solid #c9c4b8; padding-bottom: .15em; }
h3 { font-size: 1.1rem; }
h4, h5, h6 { font-size: 1rem; }
body > :first-child { margin-top: 0; }
p, ul, ol, blockquote, pre, table { margin: 0 0 .65em; }
ul, ol { padding-left: 1.4em; }
li > p { margin-bottom: .2em; }
a { color: #1d4f91; text-decoration: underline; }
blockquote { margin-left: 0; padding-left: .8em; border-left: 3px solid #c9c4b8; color: #4c4942; }
code, pre { font-family: "DejaVu Sans Mono", "Liberation Mono", monospace; }
code { font-size: .86em; background: #f2f0ea; border-radius: 2px; padding: 0 .15em; }
pre { font-size: 8.5pt; line-height: 1.3; background: #f6f5f0; border: .75px solid #ddd9ce;
  border-radius: 3px; padding: 6px 8px; white-space: pre-wrap; overflow-wrap: anywhere; }
pre code { font-size: inherit; background: none; padding: 0; }
pre.diagram { white-space: pre; overflow-wrap: normal; }
pre.together { break-inside: avoid; }
table { border-collapse: collapse; width: 100%; font-size: 9pt; line-height: 1.35; }
th, td { border: .75px solid #c9c4b8; padding: 3px 5px; text-align: left; vertical-align: top; }
th { background: #efede6; font-family: "Liberation Sans", "DejaVu Sans", sans-serif; }
tr { break-inside: avoid; }
thead { display: table-header-group; }
hr { border: 0; border-top: .75px solid #c9c4b8; margin: 1em 0; }
img { max-width: 100%; max-height: 7.2in; height: auto; }
svg.i { width: .85em; height: .85em; vertical-align: -.08em; }
.noimg { color: #6b675e; font-style: italic; }
.dr-files { border: .75px solid #c9c4b8; border-radius: 3px; padding: 6px 8px;
  margin-top: 1.4em; font-family: "Liberation Sans", "DejaVu Sans", sans-serif; font-size: 8.5pt; }
.dr-files-hdr { font-weight: bold; margin-bottom: .3em; }
.dr-file { display: flex; gap: 5px; margin-top: .3em; color: inherit; text-decoration: none; }
.dr-file-body, .dr-file-meta { display: block; min-width: 0; overflow-wrap: anywhere; }
.dr-file-title { display: block; color: #1d4f91; }
.pill { margin-right: .5em; color: #6b675e; }
.muted { color: #6b675e; white-space: normal !important; }
.note { color: #6b675e; font-style: italic; }
"""

# Runs in the printing page. A block wider than the page is shrunk until it
# fits. A text diagram keeps its lines. Other code wraps (the style's
# default) unless a small shrink keeps its lines. A table shrinks, and
# breaks inside words only when shrinking was not enough.
_FIT_JS = """
() => {
  const DIAGRAM = /[\\u2500-\\u257F\\u25B2\\u25BC\\u25BA\\u25C4]|\\+[-=]{2,}|<-{2,}|-{2,}>|^\\s*\\|.*\\|\\s*$/m;
  const over = (el) => el.scrollWidth > el.clientWidth + 1;
  const px = (el) => parseFloat(getComputedStyle(el).fontSize);
  const shrink = (el, floor) => {
    let size = px(el);
    while (over(el) && size > floor) { size -= 0.25; el.style.fontSize = size + 'px'; }
    return !over(el);
  };
  for (const pre of document.querySelectorAll('pre')) {
    const text = pre.textContent || '';
    const plain = !/language-(?!text|ascii|txt|diagram)/.test(pre.innerHTML.slice(0, 80));
    if (plain && DIAGRAM.test(text)) {
      pre.classList.add('diagram');
      shrink(pre, 4);
      if (over(pre)) pre.classList.remove('diagram');
      // Kept on one page only when it fits one: a longer one must break.
      else if (pre.offsetHeight < 600) pre.classList.add('together');
      continue;
    }
    pre.style.whiteSpace = 'pre';
    pre.style.overflowWrap = 'normal';
    if (!shrink(pre, px(pre) * 0.82)) {
      pre.style.fontSize = '';
      pre.style.whiteSpace = '';
      pre.style.overflowWrap = '';
    }
  }
  const width = document.body.clientWidth;
  for (const table of document.querySelectorAll('table')) {
    const wide = () => table.getBoundingClientRect().width > width + 1;
    let size = px(table);
    while (wide() && size > 7) { size -= 0.25; table.style.fontSize = size + 'px'; }
    if (wide()) table.style.overflowWrap = 'anywhere';
    while (wide() && size > 5) { size -= 0.25; table.style.fontSize = size + 'px'; }
  }
}
"""


def print_page(title: str, body: str) -> str:
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; "
            "style-src 'unsafe-inline'; img-src data:\">"
            f"<title>{_html.escape(title)}</title><style>{_CSS}</style></head>"
            f"<body>{body}</body></html>")


def file_page(root: Path, p: Path, rel: str, render_md: Callable[[str], str], base: str) -> str:
    """The print page of the Markdown file ``p`` (``rel`` under ``root``)."""
    with p.open("rb") as fh:
        data = fh.read(MAX_TEXT_BYTES + 1)
    text = data[:MAX_TEXT_BYTES].decode("utf-8", errors="replace")
    _fm, body, _first = core.markdown_parts(text)
    html = render_md(body)
    html = inline_images(html, root, p.parent)
    html = absolute_links(html, base, posixpath.dirname(rel))
    if len(data) > MAX_TEXT_BYTES:
        html += '<p class="note">The file is longer than this PDF: it was cut at 2 MB.</p>'
    return print_page(p.name, html)


def render_pdf(page_html: str, name: str) -> bytes:
    """Print ``page_html``; ``name`` and the page number go in the footer."""
    if not _ONE_AT_A_TIME.acquire(timeout=WAIT_SECONDS):
        raise PdfBusy("Another PDF is being made. Try again in a moment.")
    try:
        return _print(page_html, name)
    finally:
        _ONE_AT_A_TIME.release()


def _print(page_html: str, name: str) -> bytes:
    from playwright.sync_api import sync_playwright

    footer = ('<div style="width:100%;padding:0 0.4in;font-family:sans-serif;font-size:7px;'
              'color:#6b675e;display:flex;justify-content:space-between">'
              f'<span>{_html.escape(name)}</span>'
              '<span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>')
    env = {k: v for k, v in os.environ.items()
           if not any(s in k.upper() for s in ("KEY", "TOKEN", "SECRET", "PASSWORD"))}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(env=env, timeout=RENDER_TIMEOUT_MS)
        try:
            context = browser.new_context(java_script_enabled=False,
                                          viewport={"width": CONTENT_PX, "height": 900})
            context.set_default_timeout(RENDER_TIMEOUT_MS)
            # The page needs nothing from the network: images are data URIs.
            context.route("**/*", lambda route: route.abort())
            page = context.new_page()
            page.emulate_media(media="print")
            page.set_content(page_html, wait_until="load")
            page.evaluate(_FIT_JS)
            return page.pdf(
                width=f"{PAGE_W_IN}in", height=f"{PAGE_H_IN}in", print_background=True,
                margin={"top": "0.45in", "bottom": "0.55in",
                        "left": f"{SIDE_IN}in", "right": f"{SIDE_IN}in"},
                display_header_footer=True, header_template="<span></span>",
                footer_template=footer)
        finally:
            browser.close()
