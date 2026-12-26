"""Light extractors that need nothing beyond the standard library: Markdown (what Crawl4AI produces) and HTML.
PDF, Office files and scans are handled by heavier adapters in the service (Docling, OCR), behind the same
Extractor port.
"""

from __future__ import annotations

import re
from datetime import datetime
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from typing import List, Optional

from guardianhub.documents.models import Block, BlockKind, DocumentRecord, FetchedPage, SourceSpec
from guardianhub.documents.text import content_hash, detect_language, normalize_text, simhash64

_MD_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_MD_LIST = re.compile(r"^\s*([-*+]|\d+[.)])\s+")
_MD_TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
_MD_LINK = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
_MD_EMPH = re.compile(
    r"(\*\*|__|`)((?:(?!\1).)+?)\1|(?<!\w)(\*|_)((?:(?!\3).)+?)\3(?!\w)"
)


def _md_inline(text: str) -> str:
    text = _MD_LINK.sub(lambda m: m.group(1), text)
    return _MD_EMPH.sub(lambda m: m.group(2) if m.group(2) is not None else m.group(4), text).strip()


def _cells(line: str) -> List[str]:
    return [_md_inline(c) for c in line.strip().strip("|").split("|")]


def markdown_blocks(markdown: str) -> List[Block]:
    blocks: List[Block] = []
    lines = (markdown or "").splitlines()
    para: List[str] = []
    items: List[str] = []

    def flush_para():
        if para:
            blocks.append(Block(kind=BlockKind.PARAGRAPH, text=_md_inline(" ".join(para))))
            para.clear()

    def flush_list():
        if items:
            blocks.append(Block(kind=BlockKind.LIST, text="\n".join(f"- {i}" for i in items)))
            items.clear()

    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        m = _MD_HEADING.match(line)
        if m:
            flush_para(); flush_list()
            blocks.append(Block(kind=BlockKind.HEADING, level=len(m.group(1)), text=_md_inline(m.group(2))))
            i += 1
            continue
        if "|" in line and i + 1 < len(lines) and _MD_TABLE_SEP.match(lines[i + 1]):
            flush_para(); flush_list()
            rows = [_cells(line)]
            i += 2
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                rows.append(_cells(lines[i]))
                i += 1
            blocks.append(Block(kind=BlockKind.TABLE, rows=rows,
                                text="\n".join(" | ".join(r) for r in rows)))
            continue
        if _MD_LIST.match(line):
            flush_para()
            items.append(_md_inline(_MD_LIST.sub("", line, count=1)))
            i += 1
            continue
        if not line.strip():
            flush_para(); flush_list()
        else:
            flush_list()
            para.append(line.strip())
        i += 1
    flush_para(); flush_list()
    return [b for b in blocks if b.text.strip()]


_SKIP_ATTR_TOKENS = {
    "nav", "navbar", "megamenu", "top-header", "top_header", "site-header", "site_header",
    "footer", "site-footer", "site_footer", "footer_below_wrapper", "sub-footer", "sub_footer", "copyright",
    "breadcrumb", "breadcrumbs", "sidebar", "cookie", "offcanvas",
}
_VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}
_MAIN_OR_H1_RE = re.compile(r"<\s*(?:main|h1)(?=[\s>])", re.IGNORECASE)
_OPEN_CLOSE_TAG_RE = re.compile(r"<(/?)([a-zA-Z0-9:-]+)(?=[\s>/])", re.IGNORECASE)


def _is_chrome_element(tag: str, attrs: list[tuple[str, Optional[str]]]) -> bool:
    if tag in ("body", "html", "main", "article"):
        return False
    for k, v in attrs:
        if not v:
            continue
        if k == "role" and v.strip().lower() in {
            "navigation", "banner", "contentinfo", "complementary", "search",
        }:
            return True
        if k in ("class", "id"):
            for raw_tok in re.split(r"[\s,]+", v.lower()):
                if raw_tok and raw_tok in _SKIP_ATTR_TOKENS:
                    return True
    return False


def _subtree_contains_main_or_h1(html: str, start_pos: int, tag: str) -> bool:
    if not html or start_pos < 0:
        return False
    depth = 0
    saw_self = False
    for m in _OPEN_CLOSE_TAG_RE.finditer(html, pos=start_pos):
        is_close = bool(m.group(1))
        name = m.group(2).lower()
        if not saw_self:
            if not is_close and name == tag.lower():
                saw_self = True
                depth = 1
            continue
        if name in ("main", "h1") and not is_close:
            return True
        if name in _VOID_TAGS:
            continue
        if is_close:
            depth -= 1
            if depth <= 0:
                break
        else:
            depth += 1
    return False


def _dedupe_consecutive_runs(
    blocks: List[Block],
    *,
    min_run_size: int = 2,
    max_run_size: int = 32,
    max_passes: int = 4,
    min_chars: int = 60,
) -> List[Block]:
    """Collapse a repeated multi-block run that has a heading or real text. Short repeats stay: in a list of rates
    "Nil / 5% / Nil / 5%" is content."""
    out = list(blocks)
    if len(out) < min_run_size * 2:
        return out

    passes = 0
    while passes < max_passes and len(out) >= min_run_size * 2:
        passes += 1
        keys = [(b.kind, b.text) for b in out]
        upper = min(len(out) // 2, max_run_size)
        removed = False

        for size in range(upper, min_run_size - 1, -1):
            i = 0
            limit = len(out) - 2 * size + 1
            while i < limit:
                if (keys[i : i + size] == keys[i + size : i + 2 * size]
                        and (any(kind == BlockKind.HEADING for kind, _ in keys[i : i + size])
                             or sum(len(text) for _, text in keys[i : i + size]) >= min_chars)):
                    del out[i + size : i + 2 * size]
                    del keys[i + size : i + 2 * size]
                    limit = len(out) - 2 * size + 1
                    removed = True
                    continue
                i += 1
            if removed:
                break

        if not removed:
            break

    return out

class _HtmlToBlocks(HTMLParser):
    SKIP = {"script", "style", "noscript", "nav", "header", "footer", "aside", "form", "svg", "button"}
    HEADINGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks: List[Block] = []
        self.title = ""
        self._skip_stack: List[tuple[str, bool]] = []
        self._text: List[str] = []
        self._heading: Optional[int] = None
        self._in_title = False
        self._list: List[str] = []
        self._in_li = False
        self._table: Optional[List[List[str]]] = None
        self._row: Optional[List[str]] = None
        self._cell: Optional[List[str]] = None
        self._raw_html: str = ""
        self._search_cursor: int = 0

    def _flush_text(self):
        text = normalize_text(" ".join(self._text))
        self._text = []
        if not text:
            return
        if self._heading:
            self.blocks.append(Block(kind=BlockKind.HEADING, level=self._heading, text=text))
        else:
            self.blocks.append(Block(kind=BlockKind.PARAGRAPH, text=text))

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in _VOID_TAGS:
            if tag == "br" and not any(s for _, s in self._skip_stack) and self._table is None and not self._in_li:
                self._flush_text()
            return
        tag_pos = -1
        if self._raw_html:
            raw_tag = self.get_starttag_text()
            if raw_tag:
                found = self._raw_html.find(raw_tag, self._search_cursor)
                if found != -1:
                    tag_pos = found
                    self._search_cursor = found + len(raw_tag)
        is_chrome = _is_chrome_element(tag, attrs)
        protects_main_or_h1 = (
            is_chrome
            and tag_pos != -1
            and _subtree_contains_main_or_h1(self._raw_html, tag_pos, tag)
        )
        skip_here = tag in self.SKIP or (is_chrome and not protects_main_or_h1)
        if skip_here and not any(s for _, s in self._skip_stack):
            self._flush_text()
        self._skip_stack.append((tag, skip_here))
        if any(s for _, s in self._skip_stack):
            return
        if tag == "title":
            self._in_title = True
        elif tag in self.HEADINGS:
            self._flush_text()
            self._heading = self.HEADINGS[tag]
        elif tag in ("p", "div", "section", "article", "br") and self._table is None and not self._in_li:
            self._flush_text()
        elif tag == "li":
            self._flush_text()
            self._in_li = True
        elif tag == "table":
            self._flush_text()
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in _VOID_TAGS:
            return
        was_skipping = any(s for _, s in self._skip_stack)
        if self._skip_stack:
            match_idx = next(
                (i for i in range(len(self._skip_stack) - 1, -1, -1) if self._skip_stack[i][0] == tag),
                None,
            )
            if match_idx is not None:
                del self._skip_stack[match_idx:]
        if was_skipping:
            return
        if tag == "title":
            self._in_title = False
        elif tag in self.HEADINGS:
            self._flush_text()
            self._heading = None
        elif tag == "li":
            item = normalize_text(" ".join(self._text))
            self._text = []
            if item:
                self._list.append(item)
            self._in_li = False
        elif tag in ("ul", "ol"):
            if self._list:
                self.blocks.append(Block(kind=BlockKind.LIST, text="\n".join(f"- {i}" for i in self._list)))
                self._list = []
        elif tag in ("td", "th") and self._row is not None and self._cell is not None:
            self._row.append(normalize_text(" ".join(self._cell)))
            self._cell = None
        elif tag == "tr" and self._table is not None and self._row is not None:
            if any(self._row):
                self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            if self._table:
                self.blocks.append(Block(kind=BlockKind.TABLE, rows=self._table,
                                         text="\n".join(" | ".join(r) for r in self._table)))
            self._table = None
        elif tag in ("p", "div", "section", "article") and self._table is None and not self._in_li:
            self._flush_text()

    def handle_data(self, data):
        if any(s for _, s in self._skip_stack):
            return
        if self._in_title:
            self.title += data
        elif self._cell is not None:
            self._cell.append(data)
        else:
            self._text.append(data)

    def close(self):
        super().close()
        self._flush_text()


def html_blocks(html: str) -> tuple[str, List[Block]]:
    parser = _HtmlToBlocks()
    parser._raw_html = html or ""
    parser.feed(html or "")
    parser.close()
    blocks = [b for b in parser.blocks if b.text.strip()]
    return normalize_text(parser.title), _dedupe_consecutive_runs(blocks)


def _http_date(value: str) -> Optional[datetime]:
    try:
        return parsedate_to_datetime(value) if value else None
    except (TypeError, ValueError):
        return None


def _finish(
    page: FetchedPage,
    corpus: str,
    source: SourceSpec,
    title: str,
    blocks: List[Block],
    *,
    published_at: Optional[datetime] = None,
    author: Optional[str] = None,
) -> DocumentRecord:
    full = "\n".join(b.text for b in blocks)
    if not title:
        title = next((b.text for b in blocks if b.kind == BlockKind.HEADING), "") or page.title
    canonical = page.canonical_url or page.url
    attrs = {"author": author} if author else {}
    return DocumentRecord(
        corpus=corpus,
        doc_id=DocumentRecord.make_id(source.id, canonical),
        source_id=source.id,
        url=canonical,
        title=normalize_text(title)[:500],
        language=detect_language(full[:4000]),
        content_type=page.content_type or "text/html",
        published_at=published_at,
        modified_at=_http_date(page.last_modified),
        content_hash=content_hash(full),
        simhash=simhash64(full),
        authority=source.authority,
        facets={k: list(v) for k, v in source.facets.items()},
        attributes=attrs,
        blocks=blocks,
    )


class MarkdownExtractor:
    """Pages a crawler already turned into Markdown (Crawl4AI's fit_markdown keeps the main content only)."""

    def accepts(self, page: FetchedPage) -> bool:
        return bool(page.markdown)

    async def extract(self, page: FetchedPage, *, corpus: str, source: SourceSpec) -> DocumentRecord:
        pub_dt, author = extract_page_metadata(page, raw_markdown=page.markdown)
        return _finish(
            page,
            corpus,
            source,
            page.title,
            markdown_blocks(page.markdown),
            published_at=pub_dt,
            author=author,
        )


class HtmlExtractor:
    """Raw HTML, with navigation, headers, footers and scripts dropped."""

    def accepts(self, page: FetchedPage) -> bool:
        return bool(page.html) and "html" in (page.content_type or "text/html")

    async def extract(self, page: FetchedPage, *, corpus: str, source: SourceSpec) -> DocumentRecord:
        title, blocks = html_blocks(page.html)
        pub_dt, author = extract_page_metadata(page, raw_html=page.html)
        return _finish(
            page,
            corpus,
            source,
            title or page.title,
            blocks,
            published_at=pub_dt,
            author=author,
        )


# --- metadata extraction helpers (published_at + author) ---
def _parse_published_dt(value: object):
    from datetime import datetime, timezone
    from email.utils import parsedate_to_datetime
    import re

    if not value:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    s = str(value).strip()
    if not s:
        return None
    # Year-only fallback (e.g. "2024") -> Jan 1 of that year in UTC
    if re.fullmatch(r"(19|20)\d{2}", s):
        return datetime(int(s), 1, 1, tzinfo=timezone.utc)
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        pass
    try:
        dt = parsedate_to_datetime(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        pass
    for fmt in ("%Y/%m/%d", "%d-%m-%Y", "%d/%m/%Y", "%B %d, %Y", "%b %d, %Y", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def _normalize_author_name(value: object):
    import re

    if not value:
        return None
    s = re.sub(r"^\s*(?:by|author|written by)\s*[:\-]?\s*", "", str(value), flags=re.IGNORECASE)
    s = re.sub(r"\s+", " ", s).strip(" \t\r\n-–—|;,")
    return s[:120] if s else None


def extract_page_metadata(page, raw_html: str = "", raw_markdown: str = ""):
    import re

    pub_dt = None
    author = None

    # 1) Check attributes/metadata dicts if present on FetchedPage
    for attr in ("metadata", "meta", "extra"):
        bag = getattr(page, attr, None)
        if isinstance(bag, dict):
            for k in ("published_at", "published_date", "date", "pubdate", "article:published_time"):
                if bag.get(k):
                    pub_dt = _parse_published_dt(bag.get(k))
                    if pub_dt:
                        break
            for k in ("author", "authors", "creator", "byline", "article:author"):
                val = bag.get(k)
                if isinstance(val, (list, tuple)) and val:
                    val = val[0]
                author = _normalize_author_name(val)
                if author:
                    break

    # 2) HTML <meta> tags (includes year via ISO/date string)
    html_src = raw_html or getattr(page, "html", "") or ""
    if html_src:
        if not pub_dt:
            m = re.search(
                r'<meta[^>]+(?:name|property)=["\'](?:article:published_time|pubdate|publish-date|date|dc\.date|dcterms\.created)["\'][^>]+content=["\']([^"\']+)["\']',
                html_src,
                flags=re.IGNORECASE,
            )
            if m:
                pub_dt = _parse_published_dt(m.group(1))
        if not author:
            m = re.search(
                r'<meta[^>]+(?:name|property)=["\'](?:author|article:author|byl|dc\.creator)["\'][^>]+content=["\']([^"\']+)["\']',
                html_src,
                flags=re.IGNORECASE,
            )
            if m:
                author = _normalize_author_name(m.group(1))

    # 3) Lightweight Markdown/text byline fallback
    md_src = raw_markdown or getattr(page, "markdown", "") or ""
    if not author and md_src:
        m = re.search(r"(?m)^\s*(?:by|author)\s*[:\-]?\s*([A-Z][A-Za-z .'-]{1,80})\s*$", md_src)
        if m:
            author = _normalize_author_name(m.group(1))

    return pub_dt, author
