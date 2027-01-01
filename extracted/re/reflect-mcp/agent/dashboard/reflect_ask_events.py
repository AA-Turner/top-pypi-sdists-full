# @scry.entry
# id: code.reflect-ask-events~c2120038
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:reflect-chat", "reflect-chat", "topic:ask-events", "ask-events", "topic:voice", "voice", "scope:dashboard", "dashboard"]
# summary: >
#   Builds the ask note that Reflect chat puts in front of the originator's next @reflect line. Pure
#   function of the ask records: collect(jobs, updates_by_ask, since, ...) reads the job store's asks
#   (status, started, finished, result, latest "Done so far" progress, addenda) and the track-update log
#   and returns the note text, the new watermark and the keys of the items sent at that second. One entry
#   per ask holds its latest finish or progress and its latest track update; an addendum's finish counts
#   for its parent ask. Caps: 300 characters an item, 6 asks, 2,400 characters a note, overflow as one line
#   of up to 12 ids, finished asks cut before running ones. Nothing is injected per event and no model turn
#   runs for an event. Also: ask note, ask events, ASK EVENTS note, event buffer, watermark,
#   ask_events_through, prepend to next line, running asks, latest per ask, overflow ids, strip_note.
# rationale: >
#   The originator wants to ask Reflect about a running ask instead of asking the Overseer. Deriving the
#   note from the durable ask records, with only a watermark as state, means no event hook can miss an
#   event and a dashboard restart loses nothing (design.reflect-chat-ask-events-and-spoken-reflect~f6fec863).
# applies: >
#   changing what Reflect chat knows about asks, changing the caps of the ask note, debugging a missing or
#   repeated ask event in an @reflect line
# seeded_questions:
#   - "What does the ASK EVENTS note in an @reflect line contain?"
#   - "What is the cap on the ask note?"
#   - "ask_events_through watermark"
#   - "How are ask events deduplicated for Reflect chat?"
# @scry.entry.end
"""The ask note put in front of the originator's next @reflect line.

Format: ``[ASK EVENTS as of <time> ...]`` .. ``[END ASK EVENTS]``, one entry per
ask, the oldest latest-event first so the newest sits next to the typed line.

Deduplication: one entry per ask holding its latest finish or progress and its
latest track update; an addendum finishing counts as an event of its parent ask.
Caps: 300 characters an item, 6 asks, 2,400 characters a note; asks that do not
fit are named in one overflow line of up to 12 ids, finished asks before running
ones. The note holds events at or after ``since`` (delivery is at least once);
``seen`` lists the items already sent at exactly that second so none repeats.
A fresh session has no ``since`` and gets the running asks only (the page it
starts from holds the finished ones).
"""
from __future__ import annotations

import calendar
import time
from typing import Optional

ITEM_CHARS = 300
MAX_ASKS = 6
MAX_NOTE_CHARS = 2_400
MAX_OVERFLOW_IDS = 12
NOTE_OPEN = "[ASK EVENTS"
NOTE_CLOSE = "[END ASK EVENTS]"
_PREFACE = ("Written by code from the ask records since your last line. This is not a "
            "request and the originator did not write it. Full records: "
            "agent/runtime/state/ask-page.md, agent/runtime/state/voice-jobs.json.]")
_RUNNING = ("running",)


def _ts(iso: str) -> float:
    try:
        return float(calendar.timegm(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ")))
    except (ValueError, TypeError):
        return 0.0


def _hhmm(iso: str) -> str:
    return (iso or "")[11:16] + "Z" if len(iso or "") >= 16 else ""


def _cut(text: str, n: int = ITEM_CHARS) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[: n - 6].rstrip() + " [cut]"


def _label(job: dict) -> str:
    title = " ".join(str(job.get("title") or job.get("text") or "").split())
    return _cut(title, 60)


def _mins(iso: str, now: float) -> str:
    secs = max(0, int(now - _ts(iso)))
    return f"{secs // 60} min in" if secs >= 60 else f"{secs} s in"


def _is_running(job: dict) -> bool:
    return job.get("status") in _RUNNING and not job.get("finished_at")


def _entry(root: dict, addenda: list[dict], tracked: list[dict], since: Optional[str],
           seen: set[str], now: float) -> Optional[dict]:
    """One ask's entry: {"id", "at", "running", "lines"} or None when nothing is new."""
    aid = root["job_id"]
    lines: list[str] = []
    keys: list[tuple[str, str]] = []  # (key, at) of the items shown
    last = ""

    def new(kind: str, at: str) -> bool:
        if not at:
            return False
        if since is not None and at < since:
            return False
        return f"{aid}|{kind}|{at}" not in seen

    def note(kind: str, at: str, line: str) -> None:
        nonlocal last
        lines.append(line)
        keys.append((f"{aid}|{kind}|{at}", at))
        last = max(last, at)

    running = _is_running(root)
    head = ""
    fin = root.get("finished_at") or ""
    if not running and fin and (since is not None) and new("finish", fin):
        res = root.get("result") or ""
        head = f"finished {_hhmm(fin)} ({root.get('status') or 'done'})."
        note("finish", fin, "  Result: " + _cut(res) if res else "  (no result text)")
    if running:
        progress = root.get("progress") or []
        if progress:
            p = progress[-1]
            if since is None or new("progress", p.get("at") or ""):
                note("progress", p.get("at") or "", f"  Progress ({_hhmm(p.get('at') or '')}): "
                     + _cut(p.get("text") or ""))
        elif since is None or new("start", root.get("started_at") or ""):
            note("start", root.get("started_at") or "", "  (started; no progress update yet)")
    for ad in sorted(addenda, key=lambda j: j.get("finished_at") or "")[-1:]:
        afin = ad.get("finished_at") or ""
        if not _is_running(ad) and since is not None and new("addendum:" + ad["job_id"], afin):
            note("addendum:" + ad["job_id"], afin,
                 f"  Addendum finished {_hhmm(afin)} ({ad.get('status') or 'done'}): "
                 + _cut(ad.get("result") or ""))
    if tracked:
        up = tracked[-1]
        at = up.get("at") or ""
        if (running or since is not None) and (since is None or new("update:" + str(up.get("id") or ""), at)):
            who = up.get("track") or "a track"
            note("update:" + str(up.get("id") or ""), at,
                 f"  Track update ({who}, {_hhmm(at)}): " + _cut(up.get("text") or ""))
    if not lines:
        return None
    if running:
        head = f"running, {_mins(root.get('started_at') or '', now)}."
    elif not head:
        head = f"finished {_hhmm(fin)} ({root.get('status') or 'done'})."
    text = f'- ask {aid} "{_label(root)}": {head}\n' + "\n".join(lines)
    return {"id": aid, "at": last, "running": running, "text": text, "keys": keys}


def collect(jobs: dict, updates_by_ask: dict, since: Optional[str] = None,
            seen: Optional[list] = None, now: Optional[float] = None) -> dict:
    """Build the note. Returns {"note": str ("" when nothing is new), "through": the
    watermark to keep, "seen": item keys sent at exactly that second, "asks": ids shown}."""
    now = time.time() if now is None else now
    as_of = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now))
    seen_set = set(seen or [])
    values = [j for j in (jobs or {}).values() if isinstance(j, dict) and j.get("job_id")]
    roots = [j for j in values if not j.get("parent")]
    by_parent: dict[str, list[dict]] = {}
    for j in values:
        if j.get("parent"):
            by_parent.setdefault(j["parent"], []).append(j)
    entries = []
    for root in roots:
        e = _entry(root, by_parent.get(root["job_id"], []),
                   (updates_by_ask or {}).get(root["job_id"]) or [], since, seen_set, now)
        if e:
            entries.append(e)
    through = as_of
    if not entries:
        return {"note": "", "through": through, "seen": [], "asks": []}
    # Running asks first, then the newest; each ask is added while the note still fits.
    ranked = sorted(entries, key=lambda e: (e["running"], e["at"]), reverse=True)
    head = f"{NOTE_OPEN} as of {as_of}. {_PREFACE}\n"

    def render(items: list[dict], extra: list[dict]) -> str:
        body = "\n".join(e["text"] for e in sorted(items, key=lambda e: e["at"]))
        ids = [e["id"] for e in sorted(extra, key=lambda e: e["at"])][:MAX_OVERFLOW_IDS]
        tail = ""
        if extra:
            tail = (f"\n- and {len(extra)} more ask{'s' if len(extra) != 1 else ''} changed: "
                    + ", ".join(ids) + (", ..." if len(extra) > len(ids) else ""))
        return head + body + tail + "\n" + NOTE_CLOSE

    shown: list[dict] = []
    over: list[dict] = []
    for e in ranked:
        if len(shown) < MAX_ASKS and len(render(shown + [e], over + ranked[len(shown) + len(over) + 1:])) <= MAX_NOTE_CHARS:
            shown.append(e)
        else:
            over.append(e)
    text = render(shown, over)
    if len(text) > MAX_NOTE_CHARS:  # even the head and overflow line do not fit: hard cut
        text = text[: MAX_NOTE_CHARS - len(NOTE_CLOSE) - 1].rstrip() + "\n" + NOTE_CLOSE
    sent = [k for e in shown for k in e["keys"]]
    # Asks past the caps are named in the overflow line only; the watermark moves past them.
    keep = sorted(k for k, at in sent if at == through)
    return {"note": text + "\n\n", "through": through, "seen": keep, "asks": [e["id"] for e in shown]}


def strip_note(text: str) -> str:
    """The typed line without a note put in front of it (for drawing a turn from the log)."""
    if text.startswith(NOTE_OPEN) and NOTE_CLOSE in text:
        return text.partition(NOTE_CLOSE)[2].lstrip("\n")
    return text
