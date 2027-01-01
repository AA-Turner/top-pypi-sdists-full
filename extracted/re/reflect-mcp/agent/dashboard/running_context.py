# @scry.entry
# id: code.running-context~a2299498
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:ask-page", "ask-page", "topic:running-context", "running-context", "topic:segments", "segments", "scope:dashboard", "dashboard", "bridge-lines", "day-lines"]
# summary: >
#   The running context of the ask page, written by plain code from the ask ledger and the stored
#   summaries (no model): exchanges() lists asks and reflect chat lines in time order with stable ids
#   (an ask keeps its ask id, a chat exchange is "c-" plus 8 hex of sha1 of its time and first typed
#   line); segments() cuts them into runs of 12 that never cross a /clear or a UTC midnight; a segment
#   closes when its exchanges have settled (4 hours after the newest track update for an ask that sent
#   a directive, 10 minutes otherwise) and have left the word-for-word windows; segment_line() is its
#   code-written line (ids, directives, question numbers); bridge_lines() are its plain lines;
#   render_running_context() returns the Day lines, Segments and Bridge lines sections. A segment
#   enters Segments once, in order, in final form: with its stored summary when running-context.jsonl
#   holds an ok line by the time it enters, otherwise plain 6 hours after it closed. When Day lines
#   plus Segments pass the budget, the oldest whole settled day of segments becomes its day line.
#   Also: running-context.jsonl, segment id, exchange id, c- chat id, settle time, compaction by
#   whole day, bridge lines, day line, segment_line, render_running_context, R4, prefix stability.
# rationale: >
#   A page whose start never changes lets the prompt cache reuse it; a segment is written once, in
#   final form, so a rebuild gives the same bytes and only the end of the page moves.
# applies: >
#   changing how old asks and chat lines are summarized on the page, adding the segment summary
#   writer (R5), changing the running-context budget, debugging a page prefix that changed
# seeded_questions:
#   - "How are exchanges cut into segments?"
#   - "When does a segment enter the page?"
#   - "What is in running-context.jsonl?"
#   - "How is a chat exchange id made?"
#   - "When are segments replaced by a day line?"
# depends_on:
#   - "design.running-context-page-final~5c45e304"
#   - "code.voice-ask-ledger~7669f4c4"
# @scry.entry.end
"""Segments, exchange ids and bridge lines for the ask page (unit R4).

Nothing here calls a model. The stored summaries are read from
``running-context.jsonl`` (one JSON line per segment attempt, written by
the summary writer of unit R5); a segment with no stored ``ok`` line is
shown as plain bridge lines, so the page is complete without the writer.
"""

from __future__ import annotations

import calendar
import functools
import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Optional

from agent.dashboard import answer_routing_asks, voice_ledger
from agent.lib.root import resolve_project_root

RECENT_ASKS = 20            # asks kept word for word on the page
RECENT_CHATS = 20           # chat exchanges kept word for word
SEGMENT_SIZE = 12           # exchanges in a segment
SETTLE_HOURS = 4            # a day, and an ask that sent a directive, settle this long after
QUIET_MINUTES = 10          # an exchange that sent no directive settles this long after
PLAIN_AFTER_HOURS = 6       # a closed segment with no ok summary enters in plain form
RUNNING_CONTEXT_TOKENS = 12_000
BRIDGE_LINES_TOKENS = 3_500  # size limit of the Bridge lines section (R16)
EARLIER_ASK_CHARS = 120     # bridge line: the start of an ask or a typed line
CHAT_ANSWER_TAIL = 200      # bridge line: the end of a chat answer
DAY_LINE_MAX = 12           # directives, and question numbers, listed on a line
STORE_NAME = "running-context.jsonl"
_OPEN_STATUSES = ("running", "pending", "queued", "started", "working",
                  "in_progress")


# ---- small helpers shared with the page builder -------------------------

def _tokens(text: str) -> int:
    return len(text) // 4


def _one_line(text: str, n: int) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n]


def _tail_line(text: str, n: int) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[-n:]


def _day_of(iso: str) -> str:
    return (iso or "")[:10]


@functools.lru_cache(maxsize=65536)     # one page build reads each row's time many times
def _epoch(iso: str) -> Optional[float]:
    try:
        return calendar.timegm(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ"))
    except (ValueError, TypeError):
        return None


def _iso(epoch: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))


def _day_start(day: str) -> Optional[float]:
    try:
        return calendar.timegm(time.strptime(day, "%Y-%m-%d"))
    except ValueError:
        return None


def _is_settled(day: str, now: float) -> bool:
    """A UTC day is settled when it ended more than SETTLE_HOURS ago."""
    start = _day_start(day)
    return start is not None and now >= start + 86400 + SETTLE_HOURS * 3600


_QUESTION_BLOCK = re.compile(r"^\*\*(\d+)\. ", re.M)
_PIN_QUESTION = re.compile(r"\bquestion (\d+)\b", re.I)


def _question_numbers(rows: list[dict]) -> set[int]:
    """Question numbers the rows posed, copied from the rows: a ledger
    ``questions`` entry, a pinned question head, or a ``**N. ...**`` block
    in an ask result or a chat reply."""
    out: set[int] = set()
    for r in rows:
        for q in r.get("questions") or []:
            n = q.get("n") if isinstance(q, dict) else q
            if isinstance(n, int) or (isinstance(n, str) and n.isdigit()):
                out.add(int(n))
        for p in r.get("pins") or []:
            m = _PIN_QUESTION.search((p or {}).get("head") or "")
            if m:
                out.add(int(m.group(1)))
        for text in (r.get("result"), r.get("reply")):
            out.update(int(n) for n in _QUESTION_BLOCK.findall(text or ""))
    return out


def _listed(items: list[str]) -> str:
    shown = items[:DAY_LINE_MAX]
    more = len(items) - len(shown)
    return ", ".join(shown) + (f" and {more} more" if more > 0 else "")


def track_folders() -> set[str]:
    """The names of the tracks: the folders of agent/runtime/tracks/ that
    do not start with a dot. Empty when the folder cannot be read."""
    d = resolve_project_root() / "agent" / "runtime" / "tracks"
    try:
        with os.scandir(d) as entries:
            return {e.name for e in entries
                    if not e.name.startswith(".") and e.is_dir()}
    except OSError:
        return set()


def directive_entries(rows: list[dict]) -> list[tuple[dict, dict]]:
    """The directive entries of the rows that count, each as ``(row,
    entry)`` (R21). An entry counts when its track is the name of a track:
    the ledger is append-only and holds rows in which words of a quoted
    message body were recorded as a track. With no track to compare with,
    every entry counts."""
    found = [(r, d) for r in rows for d in r.get("directives") or []]
    if not found:
        return []
    known = track_folders()
    if not known:
        return found
    return [(r, d) for r, d in found
            if isinstance(d, dict) and str(d.get("track") or "") in known]


def _directive_texts(rows: list[dict]) -> list[str]:
    return [f'{d.get("track") or "a track"} "{d.get("subject") or ""}"'
            for _r, d in directive_entries(rows)]


def _day_line(day: str, asks: list[dict], chats: list[dict]) -> str:
    """One index line for one settled day, from the ledger alone: the
    counts, the directives (track and subject) and the question numbers,
    each copied. Only addenda written no later than SETTLE_HOURS after the
    day ended count, so the line never changes. No model writes it."""
    start = _day_start(day)
    limit = _iso(start + 86400 + SETTLE_HOURS * 3600) if start else ""
    rows = list(asks) + [x for a in asks for x in a.get("addenda") or []
                         if not limit or (x.get("at") or "") <= limit]
    directives = _directive_texts(rows + list(chats))
    questions = sorted(_question_numbers(rows + list(chats)))
    n_chat = sum(len(c.get("lines") or []) or 1 for c in chats)
    line = f"{day}: {len(asks)} asks, {n_chat} reflect chat lines."
    if directives:
        line += f" Directives: {_listed(directives)}."
    if questions:
        line += f" Questions: {_listed([str(n) for n in questions])}."
    return line


def store_file() -> Path:
    """running-context.jsonl, next to the ledger. REFLECT_RUNNING_CONTEXT_FILE
    overrides it (tests)."""
    override = os.environ.get("REFLECT_RUNNING_CONTEXT_FILE")
    if override:
        return Path(override)
    return voice_ledger.ledger_file().with_name(STORE_NAME)


def read_store(path: Optional[Path] = None) -> list[dict]:
    """Every readable line of running-context.jsonl, oldest first. A line
    that is not whole JSON is skipped. A missing file is no lines."""
    try:
        raw = (path or store_file()).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    out: list[dict] = []
    for line in raw.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("segment_id"):
            out.append(row)
    return out


# ---- exchanges -----------------------------------------------------------

def chat_id(group: dict) -> str:
    """The stable id of a chat exchange: ``c-`` plus the first 8 hex
    characters of sha1 of its time and its first typed line, joined by a
    newline. Derived on read; the ledger is not rewritten."""
    lines = group.get("lines") or []
    key = f"{group.get('at') or ''}\n{lines[0] if lines else ''}"
    return "c-" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:8]


def _finished(status: str) -> bool:
    return (status or "").lower() not in _OPEN_STATUSES


def _settle_epoch(ex: dict) -> Optional[float]:
    """When the exchange has settled, as a time; None when it has not
    finished. An ask that sent a directive settles SETTLE_HOURS after its
    newest track update or addendum; any other exchange settles
    QUIET_MINUTES after its newest line. A line counts only when it is
    within that gap of the one before it, so a row that arrives long
    after the rest cannot move the time."""
    if not ex["finished"]:
        return None
    base = _epoch(ex["at"])
    if base is None:
        return None
    row = ex["row"]
    if ex["kind"] == "chat":
        return base + QUIET_MINUTES * 60
    sent = bool(row.get("directives")) or any(
        a.get("directives") for a in row.get("addenda") or [])
    gap = (SETTLE_HOURS * 3600) if sent else QUIET_MINUTES * 60
    times = sorted(t for t in (_epoch(r.get("at") or "") for r in
                               list(row.get("addenda") or [])
                               + list(row.get("updates") or [])) if t is not None)
    end = base
    for t in times:
        if t <= end:
            continue
        if t - end > gap:
            break
        end = t
    return end + gap


def exchanges(rows: Optional[list[dict]] = None,
              recent_asks: int = RECENT_ASKS,
              recent_chats: int = RECENT_CHATS) -> list[dict]:
    """The asks and the reflect chat lines after the newest ``/clear``, in
    time order, each as ``{id, kind, at, day, row, finished, settle,
    left}``. ``id`` is the ask id, or :func:`chat_id` for a chat exchange.
    ``settle`` is the time the exchange has settled (None while it is
    unfinished). ``left`` is the time it left the word-for-word window
    (the time of the exchange that pushed it out), None while it is in
    the window. An exchange with no readable time is left out.
    ``recent_asks`` and ``recent_chats`` are the sizes of the windows (the
    page-size weblab makes them larger than the control's 20)."""
    rows = voice_ledger.read_rows() if rows is None else rows
    cut = voice_ledger.cleared_at(rows)
    # Answer routing forks stay in the list, marked hidden: a segment's id
    # is made of its exchange ids, so leaving them out would re-name past
    # segments and drop their summaries. They push nothing out of a window.
    asks = [a for a in voice_ledger.fold(rows, routing=True)
            if (a.get("at") or "") > cut]
    chats = voice_ledger.chat_groups(
        [r for r in rows if r.get("kind") == "chat" and (r.get("at") or "") > cut])
    out: list[dict] = []
    for kind, items, window in (("ask", asks, recent_asks),
                                ("chat", chats, recent_chats)):
        hidden = ({row.get("ask_id") for row in items
                   if answer_routing_asks.is_routing_row(row)}
                  if kind == "ask" else set())
        shown = [row for row in items
                 if kind != "ask" or row.get("ask_id") not in hidden]
        place = {id(row): i for i, row in enumerate(shown)}
        for row in items:
            at = row.get("at") or ""
            if _epoch(at) is None:
                continue
            i = place.get(id(row))
            if i is None:
                pusher = row  # hidden: in no window
            else:
                pusher = shown[i + window] if i + window < len(shown) else None
            ex = {"id": row.get("ask_id") if kind == "ask" else chat_id(row),
                  "kind": kind, "at": at, "day": _day_of(at), "row": row,
                  "finished": _finished(row.get("status") or ""),
                  "left": _epoch(pusher.get("at") or "") if pusher else None,
                  "hidden": kind == "ask" and row.get("ask_id") in hidden}
            ex["settle"] = _settle_epoch(ex)
            out.append(ex)
    out.sort(key=lambda e: (e["at"], e["id"]))
    return out


# ---- segments --------------------------------------------------------------

def _closed_at(members: list[dict], full: bool, day: str,
               now: float) -> Optional[float]:
    """When a segment closed, or None while it is open. A segment closes
    when every exchange in it has finished and settled and has left the
    windows; one that holds fewer than SEGMENT_SIZE exchanges also needs
    its UTC day to have ended, because the day's next exchange would join
    it. An unfinished exchange holds its segment open."""
    times = []
    for ex in members:
        if ex["settle"] is None or ex["left"] is None:
            return None
        times += [ex["settle"], ex["left"], _epoch(ex["at"])]
    if not full:
        start = _day_start(day)
        if start is None or now < start + 86400:
            return None
        times.append(start + 86400)
    return max(times)


def segments(items: list[dict], now: Optional[float] = None) -> list[dict]:
    """The exchanges cut into segments, oldest first: runs of SEGMENT_SIZE
    inside one UTC day (the ordinal of an exchange restarts at each UTC
    midnight, and the exchanges are already only those after the newest
    ``/clear``). Each is ``{id, day, k, exchanges, closed_at}``; the id is
    derived from the ids of its exchanges, so the same ledger gives the
    same ids. ``closed_at`` is None while the segment is open."""
    now = time.time() if now is None else now
    by_day: dict[str, list[dict]] = {}
    for ex in items:
        by_day.setdefault(ex["day"], []).append(ex)
    out: list[dict] = []
    for day in sorted(by_day):
        day_items = by_day[day]
        for k, start in enumerate(range(0, len(day_items), SEGMENT_SIZE)):
            members = day_items[start:start + SEGMENT_SIZE]
            digest = hashlib.sha1(
                "\n".join(e["id"] for e in members).encode("utf-8")).hexdigest()[:6]
            visible = [e for e in members if not e.get("hidden")]
            if not visible:
                continue
            out.append({"id": f"s{day.replace('-', '')}-{k:02d}-{digest}",
                        "day": day, "k": k, "exchanges": visible,
                        "closed_at": _closed_at(
                            members, len(members) == SEGMENT_SIZE, day, now)})
    return out


def _rows_upto(ex: dict, limit: str) -> list[dict]:
    row = ex["row"]
    if ex["kind"] != "ask":
        return [row]
    return [row] + [a for a in row.get("addenda") or []
                    if not limit or (a.get("at") or "") <= limit]


def segment_line(seg: dict) -> str:
    """The code-written line of a segment: its id, its first and last
    time, the ids of its exchanges, the directives sent (track and
    subject) and the question numbers posed. It reads only rows written no
    later than the time the segment closed, so a row that arrives after
    that does not change it."""
    members = seg["exchanges"]
    limit = _iso(seg["closed_at"]) if seg.get("closed_at") else ""
    rows = [r for ex in members for r in _rows_upto(ex, limit)]
    line = (f"Segment {seg['id']}: {members[0]['at']} to {members[-1]['at']}, "
            f"{len(members)} exchanges ({', '.join(e['id'] for e in members)}).")
    directives = _directive_texts(rows)
    questions = sorted(_question_numbers(rows))
    if directives:
        line += f" Directives: {_listed(directives)}."
    if questions:
        line += f" Questions: {_listed([str(n) for n in questions])}."
    return line


def _bridge_line(ex: dict) -> str:
    row = ex["row"]
    if ex["kind"] == "ask":
        return f"- {ex['id']} {ex['at']} {_one_line(row.get('text') or '', EARLIER_ASK_CHARS)}"
    lines = row.get("lines") or []
    return (f"- {ex['id']} {ex['at']} reflect chat: "
            f"{_one_line(lines[0] if lines else '', EARLIER_ASK_CHARS)} -> "
            f"{_tail_line(row.get('reply') or '', CHAT_ANSWER_TAIL)}")


def bridge_lines(seg_or_items) -> list[str]:
    """One plain line per exchange of a segment (or of a list of
    exchanges): the first 120 characters of an ask; for a chat exchange
    the first 120 of the typed line and the last 200 of the answer."""
    items = seg_or_items["exchanges"] if isinstance(seg_or_items, dict) else seg_or_items
    return [_bridge_line(ex) for ex in items]


def _bridge_section(waiting: list[dict], segs: list[dict],
                    budget: int) -> str:
    """The Bridge lines section: one plain line for each waiting exchange.
    Over ``budget`` tokens, the oldest segments with exchanges waiting are
    shown as one line each (their :func:`segment_line`, which names every
    exchange id) in place of those lines, oldest first, until the section
    fits (R16). A segment whose line is not shorter stays as it is."""
    lines = {e["id"]: _bridge_line(e) for e in waiting}
    replaced: dict[str, str] = {}
    skipped: set[str] = set()

    def text() -> str:
        shown = [replaced.get(e["id"], lines[e["id"]]) for e in waiting
                 if e["id"] not in skipped]
        return "\n".join(["## Bridge lines", ""]
                         + (shown or ["(no bridge lines)"]) + [""]) + "\n"

    out = text()
    for seg in segs:
        if _tokens(out) <= budget:
            break
        ids = [e["id"] for e in seg["exchanges"] if e["id"] in lines]
        if not ids:
            continue
        line = "- " + segment_line(seg)
        if len(line) >= len("\n".join(lines[i] for i in ids)):
            continue
        replaced[ids[0]] = line
        skipped.update(ids[1:])
        out = text()
    return out


def _summary_lines(store: list[dict]) -> dict[str, list[tuple[float, dict]]]:
    """The ok lines of the store by segment id, each with its time, oldest
    first. A line with no readable time or no summary is not usable."""
    out: dict[str, list[tuple[float, dict]]] = {}
    for line in store:
        t = _epoch(line.get("at") or "")
        if (line.get("verdict") == "ok" and t is not None
                and isinstance(line.get("summary"), str) and line["summary"].strip()):
            out.setdefault(line["segment_id"], []).append((t, line))
    for lst in out.values():
        lst.sort(key=lambda p: p[0])
    return out


def entered_segments(segs: list[dict], store: list[dict],
                     now: float) -> list[tuple[dict, Optional[dict]]]:
    """The segments that are on the page, each with the stored summary it
    is shown with (None: plain form). A segment enters once, in order:
    when it has closed and has an ok summary, or PLAIN_AFTER_HOURS after
    it closed. A segment that has not entered holds back every later one.
    The form is fixed when it enters: a summary that arrives later is
    never shown, because showing it would rewrite text already written."""
    ok = _summary_lines(store)
    out: list[tuple[dict, Optional[dict]]] = []
    entry = 0.0
    for seg in segs:
        closed = seg["closed_at"]
        if closed is None:
            break
        lines = ok.get(seg["id"], [])
        e = closed + PLAIN_AFTER_HOURS * 3600
        if lines:
            e = min(e, max(lines[0][0], closed))
        entry = max(entry, e)
        if now < entry:
            break
        usable = [ln for t, ln in lines if t <= entry]
        out.append((seg, usable[-1] if usable else None))
    return out


def _segment_block(seg: dict, summary: Optional[dict]) -> str:
    out = [f"### {segment_line(seg)}", ""]
    if summary:
        out += [summary["summary"].strip(), ""]
        for key, label in (("decided", "Decided"), ("open", "Open")):
            items = [str(x) for x in summary.get(key) or [] if str(x).strip()]
            if items:
                out += [f"{label}: " + "; ".join(items), ""]
    else:
        out += bridge_lines(seg) + [""]
    return "\n".join(out) + "\n"


def render_running_context(rows: Optional[list[dict]] = None,
                           budget: int = RUNNING_CONTEXT_TOKENS,
                           now: Optional[float] = None,
                           store: Optional[list[dict]] = None,
                           recent_asks: int = RECENT_ASKS,
                           recent_chats: int = RECENT_CHATS,
                           bridge_budget: int = BRIDGE_LINES_TOKENS
                           ) -> list[tuple[str, str]]:
    """The three sections the running context fills, as ``(name, text)``:
    ``day lines`` (Earlier), ``Segments`` and ``bridge lines``.

    Segments are in order, oldest first, each in final form. When the day
    lines plus the Segments text pass ``budget`` tokens, the oldest whole
    day of segments is replaced by its day line in one step, and so on
    until the text fits or no settled day is left to replace. The bridge
    lines are the exchanges that have left the windows and are in no
    segment on the page and in no replaced day, limited to
    ``bridge_budget`` tokens (:func:`_bridge_section`)."""
    now = time.time() if now is None else now
    items = exchanges(rows, recent_asks, recent_chats)
    segs = segments(items, now)
    entered = entered_segments(segs, read_store() if store is None else store, now)
    blocks: dict[str, list[str]] = {}
    for seg, summary in entered:
        blocks.setdefault(seg["day"], []).append(_segment_block(seg, summary))
    asks_by_day: dict[str, list[dict]] = {}
    chats_by_day: dict[str, list[dict]] = {}
    items = [ex for ex in items if not ex.get("hidden")]
    for ex in items:
        (asks_by_day if ex["kind"] == "ask" else chats_by_day).setdefault(
            ex["day"], []).append(ex["row"])

    def day_text(done: list[str]) -> str:
        lines = [_day_line(d, asks_by_day.get(d, []), chats_by_day.get(d, []))
                 for d in done]
        return "\n".join(["## Earlier", ""] + (lines or ["(no earlier days)"]) + [""]) + "\n"

    def seg_text(done: list[str]) -> str:
        return "## Segments\n\n" + "".join(
            b for d in sorted(blocks) if d not in done for b in blocks[d])

    compacted: list[str] = []
    for day in sorted(blocks):
        if _tokens(day_text(compacted) + seg_text(compacted)) <= budget:
            break
        if not _is_settled(day, now):
            break
        compacted.append(day)
    placed = {e["id"] for seg, _s in entered if seg["day"] not in compacted
              for e in seg["exchanges"]}
    waiting = [ex for ex in items if ex["left"] is not None
               and ex["id"] not in placed and ex["day"] not in compacted]
    bridge = _bridge_section(waiting, segs, bridge_budget)
    return [("day lines", day_text(compacted)),
            ("Segments", seg_text(compacted)), ("bridge lines", bridge)]
