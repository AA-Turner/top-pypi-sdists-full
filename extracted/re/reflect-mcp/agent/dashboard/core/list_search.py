# @scry.entry
# id: code.dashboard-core-list-search~61b46503
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:search", "search",
#        "topic:filter", "filter", "topic:preview", "preview",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   Search, date range and preview size for the All tracks lists of the
#   dashboard (Wakes, Commitments, Reports; request b7fb899f), on the
#   rules of the Inbox's search (core/inbox_filter.py): the query is
#   split into words, and each word must start some word of the row's
#   head (title, track) or of its file's text. TextCache keeps each
#   searched file's lower-cased text as bytes, re-read when the file's
#   mtime or size changes, and is filled only when a search runs, so a
#   list with no search holds nothing. date_bounds checks range, since
#   and until as GET /inbox does. text_excerpt gives the words around a
#   hit that is only in the text. The preview cookies are
#   wakes_preview, commitments_preview and reports_preview, set by PUT
#   /api/v1/prefs/list-preview. Also: list search, wakes search,
#   reports search, commitments search, followups search, body search
#   cache, preview size cookie, date range filter, search excerpt.
# rationale: >
#   The three lists hold about 31,000 wakes, 22,000 reports and 8,000
#   followups. A search that read every report file each time took 2.7
#   seconds, and the list polls every 10 seconds; the cache keeps a
#   repeated search to a scan of memory.
# applies: >
#   adding search to a dashboard list, changing how list search matches
#   words, adding a preview size to a list, debugging a slow list search
# seeded_questions:
#   - "How does the Reports list search report text?"
#   - "Where is the preview size of the Wakes list saved?"
#   - "list search text cache wakes reports commitments"
# @scry.entry.end
"""Search, date range and preview size shared by the All tracks lists."""
from __future__ import annotations

import datetime as dt
import os
import threading
from pathlib import Path
from typing import Callable

from agent.dashboard.core import inbox as _inbox
from agent.dashboard.core import inbox_filter as _flt
from agent.dashboard.core import reports as _docs

#: The lists that keep a preview size, and the cookie each one uses.
PREVIEW_COOKIES = {"wakes": "wakes_preview", "commitments": "commitments_preview",
                   "reports": "reports_preview"}
PREVIEW_MAX_AGE = 365 * 24 * 3600
#: The most of a file a search reads.
MAX_BYTES = 64 * 1024

query_words = _flt.query_words
RANGES = _flt.RANGES


def preview_size(cookies: dict, lst: str) -> str:
    """The list's preview size from its cookie: off, sm, md or lg."""
    return _inbox.normal_preview(cookies.get(PREVIEW_COOKIES[lst]))


def date_bounds(range_: str, since: str, until: str) -> Callable[[], tuple[float | None, float | None]]:
    """Check the date parameters as GET /inbox does and return a function
    giving (since, until) in epoch seconds. A relative range is counted
    back from the clock each time the function is called. Raises
    ValueError with the message for the 422 answer."""
    if range_ and range_ not in RANGES:
        raise ValueError("range: one of " + ", ".join(RANGES))
    if range_ and (since or until):
        raise ValueError("range: not together with since or until")
    bounds: dict[str, float] = {}
    for key, raw in (("since", since), ("until", until)):
        if raw:
            when = _docs.parse_when(raw.replace(".000Z", "Z"))
            if when is None:
                raise ValueError(f"{key}: not an ISO 8601 instant")
            bounds[key] = when.timestamp()

    def now_bounds() -> tuple[float | None, float | None]:
        lo = bounds.get("since")
        if range_:
            lo = dt.datetime.now(dt.timezone.utc).timestamp() - RANGES[range_]
        return lo, bounds.get("until")

    return now_bounds


def in_range(ts: float | None, lo: float | None, hi: float | None) -> bool:
    if lo is None and hi is None:
        return True
    return ts is not None and (lo is None or ts >= lo) and (hi is None or ts < hi)


class TextCache:
    """Lower-cased text of searched files, as bytes, keyed by path and
    re-read when the file's mtime or size changes."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._rows: dict[str, tuple[int, int, bytes]] = {}

    def text(self, path: str | Path) -> bytes:
        key = str(path)
        try:
            st = os.stat(key)
        except OSError:
            return b""
        with self._lock:
            had = self._rows.get(key)
        if had and had[0] == st.st_mtime_ns and had[1] == st.st_size:
            return had[2]
        try:
            with open(key, "rb") as f:
                raw = f.read(MAX_BYTES)
        except OSError:
            return b""
        low = raw.lower()
        with self._lock:
            self._rows[key] = (st.st_mtime_ns, st.st_size, low)
        return low

    def __len__(self) -> int:
        return len(self._rows)


CACHE = TextCache()


class Search:
    """The words of a query and their tests on a head and on file text."""

    def __init__(self, q: str) -> None:
        self.words = query_words(q)
        self._str = [_flt.word_test(w) for w in self.words]
        self._bytes = [w.encode() for w in self.words]

    def __bool__(self) -> bool:
        return bool(self.words)

    def matches(self, head: str, path: str | Path | None) -> bool:
        """Every word starts a word of the head (lower-cased) or of the file's text."""
        missing = [i for i, t in enumerate(self._str) if not t.search(head)]
        if not missing:
            return True
        if path is None:
            return False
        text = CACHE.text(path)
        return all(_starts_word(text, self._bytes[i]) for i in missing)


_WORD_BYTES = frozenset(b"abcdefghijklmnopqrstuvwxyz0123456789")


def _starts_word(text: bytes, w: bytes) -> bool:
    """``w`` starts some word of ``text``: the test of inbox_filter.word_test,
    done with bytes.find, which is about ten times faster than the regex's
    look-behind on 60 MB of reports."""
    i = text.find(w)
    while i >= 0:
        if i == 0 or text[i - 1] not in _WORD_BYTES:
            return True
        i = text.find(w, i + 1)
    return False


def text_excerpt(path: str | Path, head: str, words: tuple[str, ...]) -> list[str] | None:
    """[before, hit, after] around the first word found only in the
    file's text, or None when the head holds every word."""
    return _flt.text_excerpt(Path(path), head, words)


def preview_of(body: str, size: str, render_md: Callable[[str], str]) -> str | None:
    """The preview HTML of a body for a size, or None for off or no text."""
    snippet = _inbox.preview_text(body, size)
    return render_md(snippet) if snippet else None


def file_body(path: str | Path) -> str:
    """A report's or message's text after its header, "" when unreadable."""
    try:
        text = Path(path).read_text(errors="replace")
    except OSError:
        return ""
    return _docs.split_report(text)[1]


# ── Wakes ─────────────────────────────────────────────────────────────────

#: The Wakes list's Status filter: running now, ended with its sleep call,
#: stopped by a cap or by the originator, or no wakes.tsv row.
WAKE_STATUSES = ("running", "finished", "stopped", "unrecorded")
#: A report written this long after its wake's recorded end still belongs to it.
REPORT_SLACK = 120


def wake_status(running: bool, m: dict | None) -> str:
    if running:
        return "running"
    if m is None:
        return "unrecorded"
    brk = m.get("break") or ""
    return "stopped" if brk and "sleep observed" not in brk else "finished"


def wake_start(wake: str) -> float | None:
    from agent.lib import wake_id as _wid
    when = _wid.started_at(wake)
    return when.timestamp() if when else None


def _windows(meta: dict, live: dict[str, set[str]], now: float) -> dict[str, list[tuple[float, float, str]]]:
    """Per track, (start, end, wake) of every recorded or running wake, by start."""
    out: dict[str, list[tuple[float, float, str]]] = {}
    for (w, t), m in meta.items():
        try:
            out.setdefault(t, []).append((float(m["start"]), float(m["end"]) if m.get("end") else now, w))
        except (ValueError, TypeError, KeyError):
            continue
    for t, ws in live.items():
        for w in ws:
            if (w, t) not in meta:
                s = wake_start(w)
                if s is not None:
                    out.setdefault(t, []).append((s, now, w))
    for ws in out.values():
        ws.sort()
    return out


def instance_label(wake: str) -> str:
    """"n3" for an instance wake id, "n0" for the track's own."""
    tail = wake.rsplit("_", 1)[-1]
    return "n" + str(int(tail[1:])) if tail[:1] == "n" and tail[1:].isdigit() else ""


def report_wakes(root: Path, search: Search, meta: dict, live: dict[str, set[str]],
                 now: float) -> dict[tuple[str, str], Path]:
    """(wake, track) of each wake that wrote a wake report the search
    matches. A report belongs to the wake of its track that was running
    when the report was written (the time in its file name). When
    several instances of the track were running, the one whose label
    ("-n3-") the file name carries is picked; with no label, all of them."""
    import bisect
    windows = _windows(meta, live, now)
    starts = {t: [x[0] for x in ws] for t, ws in windows.items()}
    out: dict[tuple[str, str], Path] = {}
    for e in _docs.all_reports(root):
        t = e.get("track") or ""
        if not e["is_wake"] or t not in windows:
            continue
        head = f"{_docs.display_title(e['path'], t)}\n{t}".lower()
        if not search.matches(head, e["path"]):
            continue
        when = _docs.report_time(e["name"])
        if when is None:
            continue
        ts = when.timestamp()
        ws = windows[t]
        i = bisect.bisect_right(starts[t], ts)
        cands = [w for s, end, w in ws[max(0, i - 200):i] if end + REPORT_SLACK >= ts >= s]
        named = [w for w in cands if f"-{instance_label(w)}-" in e["name"]]
        for w in named or cands:
            out.setdefault((w, t), Path(e["path"]))
    return out
