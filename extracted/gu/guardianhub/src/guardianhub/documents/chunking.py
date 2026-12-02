"""Structure-aware chunking (RFP 5.5(a)): passages follow the document's headings, tables stay whole (or split by
rows with the header repeated), lists stay with their section, and each chunk carries its heading trail so a
passage like "Eligibility: ..." still says which scheme it belongs to.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from guardianhub.documents.models import Block, BlockKind, Chunk, DocumentRecord
from guardianhub.documents.profile import ChunkingSettings
from guardianhub.documents.text import estimate_tokens, normalize_text, split_sentences


def _table_text(rows: List[List[str]]) -> str:
    return "\n".join(" | ".join(cell.strip() for cell in row) for row in rows if any(c.strip() for c in row))


def _split_table(block: Block, max_tokens: int) -> List[str]:
    """Row groups of at most max_tokens, each starting with the header row."""
    rows = block.rows or [[line] for line in block.text.split("\n") if line.strip()]
    if not rows:
        return []
    header, body = rows[0], rows[1:]
    if not body:
        return [_table_text([header])]
    parts, group = [], [header]
    for row in body:
        candidate = group + [row]
        if len(group) > 1 and estimate_tokens(_table_text(candidate)) > max_tokens:
            parts.append(_table_text(group))
            group = [header, row]
        else:
            group = candidate
    parts.append(_table_text(group))
    return parts


def _split_long(text: str, max_tokens: int) -> List[str]:
    """Sentence-packed pieces of at most max_tokens; a single huge sentence is cut by words."""
    pieces, current = [], ""
    for sentence in split_sentences(text) or [text]:
        if estimate_tokens(sentence) > max_tokens:
            if current:
                pieces.append(current)
                current = ""
            ws = sentence.split()
            step = max(1, int(max_tokens / 1.4))
            pieces.extend(" ".join(ws[i:i + step]) for i in range(0, len(ws), step))
            continue
        candidate = f"{current} {sentence}".strip()
        if current and estimate_tokens(candidate) > max_tokens:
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


def chunk_document(doc: DocumentRecord, settings: Optional[ChunkingSettings] = None) -> List[Chunk]:
    s = settings or ChunkingSettings()
    trail: List[Tuple[int, str]] = []          # (level, heading) stack
    pieces: List[dict] = []                    # {text, path, kind, pages}
    buffer: List[str] = []
    buffer_pages: List[int] = []
    buffer_kind = BlockKind.PARAGRAPH

    def path() -> List[str]:
        return [h for _, h in trail]

    def flush(carry_overlap: bool = False) -> str:
        nonlocal buffer, buffer_pages, buffer_kind
        if not buffer:
            return ""
        text = normalize_text("\n".join(buffer))
        last = ""
        for part in _split_long(text, s.max_tokens):
            pieces.append({"text": part, "path": path(), "kind": buffer_kind, "pages": list(buffer_pages)})
            last = part
        buffer, buffer_pages, buffer_kind = [], [], BlockKind.PARAGRAPH
        return _tail(last, s.overlap_tokens) if carry_overlap else ""

    for block in doc.blocks:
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
            whole = _table_text(block.rows) if block.rows else text
            if s.keep_tables_whole and estimate_tokens(whole) <= s.max_table_tokens:
                parts = [whole]
            else:
                parts = _split_table(block, s.max_tokens)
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
