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
_MD_EMPH = re.compile(r"(\*\*|__|\*|_|`)(.+?)\1")


def _md_inline(text: str) -> str:
    text = _MD_LINK.sub(lambda m: m.group(1), text)
    return _MD_EMPH.sub(lambda m: m.group(2), text).strip()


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


class _HtmlToBlocks(HTMLParser):
    SKIP = {"script", "style", "noscript", "nav", "header", "footer", "aside", "form", "svg", "button"}
    HEADINGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks: List[Block] = []
        self.title = ""
        self._skip = 0
        self._text: List[str] = []
        self._heading: Optional[int] = None
        self._in_title = False
        self._list: List[str] = []
        self._in_li = False
        self._table: Optional[List[List[str]]] = None
        self._row: Optional[List[str]] = None
        self._cell: Optional[List[str]] = None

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
        if tag in self.SKIP:
            self._skip += 1
            return
        if self._skip:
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
        if tag in self.SKIP:
            self._skip = max(0, self._skip - 1)
            return
        if self._skip:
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
        if self._skip:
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
    parser.feed(html or "")
    parser.close()
    return normalize_text(parser.title), [b for b in parser.blocks if b.text.strip()]


def _http_date(value: str) -> Optional[datetime]:
    try:
        return parsedate_to_datetime(value) if value else None
    except (TypeError, ValueError):
        return None


def _finish(page: FetchedPage, corpus: str, source: SourceSpec, title: str, blocks: List[Block]) -> DocumentRecord:
    full = "\n".join(b.text for b in blocks)
    if not title:
        title = next((b.text for b in blocks if b.kind == BlockKind.HEADING), "") or page.title
    canonical = page.canonical_url or page.url
    return DocumentRecord(
        corpus=corpus,
        doc_id=DocumentRecord.make_id(source.id, canonical),
        source_id=source.id,
        url=canonical,
        title=normalize_text(title)[:500],
        language=detect_language(full[:4000]),
        content_type=page.content_type or "text/html",
        modified_at=_http_date(page.last_modified),
        content_hash=content_hash(full),
        simhash=simhash64(full),
        authority=source.authority,
        facets={k: list(v) for k, v in source.facets.items()},
        blocks=blocks,
    )


class MarkdownExtractor:
    """Pages a crawler already turned into Markdown (Crawl4AI's fit_markdown keeps the main content only)."""

    def accepts(self, page: FetchedPage) -> bool:
        return bool(page.markdown)

    async def extract(self, page: FetchedPage, *, corpus: str, source: SourceSpec) -> DocumentRecord:
        return _finish(page, corpus, source, page.title, markdown_blocks(page.markdown))


class HtmlExtractor:
    """Raw HTML, with navigation, headers, footers and scripts dropped."""

    def accepts(self, page: FetchedPage) -> bool:
        return bool(page.html) and "html" in (page.content_type or "text/html")

    async def extract(self, page: FetchedPage, *, corpus: str, source: SourceSpec) -> DocumentRecord:
        title, blocks = html_blocks(page.html)
        return _finish(page, corpus, source, title or page.title, blocks)
