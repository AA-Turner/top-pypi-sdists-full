"""A saved chat's day lines: where each UTC day starts, for the MCP's chat view and the daemon's whole-chat read."""

from __future__ import annotations

import re
from bisect import bisect_right
from collections.abc import Sequence

#: Printed before the line where a UTC day starts. View-only: never stored or served, and
#: never counted in `line`/`line_start`/`line_end`, which stay in the document's own lines.
DAY_LINE = "── {date} ──"
#: A day line in a text that has them.
DAY_LINE_SHAPE = re.compile(r"^── \d{4}-\d{2}-\d{2} ──$", re.M)


def read_day_marks(doc: dict) -> dict[int, str]:
    """`day_marks` from the transcript read as {line: date}; a malformed entry or an
    older server (no field) gives none, so the view prints exactly what it did before."""
    marks: dict[int, str] = {}
    raw = doc.get("day_marks")
    for entry in raw if isinstance(raw, list) else []:
        line = entry.get("line") if isinstance(entry, dict) else None
        date = entry.get("date") if isinstance(entry, dict) else None
        if type(line) is int and line >= 1 and isinstance(date, str) and date:
            marks[line] = date
    return marks


def add_day_lines(
    rows: list[dict], lines: Sequence[str | None], marks: dict[int, str], *, should_head_every: bool
) -> None:
    """Print a day line before each marked line of each section, in place. The first
    section (every one, with `should_head_every`) opens with the day it is in when it starts
    mid-day: the latest mark before its first line. Sections with no day are untouched.
    `lines`: what the sections print for each line of the text, None for one they fold into a line above."""
    starts = sorted(marks)
    for index, row in enumerate(rows):
        first, last = row["line_start"], row["line_end"]
        before = bisect_right(starts, first) - 1
        head = (
            [DAY_LINE.format(date=marks[starts[before]])]
            if (index == 0 or should_head_every) and first not in marks and before >= 0
            else []
        )
        if not head and bisect_right(starts, last) == bisect_right(starts, first - 1):
            continue
        out = head
        for number in range(first, last + 1):
            if number in marks:
                out.append(DAY_LINE.format(date=marks[number]))
            if (line := lines[number - 1]) is not None:
                out.append(line)
        row["text"] = "\n".join(out)
