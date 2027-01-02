"""Structure-aware chunking (RFP 5.5(a)): passages follow the document's headings, tables stay whole (or split by
rows with the header repeated), lists stay with their section, and each chunk carries its heading trail so a
passage like "Eligibility: ..." still says which scheme it belongs to.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from guardianhub.documents.models import Block, BlockKind, Chunk, DocumentRecord
from guardianhub.documents.profile import ChunkingSettings
from guardianhub.documents.tables import join_tables, numbered_header
from guardianhub.documents.text import estimate_model_tokens, estimate_tokens, normalize_text, split_sentences


def _table_text(rows: List[List[str]]) -> str:
    return "\n".join(" | ".join(cell.strip() for cell in row) for row in rows if any(c.strip() for c in row))


# the share of the model's limit passages are cut to: the count is an estimate, and the title and headings go along
FILL = 0.7


def _row_by_column(header: List[str], row: List[str], max_tokens: int) -> List[str]:
    """One row too long for a passage, as "column: value" lines, each piece starting with the row's first cell."""
    names = header if len(header) == len(row) else [""] * len(row)
    lines = [f"{n.strip()}: {c.strip()}" if n.strip() else c.strip() for n, c in zip(names, row) if c.strip()]
    if not lines:
        return []
    first = lines[0] if estimate_model_tokens(lines[0]) <= max_tokens // 4 else ""
    pieces, current = [], first
    for line in lines[1:] if first else lines:
        for part in _split_long(line, max_tokens, max_tokens - estimate_model_tokens(first)):
            if current and estimate_model_tokens(f"{current}\n{part}") > max_tokens:
                if current != first:
                    pieces.append(current)
                current = first
            current = f"{current}\n{part}".strip()
    return pieces + ([current] if current else [])


def _split_table(rows: List[List[str]], max_tokens: int) -> List[str]:
    """Row groups of at most max_tokens, each starting with the header row."""
    if not rows:
        return []
    header, body = rows[0], rows[1:]
    if not body:
        return _split_long(_table_text([header]), max_tokens, max_tokens)
    top = [header] if any(c.strip() for c in header) else []
    parts: List[str] = []
    if top and estimate_model_tokens(_table_text(top)) > max_tokens // 2:
        parts.extend(_split_long(_table_text(top), max_tokens, max_tokens))    # too long to repeat each time
        top = []
    used = estimate_model_tokens(_table_text(top)) if top else 0
    group: List[List[str]] = []
    size = used
    for row in body:
        n = estimate_model_tokens(_table_text([row]))
        if group and size + n > max_tokens:
            parts.append(_table_text(top + group))
            group, size = [], used
        if used + n > max_tokens:
            parts.extend(_row_by_column(header, row, max_tokens))
            continue
        group.append(row)
        size += n
    if group:
        parts.append(_table_text(top + group))
    return parts


def _split_long(text: str, max_tokens: int, model_limit: int) -> List[str]:
    """Sentence-packed pieces of at most max_tokens that the model can read whole; a single huge sentence is cut by
    words."""
    def too_long(t: str) -> bool:
        return estimate_tokens(t) > max_tokens or estimate_model_tokens(t) > model_limit

    pieces, current = [], ""
    for sentence in split_sentences(text) or [text]:
        if too_long(sentence):
            if current:
                pieces.append(current)
                current = ""
            ws = sentence.split()
            share = min(1.0, model_limit / max(1, estimate_model_tokens(sentence)))
            step = max(1, min(int(max_tokens / 1.4), int(len(ws) * share)))
            pieces.extend(" ".join(ws[i:i + step]) for i in range(0, len(ws), step))
            continue
        candidate = f"{current} {sentence}".strip()
        if current and too_long(candidate):
            pieces.append(current)
            current = sentence
        else:
            current = candidate
    if current:
        pieces.append(current)
    return pieces


def _tail(text: str, overlap_tokens: int) -> str:
    """The last sentences of a passage, up to overlap_tokens, carried into the next passage of the same section."""
    if overlap_tokens <= 0:
        return ""
    out: List[str] = []
    for sentence in reversed(split_sentences(text)):
        if estimate_tokens(" ".join([sentence] + out)) > overlap_tokens:
            break
        out.insert(0, sentence)
    return " ".join(out)


def chunk_document(doc: DocumentRecord, settings: Optional[ChunkingSettings] = None,
                   max_input_tokens: int = 1024) -> List[Chunk]:
    s = settings or ChunkingSettings()
    fits = max(64, int(max_input_tokens * FILL))
    trail: List[Tuple[int, str]] = []          # (level, heading) stack
    pieces: List[dict] = []                    # {text, path, kind, pages}
    buffer: List[str] = []
    buffer_pages: List[int] = []
    buffer_kind = BlockKind.PARAGRAPH

    def path() -> List[str]:
        return [h for _, h in trail]

    def room() -> int:
        """What the model can still read after the title and headings that go with each passage."""
        return max(fits // 2, fits - estimate_model_tokens(" > ".join([doc.title or ""] + path())))

    def flush(carry_overlap: bool = False) -> str:
        nonlocal buffer, buffer_pages, buffer_kind
        if not buffer:
            return ""
        text = normalize_text("\n".join(buffer))
        last = ""
        for part in _split_long(text, s.max_tokens, room()):
            pieces.append({"text": part, "path": path(), "kind": buffer_kind, "pages": list(buffer_pages)})
            last = part
        buffer, buffer_pages, buffer_kind = [], [], BlockKind.PARAGRAPH
        return _tail(last, s.overlap_tokens) if carry_overlap else ""

    for block in join_tables(doc.blocks) if s.join_tables_across_pages else doc.blocks:
        text = normalize_text(block.text)
        if block.kind == BlockKind.HEADING:
            flush()
            level = block.level or 1
            while trail and trail[-1][0] >= level:
                trail.pop()
            if text:
                trail.append((level, text))
            continue
        if block.kind == BlockKind.TABLE:
            flush()
            rows = block.rows or [[line] for line in block.text.split("\n") if line.strip()]
            if len(rows) > 1 and numbered_header(rows[0]):
                rows = [[""] * len(rows[0])] + rows[1:]      # 0 | 1 | 2 says nothing
            whole = _table_text(rows) if block.rows else text
            if s.keep_tables_whole and estimate_model_tokens(whole) <= min(s.max_table_tokens, room()):
                parts = [whole] if whole else []
            else:
                parts = _split_table(rows, min(s.max_tokens, room()))
            for part in parts:
                pieces.append({"text": part, "path": path(), "kind": BlockKind.TABLE,
                               "pages": [block.page] if block.page else []})
            continue
        if not text:
            continue
        candidate = "\n".join(buffer + [text])
        if buffer and estimate_tokens(candidate) > s.max_tokens:
            overlap = flush(carry_overlap=True)
            if overlap:
                buffer = [overlap]
        buffer.append(text)
        if block.page:
            buffer_pages.append(block.page)
        if block.kind == BlockKind.LIST:
            buffer_kind = BlockKind.LIST
    flush()

    # fold passages that are too small into their neighbour in the same section
    merged: List[dict] = []
    for p in pieces:
        if (merged and p["kind"] != BlockKind.TABLE and merged[-1]["kind"] != BlockKind.TABLE
                and merged[-1]["path"] == p["path"]
                and estimate_tokens(p["text"]) < s.min_tokens
                and estimate_tokens(merged[-1]["text"] + " " + p["text"]) <= s.max_tokens):
            merged[-1]["text"] = merged[-1]["text"] + "\n" + p["text"]
            merged[-1]["pages"] += p["pages"]
        else:
            merged.append(p)

    chunks: List[Chunk] = []
    for i, p in enumerate(merged):
        context = " > ".join([doc.title] + p["path"] if doc.title else p["path"])
        pages = sorted(set(x for x in p["pages"] if x))
        chunks.append(Chunk(
            chunk_id=Chunk.make_id(doc.doc_id, i),
            doc_id=doc.doc_id,
            corpus=doc.corpus,
            ordinal=i,
            text=p["text"],
            embed_text=f"{context}\n{p['text']}" if context else p["text"],
            heading_path=p["path"],
            kind=p["kind"],
            page_start=pages[0] if pages else None,
            page_end=pages[-1] if pages else None,
            tokens=estimate_tokens(p["text"]),
            language=doc.language,
            url=doc.url,
            title=doc.title,
            published_at=doc.published_at or doc.modified_at,
            authority=doc.authority,
            facets=doc.facets,
        ))
    return chunks
