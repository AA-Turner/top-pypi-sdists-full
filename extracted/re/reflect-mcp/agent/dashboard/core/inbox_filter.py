# @scry.entry
# id: code.dashboard-inbox-filter~19de05cd
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:inbox"
#   - "inbox"
#   - "topic:filter"
#   - "filter"
#   - "topic:search"
#   - "search"
#   - "topic:dashboard-api"
#   - "dashboard-api"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   The filter and search behind GET /api/v1/inbox (the Inbox page's Top
#   bar, originator decision 05110c76, 2026-12-17). Keeps one parsed
#   header per inbox message in memory (HeaderCache: name, subject,
#   sender, kind, summary, time, blocked), re-read only when a file's
#   mtime or size changes, so a filtered list costs one directory scan
#   and no YAML parse. A message passes when its sender is any of the
#   picked tracks, its kind is any of the picked kinds, its subject
#   starts with "Blocked" if blocked is on, it is a Blocked message
#   that needs the originator if on_you is on (the verdict of
#   agent/lib/blocked_notice.py: the message's waiting_on, else the tie
#   file and the wording), its time is inside [since, until), and every
#   search word starts some word of its subject, summary or body. Bodies are not kept: a search reads the
#   files whose header does not already match. run() returns the rows
#   that pass and the count beside each option (per sender, per kind,
#   blocked, blocked on you), each counted with every other part of the
#   filter applied.
#   excerpt() gives the words around a hit in the body. Also: inbox
#   filter, inbox search, facet counts, blocked only, blocked on you,
#   blocked_on=you, on_you, header cache,
#   headers in memory, query words, word prefix search, since until,
#   relative range, InboxFilter, HeaderCache.
# rationale: >
#   The API gives 30 rows a page, so a filter in the browser would
#   filter one page; parsing every header takes 0.7 to 1.0 s, too slow
#   for a page that asks again every 10 seconds (measured 2026-12-17,
#   agent/design/mocks/inbox-filter-search/REPORT.md).
# applies: >
#   changing which inbox messages a filter shows, adding a filter to the
#   inbox API, changing the Blocked rule, debugging a facet count,
#   debugging inbox search results
# seeded_questions:
#   - "How does the inbox API filter and search messages?"
#   - "Where are inbox message headers cached?"
#   - "When is an inbox message Blocked?"
#   - "inbox facet counts sender kind blocked"
#   - "inbox search word prefix body"
# @scry.entry.end
"""Filter and search for the originator inbox (headers kept in memory)."""
from __future__ import annotations

import datetime as dt
import os
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path

from agent.dashboard.core import inbox as core
from agent.dashboard.core import reports as _docs
from agent.lib import blocked_notice as _notice

#: Relative ranges the API takes as ``range``: seconds back from now.
RANGES = {"1h": 3600, "3h": 3 * 3600, "24h": 24 * 3600, "7d": 7 * 86400, "30d": 30 * 86400}

_BLOCKED = re.compile(r"^\s*blocked\b", re.I)
_WORD_SPLIT = re.compile(r"[^a-z0-9]+")
#: Characters of body shown on each side of a search hit.
EXCERPT_SIDE = 70


@dataclass(frozen=True)
class Header:
    """One message's list fields, parsed once."""
    name: str
    subject: str
    sender: str | None
    kind: str | None
    summary: str | None
    when: dt.datetime | None
    ts: float | None
    blocked: bool
    #: Lower-cased subject and summary: searched before the body is read.
    head: str
    #: The message's `id:` (a UUID), or None.
    id: str | None = None
    #: A Blocked message that needs the originator to do or decide something.
    on_you: bool = False


@dataclass(frozen=True)
class InboxFilter:
    senders: frozenset[str] = frozenset()
    kinds: frozenset[str] = frozenset()
    blocked: bool = False
    #: Only Blocked messages that need the originator (a part of ``blocked``).
    on_you: bool = False
    #: Seconds since the epoch; the range is [since, until).
    since: float | None = None
    until: float | None = None
    words: tuple[str, ...] = ()

    @property
    def active(self) -> bool:
        return bool(self.senders or self.kinds or self.blocked or self.on_you or self.words
                    or self.since is not None or self.until is not None)


def query_words(q: str) -> tuple[str, ...]:
    """The query's words, split as the dashboard's other searches split them."""
    return tuple(w for w in _WORD_SPLIT.split(q.lower()) if w)


def word_test(word: str) -> re.Pattern[str]:
    """Matches lower-cased text in which some word starts with ``word``."""
    return re.compile(r"(?<![a-z0-9])" + re.escape(word))


def is_blocked(subject: str) -> bool:
    """The rule tracks follow: the subject starts with "Blocked"."""
    return bool(_BLOCKED.match(subject))


@dataclass
class _Notices:
    """What the verdict on an old Blocked message needs: the ties and the track names."""
    ties: dict[str, list[str]]
    tracks: tuple[str, ...]


def _notices(d: Path) -> _Notices:
    """For the inbox folder ``d`` (<root>/agent/runtime/tracks/<track>/inbox)."""
    try:
        tracks = tuple(e.name for e in os.scandir(d.parent.parent) if e.is_dir())
    except OSError:
        tracks = ()
    return _Notices(ties=_notice.read_ties(d.parents[4]) if len(d.parents) > 4 else {}, tracks=tracks)


def notice_verdict(row: dict, notices: _Notices | None = None) -> _notice.Verdict:
    """Who the Blocked message of a summarise() row waits on. `reflect
    inbox blocked-on` prints the same verdicts the filter uses."""
    return _notice.classify(
        subject=row["subject"], summary=row["summary"], body=row["body"], waiting_on=row.get("waiting_on"),
        tie=notices.ties.get(row["name"]) if notices else None,
        tracks=notices.tracks if notices else ())


def _header(p: Path, notices: _Notices | None = None) -> Header:
    row = core.summarise(p)
    when = row["when"]
    subject = row["subject"]
    blocked = is_blocked(subject)
    on_you = blocked and notice_verdict(row, notices).on_you
    return Header(name=row["name"], subject=subject, sender=row["sender"], kind=row["kind"],
                  summary=row["summary"], when=when, ts=when.timestamp() if when else None,
                  blocked=blocked, on_you=on_you,
                  head=f"{subject}\n{row['summary'] or ''}".lower(), id=row.get("id"))


class HeaderCache:
    """Parsed headers of a folder's messages, re-read when a file changes."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._dir: str | None = None
        self._rows: dict[str, tuple[int, int, Header]] = {}
        #: The tie file's (mtime, size) the kept headers were read under.
        self._ties: tuple[int, int] | None = None
        #: How many files the last call parsed (for tests).
        self.parsed = 0

    def headers(self, d: Path) -> list[Header]:
        """Every message of the folder, newest file name first."""
        with self._lock:
            # A rebuilt tie file changes the verdict on old Blocked messages.
            try:
                st = (d.parents[4] / _notice.TIES_PATH).stat()
                ties = (st.st_mtime_ns, st.st_size)
            except (OSError, IndexError):
                ties = None
            if self._dir != str(d) or self._ties != ties:
                self._dir, self._ties, self._rows = str(d), ties, {}
            seen: dict[str, tuple[int, int, Header]] = {}
            self.parsed = 0
            notices: _Notices | None = None
            try:
                entries = list(os.scandir(d))
            except OSError:
                entries = []
            for e in entries:
                name = e.name
                if not name.endswith(".md") or name.startswith("."):
                    continue
                try:
                    if not e.is_file():
                        continue
                    st = e.stat()
                except OSError:
                    continue
                had = self._rows.get(name)
                if had and had[0] == st.st_mtime_ns and had[1] == st.st_size:
                    seen[name] = had
                else:
                    self.parsed += 1
                    notices = notices or _notices(d)
                    seen[name] = (st.st_mtime_ns, st.st_size, _header(Path(e.path), notices))
            self._rows = seen
            return [seen[n][2] for n in sorted(seen, reverse=True)]


CACHE = HeaderCache()


def body_text(d: Path, name: str) -> str:
    """The message's text after its header, lower-cased; "" when unreadable."""
    try:
        text = (d / name).read_text(errors="replace")
    except OSError:
        return ""
    m = _docs.FM_RE.match(text)
    return (text[m.end():] if m else text).lower()


@dataclass
class Result:
    rows: list[Header] = field(default_factory=list)
    by_sender: dict[str, int] = field(default_factory=dict)
    by_kind: dict[str, int] = field(default_factory=dict)
    blocked: int = 0
    blocked_on_you: int = 0
    sender_totals: dict[str, int] = field(default_factory=dict)


def run(d: Path, headers: list[Header], f: InboxFilter) -> Result:
    """The messages that pass ``f`` and the count beside each option.

    An option's count is how many messages would show with that option
    picked, given every other part of the filter: the sender counts
    ignore the picked senders, the kind counts the picked kinds, and
    the two blocked counts ignore both blocked switches.
    """
    tests = [word_test(w) for w in f.words]
    out = Result()
    for h in headers:
        if h.sender:
            out.sender_totals[h.sender] = out.sender_totals.get(h.sender, 0) + 1
        in_date = ((f.since is None or (h.ts is not None and h.ts >= f.since))
                   and (f.until is None or (h.ts is not None and h.ts < f.until)))
        if not in_date:
            continue
        ok_sender = not f.senders or (h.sender in f.senders)
        ok_kind = not f.kinds or (h.kind in f.kinds)
        ok_blocked = h.on_you if f.on_you else (not f.blocked or h.blocked)
        # A message two parts of the filter reject counts for no option.
        if (ok_sender, ok_kind, ok_blocked).count(False) > 1:
            continue
        if tests:
            missing = [t for t in tests if not t.search(h.head)]
            if missing:
                body = body_text(d, h.name)
                if any(not t.search(body) for t in missing):
                    continue
        if ok_sender and ok_kind and ok_blocked:
            out.rows.append(h)
        if ok_kind and ok_blocked and h.sender:
            out.by_sender[h.sender] = out.by_sender.get(h.sender, 0) + 1
        if ok_sender and ok_blocked and h.kind:
            out.by_kind[h.kind] = out.by_kind.get(h.kind, 0) + 1
        if ok_sender and ok_kind and h.blocked:
            out.blocked += 1
        if ok_sender and ok_kind and h.on_you:
            out.blocked_on_you += 1
    return out


def excerpt(d: Path, h: Header, words: tuple[str, ...]) -> list[str] | None:
    """[before, hit, after] around the first search word found only in
    the body, or None when the subject and summary hold every word."""
    return text_excerpt(d / h.name, h.head, words)


def text_excerpt(path: Path, head: str, words: tuple[str, ...]) -> list[str] | None:
    """[before, hit, after] around the first search word found only in
    the file's text after its header, or None when ``head`` (lower-cased)
    holds every word. The All tracks lists use it too (core/list_search.py)."""
    for w in words:
        t = word_test(w)
        if t.search(head):
            continue
        try:
            text = path.read_text(errors="replace")
        except OSError:
            return None
        m0 = _docs.FM_RE.match(text)
        body = _docs.SCRY_RE.sub("", text[m0.end():] if m0 else text)
        m = t.search(body.lower())
        if not m:
            return None
        a, b = m.start(), m.end()
        # The whole word that starts with the query word.
        while b < len(body) and body[b].isalnum():
            b += 1
        before = " ".join(body[max(0, a - EXCERPT_SIDE):a].split(" ")[1 if a > EXCERPT_SIDE else 0:])
        after = " ".join(body[b:b + EXCERPT_SIDE].split(" ")[:-1 if b + EXCERPT_SIDE < len(body) else None])
        squash = lambda s: re.sub(r"\s+", " ", s)  # noqa: E731
        lead = "… " if a > EXCERPT_SIDE else ""
        tail = " …" if b + EXCERPT_SIDE < len(body) else ""
        return [lead + squash(before).lstrip(), body[a:b], squash(after).rstrip() + tail]
    return None
