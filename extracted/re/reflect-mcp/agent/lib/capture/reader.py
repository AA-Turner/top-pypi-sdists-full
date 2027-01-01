# @scry.entry
# id: code.capture-reader~f7a7ace3
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:auto-capture", "auto-capture", "topic:loose-ends", "loose-ends",
#        "topic:voice", "voice", "topic:memory", "memory", "scope:lib", "lib"]
# summary: >
#   The reader of the capture pass: the originator's spoken lines (voice
#   log) and typed lines (ask ledger) for a time range, with Overseer and
#   chat replies and asks as context. Drops injected lines, lines the
#   Overseer skipped (skip_turn and no reply: overheard speech), calls of
#   users without the inbox role, and his lines within 3 minutes of "don't
#   save that" / "off the record". Reply text carries the spoken words
#   after an interruption (call_summary's correction rule). Also: capture
#   reader, skip_turn filter, overheard speech, quotable lines, line ids,
#   windows of 80,000 characters, REFLECT_VOICE_LOG_DIR.
# rationale: >
#   What the model may see and what it may quote is decided here, by code,
#   before any model call.
# applies: >
#   changing what the capture pass reads or filters, debugging a missing or
#   overheard line in a capture list, adding a source to the capture pass
# seeded_questions:
#   - "What does the capture pass read?"
#   - "How is overheard speech removed before the model?"
#   - "capture don't save that window"
#   - "Which calls does capture leave out?"
# implements:
#   - "design.capture-pass-facts-loose-ends~2fb608d2"
# @scry.entry.end
"""What the capture pass reads, and what code removes before the model.

Design sections 3 and 5. Only the originator's lines (spoken and typed)
get a line id, so only they can be cited.
"""
from __future__ import annotations

import json
import re
import time
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Optional

from agent.dashboard import call_summary as cs
from agent.dashboard import voice_ledger

USER_KINDS = ("spoken", "typed")
REPLY_CUT = 300
RESULT_CUT = 800
ASK_CUT = 800
LINE_CUT = 20000
WINDOW_CHARS = 80000
SKIP_REVIVE_MS = 15_000     # a reply this soon after a skip_turn undoes it
DONT_SAVE_MS = 3 * 60 * 1000
DONT_SAVE = re.compile(
    r"\b(?:don['’]?t|do not) (?:save|capture) (?:that|this)\b"
    r"|\b(?:don['’]?t|do not) write (?:that|this) down\b"
    r"|\boff the record\b", re.I)
_WANT = (b'"user_transcript"', b'"agent_response"', b'"agent_partial"',
         b'"correction"', b'"skip_turn"', b'"inject"')
_LABEL = {"spoken": "You (spoken)", "typed": "You (typed)",
          "overseer": "Overseer (context)", "reflect": "Reflect reply (context)",
          "ask": "Ask (context)"}


@dataclass
class Entry:
    ms: int
    kind: str                 # spoken | typed | overseer | reflect | ask
    text: str
    conv: str = ""            # the conversation, or "typed"
    note: str = ""            # an ask's directives, questions and result
    id: Optional[int] = None  # a line id; the originator's lines only

    @property
    def mine(self) -> bool:
        return self.kind in USER_KINDS

    def render(self) -> str:
        head = f"[{self.id}] " if self.id is not None else "- "
        cut = LINE_CUT if self.mine else {"ask": ASK_CUT}.get(self.kind, REPLY_CUT)
        out = f"{head}{iso(self.ms)} {_LABEL[self.kind]}: {_one_line(self.text, cut)}"
        return out + (f"\n  {self.note}" if self.note else "")


def iso(ms: int) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%SZ", time.gmtime(ms / 1000.0))


def _ms(stamp) -> Optional[int]:
    try:
        dt = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


def _one_line(text: str, cut: int) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= cut else text[:cut] + " [cut]"


def _jsonl(path: Path) -> Iterable[dict]:
    try:
        f = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return
    with f:
        for line in f:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                yield row


# ---- who may be read -------------------------------------------------------

def allowed_calls(state: Path, emails: set[str]) -> tuple[set[str], set[str]]:
    """``(conversation ids, session ids)`` of users with the inbox role. A
    conversation with no session row is in neither."""
    convs: set[str] = set()
    ids: set[str] = set()
    wanted = {e.lower() for e in emails}
    for row in _jsonl(state / "voice-sessions.jsonl"):
        if str(row.get("user") or "").lower() not in wanted:
            continue
        ids.add(str(row.get("id") or ""))
        if row.get("provider_session_id"):
            convs.add(str(row["provider_session_id"]))
    ids.discard("")
    return convs, ids


# ---- the voice log ---------------------------------------------------------

def _log_files(state: Path, since_ms: int, until_ms: int) -> list[Path]:
    """The days' files that can hold a row of the range, oldest first."""
    low = iso(since_ms - 86_400_000)[:10]
    high = iso(until_ms + 86_400_000)[:10]
    out = [p for p in reversed(cs._dated_files(state))
           if low <= cs._DATED.match(p.name).group(1) <= high]
    return out + [state / cs.LOG_NAME]


def _event(raw: bytes) -> Optional[dict]:
    """A log row as a spoken line, a reply, a correction, a skipped turn or
    an injected line; None for every other row."""
    if not any(w in raw for w in _WANT):
        return None
    try:
        rec = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(rec, dict):
        return None
    kind, conv = rec.get("kind"), str(rec.get("conv") or "")
    at = _ms(rec.get("srv"))
    if at is None and isinstance(rec.get("t"), (int, float)):
        at = int(rec["t"])
    if at is None:
        return None
    if kind == "skip_turn":
        return {"kind": "skip", "conv": conv, "ms": at}
    if kind == "inject" or (kind == "user_transcript" and rec.get("injected") is True):
        return {"kind": "inject", "conv": conv, "ms": at}
    if kind == "agent_partial":
        return {"kind": "partial", "conv": conv, "ms": at}
    return cs._event(raw)


def _voice_events(state: Path, since_ms: int, until_ms: int,
                  convs: set[str]) -> dict[str, list[dict]]:
    by_conv: dict[str, list[dict]] = {}
    for path in _log_files(state, since_ms, until_ms):
        try:
            f = open(path, "rb")
        except OSError:
            continue
        with f:
            for raw in f:
                e = _event(raw)
                if e is not None and e["conv"] in convs:
                    by_conv.setdefault(e["conv"], []).append(e)
    return by_conv


def skipped_lines(events: list[dict]) -> set[int]:
    """The ``id()`` of each spoken line of one conversation that the
    Overseer skipped: a skip_turn followed it and no reply did."""
    dropped: set[int] = set()
    pending: list[dict] = []
    skipped: list[dict] = []
    skipped_at = 0
    injected = False
    for e in events:
        kind = e["kind"]
        if kind == "user_transcript":
            pending.append(e)
            skipped, injected = [], False
        elif kind == "inject":
            injected = True
        elif kind in ("agent_response", "partial"):
            if injected:          # the reply to a notice, not to his line
                continue
            if skipped and e["ms"] - skipped_at <= SKIP_REVIVE_MS:
                dropped -= {id(x) for x in skipped}
            pending, skipped = [], []
        elif kind == "skip" and pending:
            dropped |= {id(x) for x in pending}
            skipped, skipped_at, pending = pending, e["ms"], []
    return dropped


def voice_entries(state: Path, since_ms: int, until_ms: int,
                  convs: set[str], stats: Counter
                  ) -> tuple[list[Entry], list[int]]:
    """The spoken lines and replies, and the times of every "don't save
    that" among his lines."""
    out: list[Entry] = []
    marks: list[int] = []
    for conv, events in _voice_events(state, since_ms, until_ms, convs).items():
        dropped = skipped_lines(events)
        marks += [e["ms"] for e in events
                  if e["kind"] == "user_transcript" and DONT_SAVE.search(e["text"])]
        for e in events:
            if e["kind"] == "user_transcript" and since_ms <= e["ms"] < until_ms:
                stats["spoken_lines"] += 1
                if id(e) in dropped:
                    stats["skipped_lines"] += 1
        spoken = [dict(e, skipped=id(e) in dropped) for e in events
                  if e["kind"] in ("user_transcript", "agent_response", "correction")]
        for row in cs._lines(spoken):
            if not since_ms <= row["ms"] < until_ms or row.get("skipped"):
                continue
            kind = "spoken" if row["kind"] == "user_transcript" else "overseer"
            out.append(Entry(row["ms"], kind, row["text"], conv))
    return out, marks


# ---- the ask ledger --------------------------------------------------------

def _ask_note(row: dict) -> str:
    parts = []
    sent = [f"{d.get('track')}: {_one_line(d.get('subject') or '', 120)}"
            for d in row.get("directives") or [] if isinstance(d, dict)]
    if sent:
        parts.append("directives sent: " + "; ".join(sent))
    if row.get("questions"):
        parts.append("questions posed: " + ", ".join(str(n) for n in row["questions"]))
    if row.get("result"):
        parts.append("result: " + _one_line(row["result"], RESULT_CUT))
    return " | ".join(parts)


def ledger_entries(rows: list[dict], since_ms: int, until_ms: int,
                   calls: set[str]) -> tuple[list[Entry], list[int]]:
    """Typed lines, chat replies and asks of the range, and the times of
    every "don't save that" he typed."""
    out: list[Entry] = []
    marks: list[int] = []
    typed: dict[tuple, tuple[int, str]] = {}
    replies: list[tuple[int, str]] = []
    for row in rows:
        kind = row.get("kind")
        if kind in ("typed", "chat"):
            at = _ms(row.get("typed_at") or row.get("at"))
            text = str(row.get("text") or "")
            if at is not None and text.strip():
                key = (row.get("turn") or at, " ".join(text.split()))
                typed.setdefault(key, (at, text))
            done = _ms(row.get("at"))
            if kind == "chat" and row.get("reply") and done is not None:
                replies.append((done, str(row["reply"])))
        elif kind in ("ask", "addendum"):
            if row.get("source") == "answer-routing" or row.get("answer_questions"):
                continue
            if row.get("call") and row["call"] not in calls:
                continue
            at = _ms(row.get("started_at") or row.get("at"))
            if at is not None and since_ms <= at < until_ms:
                out.append(Entry(at, "ask", str(row.get("text") or ""),
                                 note=_ask_note(row)))
    for at, text in typed.values():
        if DONT_SAVE.search(text):
            marks.append(at)
        if since_ms <= at < until_ms:
            out.append(Entry(at, "typed", text, "typed"))
    out += [Entry(at, "reflect", text) for at, text in replies
            if since_ms <= at < until_ms]
    return out, marks


# ---- the range -------------------------------------------------------------

def read(state: Path, since_ms: int, until_ms: int, emails: set[str],
         stats: Optional[Counter] = None) -> list[Entry]:
    """Every entry of the range, oldest first, filtered, with line ids."""
    stats = Counter() if stats is None else stats
    convs, calls = allowed_calls(state, emails)
    voice, marks = voice_entries(state, since_ms, until_ms, convs, stats)
    rows = voice_ledger.read_rows(state / "ask-ledger.jsonl")
    led, typed_marks = ledger_entries(rows, since_ms, until_ms, calls)
    marks += typed_marks
    out = []
    for e in sorted(voice + led, key=lambda e: e.ms):
        if any(abs(e.ms - m) <= DONT_SAVE_MS for m in marks):
            stats["dont_save_dropped"] += 1
            continue
        if e.mine:
            stats[f"{e.kind}_kept"] += 1
            e.id = stats["spoken_kept"] + stats["typed_kept"]
        out.append(e)
    return out


def windows(entries: list[Entry], limit: int = WINDOW_CHARS) -> list[list[Entry]]:
    """The entries cut into runs of at most ``limit`` rendered characters.
    A run with no line of his has nothing to quote and is left out."""
    out: list[list[Entry]] = [[]]
    size = 0
    for e in entries:
        n = len(e.render()) + 1
        if out[-1] and size + n > limit:
            out.append([])
            size = 0
        out[-1].append(e)
        size += n
    return [w for w in out if any(x.mine for x in w)]
