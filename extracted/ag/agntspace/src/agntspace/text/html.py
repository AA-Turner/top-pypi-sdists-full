"""HTML cleanup — web clipper noise removal and readable text extraction.

Two responsibilities, both previously duplicated across the codebase:

1. :func:`strip_web_clipper_noise` — line-level cleanup of markdown that
   was produced by a web clipper (Obsidian Clipper, Readability, etc.).
   Removes iframe embeds, HTML comment banners, and leading blank lines
   so downstream LLM processing sees the article body first, not ad
   nav/cookie banners. Previously lived as ``_strip_web_noise`` in
   ``kb/service.py``.

2. :func:`extract_readable_text` — raw HTML → plain text extraction using
   the stdlib ``HTMLParser``. Drops script, style, nav, header, footer,
   aside, and other non-content subtrees. Previously lived as
   ``_TextExtractor`` + ``_html_to_text`` in ``integrations/browser.py``.

Both functions are pure and take/return strings, so they are trivial to
chain and test. Neither performs network I/O.
"""

from __future__ import annotations

import re
from collections import Counter
from html.parser import HTMLParser

# ── Web clipper noise stripping ──────────────────────────────────────────────

# CDN-hosted article images are kept (they are usually real content).
_CDN_IMAGE = re.compile(r"^!\[.*\]\(https?://static\.")


def strip_web_clipper_noise(content: str) -> str:
    """Strip common web-clipper noise from already-clipped markdown.

    Obsidian Clipper and similar tools often capture ad banners, nav
    elements, cookie notices, and sidebar content before the actual
    article body. This removes those artifacts so downstream processors
    (LLM summarizers, entity extractors) see the real content first.

    Rules:
    - Drop leading blank lines before any real content.
    - Drop iframe embeds (ads, trackers, interactive widgets).
    - Drop single-line HTML comment blocks.
    - Preserve CDN-hosted article images (``![alt](https://static…)``).
    - Preserve everything else verbatim.

    Idempotent.
    """
    if not content:
        return ""
    lines = content.split("\n")
    cleaned: list[str] = []
    for line in lines:
        stripped = line.strip()
        # Skip empty lines at the very beginning of the document.
        if not cleaned and not stripped:
            continue
        # Drop iframe embeds.
        if stripped.startswith("<iframe") or stripped.startswith("</iframe"):
            continue
        # Preserve CDN-hosted article images.
        if _CDN_IMAGE.match(stripped):
            cleaned.append(line)
            continue
        # Drop single-line HTML comment banners.
        if stripped.startswith("<!--") and stripped.endswith("-->"):
            continue
        cleaned.append(line)
    return "\n".join(cleaned)


# ── Raw HTML → plain text extraction ─────────────────────────────────────────

# Tags whose entire subtree should be dropped (no text extracted).
_STRIP_SUBTREE_TAGS = frozenset({  # arch:deterministic — HTML semantics (script/style/nav/etc. are universal structural noise regardless of content); not a content-policy decision
    "script", "style", "nav", "header", "footer", "aside", "noscript",
    "svg", "iframe", "form", "button",
})

# Tags that should trigger a newline when opened (paragraph-like boundaries).
_NEWLINE_ON_OPEN_TAGS = frozenset({  # arch:deterministic — HTML block-level elements that render as paragraph boundaries; W3C semantic fact, not a user preference
    "br", "p", "div", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6",
})

# Whitespace normalization:
#   - collapse runs of non-newline whitespace to a single space
#   - a line holding only whitespace IS a blank line (strip it to nothing)
#   - collapse 3+ consecutive newlines to 2 (preserve paragraph gaps)
#
# The middle rule was missing until 2026-08-16 and it mattered: real markup
# (LinkedIn's job page, measured) yields "\n \n \n …" — one space per
# element line — which the newline-run rule never matched, so a 1,981-char
# job description arrived as 17,523 chars over 5,138 lines, 4,877 of them
# space-only. Whitespace-only lines carry no content, so folding them is
# still verbatim extraction.
_NON_NEWLINE_WS = re.compile(r"[^\S\n]+")
_WS_AROUND_NEWLINE = re.compile(r"[^\S\n]*\n[^\S\n]*")
_MANY_NEWLINES = re.compile(r"\n{3,}")


def normalize_extracted_whitespace(raw: str) -> str:
    """The extractor's whitespace policy as a reusable pure function.

    Applied to text that came out of ANY HTML→text path (our own parser, a
    headless browser's ``innerText``): spaces collapse, whitespace-only lines
    become empty, ≥3 newlines become a paragraph gap. Content is untouched.
    """
    if not raw:
        return ""
    text = _NON_NEWLINE_WS.sub(" ", raw)
    text = _WS_AROUND_NEWLINE.sub("\n", text)
    text = _MANY_NEWLINES.sub("\n\n", text)
    return text.strip()


class _HTMLTextExtractor(HTMLParser):
    """Minimal HTML → text converter that drops noise subtrees.

    ``focus`` (optional) is a list of *simple selectors* (see
    ``parse_simple_selector``); when given, ONLY the first element matching
    any of them contributes text — the parser captures that element's whole
    subtree and ignores everything outside it. ``focus_matched`` reports which
    selector won (or ``None`` when nothing matched, in which case ``get_text``
    is empty — the caller decides on a fallback).
    """

    def __init__(self, focus: list[_SimpleSelector] | None = None) -> None:
        super().__init__()
        self._pieces: list[str] = []
        self._skip_depth = 0
        self._focus = focus or []
        self._focus_stack: list[str] = []      # open tags inside the focused subtree
        self._focused = False                  # inside the captured subtree?
        self._focus_done = False               # captured subtree already closed
        self.focus_matched: str | None = None

    def _capturing(self) -> bool:
        return not self._focus or self._focused

    def handle_starttag(self, tag, attrs):  # type: ignore[override]
        if self._focus and not self._focused and not self._focus_done:
            for sel in self._focus:
                if sel.matches(tag, attrs):
                    self._focused = True
                    self.focus_matched = sel.raw
                    self._focus_stack = []
                    break
            if not self._focused:
                return
        if self._focused:
            if tag not in _VOID_TAGS:
                self._focus_stack.append(tag)
        if tag in _STRIP_SUBTREE_TAGS:
            self._skip_depth += 1
        elif tag in _NEWLINE_ON_OPEN_TAGS:
            if self._skip_depth == 0 and self._capturing():
                self._pieces.append("\n")

    def handle_startendtag(self, tag, attrs):  # type: ignore[override]
        # <br/> and friends: newline, never a depth change.
        if tag in _NEWLINE_ON_OPEN_TAGS and self._skip_depth == 0 and self._capturing():
            self._pieces.append("\n")

    def handle_endtag(self, tag):  # type: ignore[override]
        if tag in _STRIP_SUBTREE_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
        if self._focused and tag not in _VOID_TAGS:
            # Pop to the matching open tag (tolerates unclosed children).
            if tag in self._focus_stack:
                while self._focus_stack:
                    if self._focus_stack.pop() == tag:
                        break
            if not self._focus_stack:
                self._focused = False
                self._focus_done = True

    def handle_data(self, data):  # type: ignore[override]
        if self._skip_depth == 0 and self._capturing():
            self._pieces.append(data)

    def get_text(self) -> str:
        return normalize_extracted_whitespace("".join(self._pieces))


# HTML void elements never receive an end tag; they must not push depth.
_VOID_TAGS = frozenset({  # arch:deterministic — HTML void-element list (WHATWG), structural fact
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
    "param", "source", "track", "wbr",
})


# ── Simple selectors (deterministic subset of CSS) ──────────────────────────
#
# Grammar (one compound selector, no combinators):
#   [tag][#id][.class]*[[attr(=|*=|^=|$=)value]]*
# e.g. ``main``, ``article``, ``#job-details``, ``.description__text``,
# ``div.jobs-description``, ``[itemprop=description]``, ``[class*=job-desc]``.
# Enough to name a page's content container; deliberately NOT a CSS engine.
# Which selectors to try, and in what order, is STRATEGY and lives in the
# caller's YAML — this is only the matcher.

_SEL_TOKEN = re.compile(
    r"^(?P<tag>[a-zA-Z][\w-]*)?"
    r"(?P<rest>(?:#[\w-]+|\.[\w-]+|\[[^\]]+\])*)$"
)
_SEL_PART = re.compile(r"#(?P<id>[\w-]+)|\.(?P<cls>[\w-]+)|\[(?P<attr>[^\]]+)\]")
_ATTR_EXPR = re.compile(r"^\s*(?P<name>[\w:-]+)\s*(?:(?P<op>\*=|\^=|\$=|=)\s*(?P<val>.+?))?\s*$")


class _SimpleSelector:
    __slots__ = ("raw", "tag", "id", "classes", "attrs")

    def __init__(self, raw: str, tag: str | None, id_: str | None,
                 classes: tuple[str, ...], attrs: tuple[tuple[str, str, str], ...]) -> None:
        self.raw = raw
        self.tag = tag
        self.id = id_
        self.classes = classes
        self.attrs = attrs

    def matches(self, tag: str, attrs: list[tuple[str, str | None]]) -> bool:
        if self.tag and tag.lower() != self.tag:
            return False
        if not (self.id or self.classes or self.attrs):
            return True
        amap: dict[str, str] = {}
        for k, v in attrs:
            amap[k.lower()] = v or ""
        if self.id and amap.get("id", "") != self.id:
            return False
        if self.classes:
            have = set(amap.get("class", "").split())
            if not all(c in have for c in self.classes):
                return False
        for name, op, val in self.attrs:
            if name not in amap:
                return False
            actual = amap[name]
            if op == "" and val == "":
                continue
            if op == "=" and actual != val:
                return False
            if op == "*=" and val not in actual:
                return False
            if op == "^=" and not actual.startswith(val):
                return False
            if op == "$=" and not actual.endswith(val):
                return False
        return True


def parse_simple_selector(raw: str) -> _SimpleSelector | None:
    """Parse one simple selector; ``None`` when it is not in the grammar."""
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip()
    m = _SEL_TOKEN.match(text)
    if not m:
        return None
    tag = (m.group("tag") or "").lower() or None
    id_: str | None = None
    classes: list[str] = []
    attrs: list[tuple[str, str, str]] = []
    for part in _SEL_PART.finditer(m.group("rest") or ""):
        if part.group("id"):
            id_ = part.group("id")
        elif part.group("cls"):
            classes.append(part.group("cls"))
        else:
            am = _ATTR_EXPR.match(part.group("attr"))
            if not am:
                return None
            val = (am.group("val") or "").strip().strip("\"'")
            attrs.append((am.group("name").lower(), am.group("op") or "", val))
    return _SimpleSelector(text, tag, id_, tuple(classes), tuple(attrs))


def extract_readable_text_within(
    html: str,
    selectors: list[str] | tuple[str, ...],
    *,
    min_chars: int = 1,
) -> tuple[str, str | None]:
    """Readable text of the first element matching the highest-priority
    selector that yields at least ``min_chars`` of readable text.

    ``selectors`` are tried IN THE ORDER GIVEN — one focused parse each, so
    priority beats document order (``main`` is an ancestor of a job page's
    description container and would win a single pass; here the specific
    selector listed first wins). Within one selector, the FIRST matching
    element in the document is the one captured.

    Returns ``(text, matched_selector)``; ``("", None)`` when nothing
    qualifies (the caller falls back — typically to ``extract_readable_text``
    over the whole document). ``min_chars`` is measured on whitespace-
    collapsed text so a container of blank lines never "matches".

    Same noise-subtree stripping and whitespace policy as
    ``extract_readable_text``. Never raises; an unparseable selector is
    skipped.
    """
    if not html:
        return "", None
    floor = max(1, int(min_chars))
    for raw in selectors:
        sel = parse_simple_selector(raw)
        if sel is None:
            continue
        parser = _HTMLTextExtractor(focus=[sel])
        try:
            parser.feed(html)
        except Exception:
            pass
        text = parser.get_text()
        if text and len(" ".join(text.split())) >= floor:
            return text, sel.raw
    return "", None


class _BlockTextExtractor(_HTMLTextExtractor):
    """The whole-page extractor, also noting where each selector's elements
    begin and end in the output. One parse serves every selector.

    Only the OUTERMOST match is noted per selector: a comment marked up as
    ``<article>`` inside the story's own ``<article>`` belongs to the story.
    """

    def __init__(self, selectors: list[_SimpleSelector]) -> None:
        super().__init__()
        self._selectors = selectors
        self._open_tags: list[str] = []
        # How many of each are open, so a stray end tag costs nothing to skip.
        # Scanning the list instead took 22 s on 50,000 unclosed tags.
        self._open_counts: Counter[str] = Counter()
        # Per selector: (depth of the open match, index of its first piece).
        self._open_match: list[tuple[int, int] | None] = [None] * len(selectors)
        self._spans: list[list[tuple[int, int]]] = [[] for _ in selectors]

    def handle_starttag(self, tag, attrs):  # type: ignore[override]
        if tag not in _VOID_TAGS:
            for i, sel in enumerate(self._selectors):
                if self._open_match[i] is None and sel.matches(tag, attrs):
                    self._open_match[i] = (len(self._open_tags), len(self._pieces))
            self._open_tags.append(tag)
            self._open_counts[tag] += 1
        super().handle_starttag(tag, attrs)

    def handle_endtag(self, tag):  # type: ignore[override]
        super().handle_endtag(tag)
        # Pop to the matching open tag (tolerates unclosed children); an end
        # tag with nothing open is ignored.
        if self._open_counts[tag]:
            closed = ""
            while closed != tag:
                closed = self._open_tags.pop()
                self._open_counts[closed] -= 1
            self._close_matches(len(self._open_tags))

    def _close_matches(self, depth: int) -> None:
        for i, match in enumerate(self._open_match):
            if match is not None and match[0] >= depth:
                self._spans[i].append((match[1], len(self._pieces)))
                self._open_match[i] = None

    def blocks(self, index: int) -> list[str]:
        """Text of every outermost element matching selector ``index``."""
        self._close_matches(0)
        return [
            normalize_extracted_whitespace("".join(self._pieces[a:b]))
            for a, b in self._spans[index]
        ]


def _prose_weight(text: str) -> int:
    """How much running text there is: the sum of each line's length squared.

    A menu is many short lines and an article is a few long ones, so squaring
    separates the two without a line-length limit, which would have to differ
    between scripts (a Chinese paragraph is far shorter than a Swedish one).
    """
    return sum(len(line) ** 2 for line in text.splitlines())


def extract_main_text(
    html: str,
    selectors: list[str] | tuple[str, ...],
    *,
    min_share: float,
    min_chars: int = 1,
) -> tuple[str, str | None]:
    """Readable text of the page's main block, or of the whole page.

    For each selector, in the order given, the matching element with the most
    running text is the candidate. It is used only when it holds at least
    ``min_share`` of the page's running text. That is what tells the story
    from a teaser card for another story, and an index page (many small
    ``<article>`` elements) from an article page. When no selector qualifies
    the whole page is returned, exactly as ``extract_readable_text`` gives it,
    so a page without usable markup reads as it always did.

    Returns ``(text, matched_selector)``; the selector is ``None`` for the
    whole page. Never raises; an unparseable selector is skipped.
    """
    if not html:
        return "", None
    parsed = [s for s in map(parse_simple_selector, selectors) if s is not None]
    parser = _BlockTextExtractor(parsed)
    try:
        parser.feed(html)
    except Exception:
        # Same tolerance as extract_readable_text for pathological markup.
        pass
    whole = parser.get_text()
    needed = _prose_weight(whole) * min_share
    for i, sel in enumerate(parsed):
        best = max(parser.blocks(i), key=_prose_weight, default="")
        if len(best) >= max(1, min_chars) and _prose_weight(best) >= needed:
            return best, sel.raw
    return whole, None


def extract_readable_text(html: str) -> str:
    """Convert raw HTML to readable plain text.

    Drops entire subtrees of noise elements (script, style, nav, header,
    footer, aside, svg, iframe, form, button, noscript). Inserts
    newlines on paragraph-like tags so block structure is preserved.
    Collapses whitespace runs without losing paragraph gaps.

    Returns an empty string if *html* is empty. Never raises — malformed
    HTML is handled gracefully by the stdlib parser.
    """
    if not html:
        return ""
    parser = _HTMLTextExtractor()
    try:
        parser.feed(html)
    except Exception:
        # Stdlib HTMLParser is very forgiving but guard against
        # pathological input (e.g., huge unclosed tags) just in case.
        pass
    return parser.get_text()
