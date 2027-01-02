"""Tables that run over several pages, put back together.

A PDF reader sees one table per page. The parts after the first have the header again, or none (the reader then
numbers the columns 0, 1, 2 ...), and a row may be cut by the page break. Joined, every row keeps its column names.

Nothing here knows a library or a kind of document: two parts are joined only when the page, the width and the header
or the serial numbers say so, and no value is guessed or changed. A library that does not want it sets
`chunking.join_tables_across_pages: false`. The stored document keeps the parts as they were read.
"""

from __future__ import annotations

import re
from typing import List, Optional, Sequence

from guardianhub.documents.models import Block, BlockKind

_NOT_WORD = re.compile(r"[\W_]+", re.UNICODE)
_SERIAL = re.compile(r"\(?(\d{1,6})\s*[.)]?")

Row = Sequence[str]


def numbered_header(row: Row) -> bool:
    """0 | 1 | 2 ...: the reader found no header and numbered the columns."""
    return len(row) > 1 and all(c.strip() == str(i) for i, c in enumerate(row))


def _key(cell: str) -> str:
    return _NOT_WORD.sub("", cell or "").lower()


def same_header(a: Row, b: Row) -> bool:
    """The same header read twice: full stops and a word more or less do not count ("Sl.No.." and "Sl. No.")."""
    if len(a) != len(b) or numbered_header(a) or numbered_header(b):
        return False
    pairs = [(_key(x), _key(y)) for x, y in zip(a, b)]
    if not any(x and not x.isdigit() for x, _ in pairs):
        return False
    return all(x == y or (x and y and (x.startswith(y) or y.startswith(x))) for x, y in pairs)


def serial(row: Row) -> Optional[int]:
    m = _SERIAL.fullmatch((row[0] if row else "").strip())
    return int(m.group(1)) if m else None


def _last_serial(rows: Sequence[Row]) -> Optional[int]:
    return next((n for n in map(serial, reversed(rows)) if n is not None), None)


def _first_serial(rows: Sequence[Row]) -> Optional[int]:
    return next((n for n in map(serial, rows) if n is not None), None)


def _goes_on(row: Row, last: Row) -> bool:
    """A row cut by the page break: no serial number of its own, a gap elsewhere, and only words to add."""
    filled = [c.strip() for c in row[1:] if c.strip()]
    return (serial(last) is not None and not row[0].strip() and 0 < len(filled) < len(row) - 1
            and all(any(ch.isalpha() for ch in c) for c in filled))


def _without_header(header: Row, rows: List[List[str]]) -> List[List[str]]:
    """`rows` without a first row that only repeats the header. One that says more (the reader sometimes puts the first
    words of the page into the header) is kept, so nothing is lost."""
    if rows and same_header(header, rows[0]) and all(_key(h).startswith(_key(c)) for h, c in zip(header, rows[0])):
        return rows[1:]
    return rows


def _rest(rows: List[List[str]], more: List[List[str]]) -> Optional[List[List[str]]]:
    """The rows `more` adds to the table `rows`, or None when it is another table."""
    if not rows or not more or any(len(r) != len(rows[0]) for r in (rows[-1], more[0])) or len(rows[0]) < 2:
        return None
    if same_header(rows[0], more[0]):
        return _without_header(rows[0], more)
    last = _last_serial(rows[1:])
    if numbered_header(more[0]):
        first = _first_serial(more[1:])
        return _without_header(rows[0], more[1:]) if last is None or first is None or first == last + 1 else None
    first = _first_serial(more)
    return more if last is not None and first == last + 1 else None     # its first row was taken for a header


def join_tables(blocks: Sequence[Block]) -> List[Block]:
    """The blocks, with each table that goes on over the next page made one. Given blocks are not changed."""
    out: List[Block] = []
    end: Optional[int] = None                 # the page the last table in `out` ends on
    for b in blocks:
        prev = out[-1] if out else None
        rest = None
        if (b.kind == BlockKind.TABLE and prev is not None and prev.kind == BlockKind.TABLE and prev.rows and b.rows
                and end is not None and b.page == end + 1):
            rest = _rest(prev.rows, b.rows)
        if rest is None:
            out.append(b)
            end = b.page if b.kind == BlockKind.TABLE else None
            continue
        rows = [list(r) for r in prev.rows]
        if rest and _goes_on(rest[0], rows[-1]):
            rows[-1] = [" ".join(x for x in (a.strip(), c.strip()) if x) for a, c in zip(rows[-1], rest[0])]
            rest = rest[1:]
        rows += [list(r) for r in rest]
        out[-1] = prev.model_copy(update={"rows": rows, "text": "\n".join(" | ".join(r) for r in rows)})
        end = b.page
    return out
