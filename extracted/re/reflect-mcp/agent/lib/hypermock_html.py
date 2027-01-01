# @scry.entry
# id: code.hypermock-html~c882349e
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:hypermock", "hypermock", "topic:mocks", "mocks", "topic:html", "html", "topic:security", "security", "scope:lib", "lib"]
# summary: >
#   Turns a model's reply into a hypermock page: cuts Markdown fences, puts a
#   Content-Security-Policy meta first in the head (no network, no form post),
#   adds the product theme's variables, replaces symbol icons with inline Lucide
#   SVG and removes emoji, adds the theme label, and writes the scry marker
#   comment. Also the "still making it" and error pages. Also: hypermock html,
#   clean model output, meta CSP, emoji to SVG, symbol icons, marker comment,
#   placeholder page.
# rationale: >
#   The page is model-written HTML served on the dashboard's own host, so it
#   gets no network access, and the no-emoji rule is enforced by code.
# applies: changing what a hypermock file holds, debugging a mock that does not render
# seeded_questions:
#   - "Why can a hypermock not load a web font or an image URL?"
#   - "Where are emoji removed from hypermocks?"
# @scry.entry.end
"""Model reply -> the hypermock's index.html."""
from __future__ import annotations

import html
import json
import re

CSP = ("default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
       "img-src data:; font-src data:; form-action 'none'; base-uri 'none'")

_LUCIDE = {
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "x": '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    "arrow-right": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    "arrow-left": '<path d="m12 19-7-7 7-7"/><path d="M19 12H5"/>',
    "star": ('<path d="m12 2 3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14'
             ' 2 9.27l6.91-1.01z"/>'),
    "play": '<path d="m6 3 14 9-14 9z"/>',
    "chevron-down": '<path d="m6 9 6 6 6-6"/>',
    "chevron-up": '<path d="m18 15-6-6-6 6"/>',
    "menu": '<path d="M4 6h16"/><path d="M4 12h16"/><path d="M4 18h16"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "plus": '<path d="M5 12h14"/><path d="M12 5v14"/>',
    "heart": ('<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2'
              '-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>'),
}
_SYMBOLS = {
    "\u2713": "check", "\u2714": "check", "\u2705": "check",
    "\u2715": "x", "\u2716": "x", "\u2717": "x", "\u2718": "x", "\u274c": "x",
    "\u2192": "arrow-right", "\u279c": "arrow-right", "\u2190": "arrow-left",
    "\u2605": "star", "\u2606": "star", "\u2b50": "star",
    "\u25b6": "play", "\u25ba": "play", "\u25bc": "chevron-down", "\u25be": "chevron-down",
    "\u25b2": "chevron-up", "\u2630": "menu", "\U0001f50d": "search",
    "\u2795": "plus", "\uff0b": "plus", "\u2764": "heart", "\u2665": "heart",
}
_ENTITIES = {"rarr": "\u2192", "larr": "\u2190", "check": "\u2713", "starf": "\u2605",
             "star": "\u2606", "cross": "\u2717"}
_PICTO = re.compile("[\U0001F000-\U0001FAFF\u2190-\u21ff\u2300-\u23ff\u25a0-\u27bf"
                    "\u2900-\u297f\u2b00-\u2bff\ufe0f\u200d\u20e3]")
_PARTS = re.compile(r"(<script\b.*?(?:</script>|$)|<style\b.*?(?:</style>|$)|<!--.*?-->|<[^>]*>)",
                    re.S | re.I)


def icon(name: str) -> str:
    return ('<svg viewBox="0 0 24 24" width="1em" height="1em" fill="none" stroke="currentColor" '
            'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" '
            f'style="display:inline;vertical-align:-0.125em">{_LUCIDE[name]}</svg>')


def _entity(m: re.Match) -> str:
    body = m.group(1)
    if body.startswith("#"):
        try:
            code = int(body[2:], 16) if body[1:2].lower() == "x" else int(body[1:])
            char = chr(code)
        except (ValueError, OverflowError):
            return m.group(0)
        return char if char in _SYMBOLS or _PICTO.match(char) else m.group(0)
    return _ENTITIES.get(body, m.group(0))


def no_symbol_icons(markup: str) -> str:
    """Symbol icons in text become Lucide SVG; emoji elsewhere are removed."""
    out = []
    in_title = False
    for i, part in enumerate(_PARTS.split(markup)):
        if i % 2:
            low = part[:8].lower()
            in_title = low.startswith(("<title", "<option", "<textare"))
            out.append(_PICTO.sub("", part))
            continue
        text = re.sub(r"&(#[xX]?[0-9a-fA-F]+|[a-z]+);", _entity, part)
        if text.strip() in ("\u00d7", "&times;"):
            text = icon("x")
        elif not in_title:  # an SVG cannot sit in a title or an option
            for char, name in _SYMBOLS.items():
                if char in text:
                    text = text.replace(char, icon(name))
        out.append(_PICTO.sub("", text))
    return "".join(out)


def split_reply(raw: str) -> tuple[str, str, str]:
    """(head contents, body attributes, body contents) of a model reply."""
    text = (raw or "").strip()
    fence = re.search(r"```(?:html)?\s*\n(.*?)(?:\n```|$)", text, re.S)
    if fence:
        text = fence.group(1).strip()
    head_m = re.search(r"<head[^>]*>(.*?)</head>", text, re.S | re.I)
    head = head_m.group(1) if head_m else ""
    body_m = re.search(r"<body([^>]*)>(.*?)(?:</body>|\Z)", text, re.S | re.I)
    if body_m:
        attrs, body = body_m.group(1), body_m.group(2)
    else:
        attrs = ""
        body = text[head_m.end():] if head_m else text
        body = re.sub(r"<!doctype[^>]*>|</?html[^>]*>|</body>", "", body, flags=re.I)
    head = re.sub(r"<meta\b[^>]*>|<title\b.*?</title>|<base\b[^>]*>", "", head, flags=re.S | re.I)
    return head.strip(), attrs, body.strip()


def plain(text: str, limit: int = 200) -> str:
    """Request text made safe for one line of the marker comment."""
    text = " ".join(str(text or "").split())
    for bad, good in (("@scry", "scry"), ("--", "-"), ("<", "("), (">", ")"), ('"', "'"), ("\\", "/")):
        while bad in text:
            text = text.replace(bad, good)
    return text[:limit]


def marker(job: dict) -> str:
    if not job.get("marked"):
        return ""
    req = plain(job.get("request"))
    product = plain(job.get("theme_product"), 60)
    q = json.dumps
    return "\n".join([
        "<!-- @scry.entry",
        f"id: {job['id']}",
        "kind: design",
        "status: draft",
        "weight: 0.3",
        f'tags: ["topic:hypermock", "hypermock", "topic:mocks", "mocks", "product:{product}"]',
        "summary: >",
        f"  Hypermock, a rough one-call {job.get('model_name') or 'model'} mock ({job.get('size')}): {req}. {plain(job.get('theme'))}.",
        "rationale: >",
        "  A quick check of the shape of an idea, asked for with reflect hypermock.",
        "applies: reviewing a quick mock, redoing it with the creative variations skill",
        "seeded_questions:",
        f"  - {q('hypermock ' + plain(req, 80), ensure_ascii=False)}",
        "@scry.entry.end -->",
        "",
    ])


def caption(job: dict) -> str:
    """The strip at the foot of the mock: the model that made it and the theme."""
    return " · ".join(x for x in ("Hypermock", job.get("model_name"), job.get("theme") or "") if x)


def document(job: dict, css: str, head: str, attrs: str, body: str, *, refresh: bool = False) -> str:
    title = html.escape(plain(job.get("request"), 60))
    reload = '<meta http-equiv="refresh" content="3">\n' if refresh else ""
    return (
        f"{marker(job)}<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        f"<meta http-equiv=\"Content-Security-Policy\" content=\"{CSP}\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"{reload}<title>{title}</title>\n"
        "<style>\n*, *::before, *::after { box-sizing: border-box; }\n"
        "body { margin: 0; font-family: system-ui, sans-serif; }\n"
        "input, select, textarea { font-size: max(16px, 1rem); }\n"
        f"{css}\n</style>\n{head}\n</head>\n<body{attrs}>\n{body}\n"
        # Fixed, so a body the model laid out as a flex row is not squeezed by it.
        f"<div data-hypermock-theme>{html.escape(caption(job))}</div>\n"
        "<style>[data-hypermock-theme] { position: fixed; left: 0; right: 0; bottom: 0; "
        "padding: 6px 12px; font: 12px/1.4 system-ui, sans-serif; text-align: left; "
        "color: #fff; background: rgba(0, 0, 0, 0.6); pointer-events: none; z-index: 2147483647; }\n"
        "body { padding-bottom: 44px !important; }</style>\n"
        "</body>\n</html>\n")


def mock_page(job: dict, css: str, reply: str) -> str:
    head, attrs, body = split_reply(reply)
    return document(job, css, no_symbol_icons(head), attrs, no_symbol_icons(body))


def notice_page(job: dict, css: str, words: str, *, refresh: bool = False) -> str:
    body = (f'<main style="padding:24px 16px" role="status"><p style="margin:0;font-size:16px">'
            f"{html.escape(words)}</p></main>")
    return document(job, css, "", "", body, refresh=refresh)
