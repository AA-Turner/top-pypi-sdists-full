# @scry.entry
# id: code.call-summary~244ac960
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:running-context", "running-context", "topic:call-summary", "call-summary", "topic:summary-writer", "summary-writer", "scope:dashboard", "dashboard", "voice-log", "R12"]
# summary: >
#   The Call summary section of the voice ask page (unit R12). Reads the voice log
#   (voice-turns*.jsonl) for the current call: the newest run of spoken lines with no gap over 30
#   minutes, shown while a voice session is live or the newest line is at most 2 hours old.
#   section() builds the page section from files only: the newest ok summary of the call and the
#   newest 4 spoken lines. summarize_call() is the one model call for a call (the writer's pinned
#   model, five checks), appended to call-summaries.jsonl and ask-summary-checks.jsonl; due() is
#   the refresh rule the summary runner asks (a newer spoken line, 5 minutes since the last
#   attempt).
#   Also: call summary, current call, voice call summary, spoken lines, user_transcript,
#   agent_response, corrected_agent_response, call-summaries.jsonl, call id, 30 minute gap,
#   2 hours, refresh rule, No summary yet, summarize_call, writer_input, REFLECT_VOICE_LOG_DIR.
# rationale: >
#   A reflect chat that starts during a voice call, and every ask fork, had nothing from the call
#   on its page; this gives it a checked summary and the last few spoken lines without copying
#   the voice log.
# applies: >
#   changing what the page says about the voice call, changing how a call is told from the next,
#   changing the call summary's prompt, checks or refresh rule, reading call-summaries.jsonl
# seeded_questions:
#   - "Where does the Call summary section of the ask page come from?"
#   - "What is the current call and when does its summary stop showing?"
#   - "How often is the call summary refreshed?"
#   - "call summary voice log spoken lines section"
#   - "call-summaries.jsonl fields"
# depends_on:
#   - "design.running-context-page-final~5c45e304"
#   - "code.summary-attempt~0037a28d"
#   - "code.summary-runner~08ffa9c1"
#   - "code.running-summary-writer~89ace7ad"
# @scry.entry.end
"""The Call summary section and the one model call that writes a call's
summary (unit R12).

Three parts, kept apart:

- reading: ``current_call`` reads the voice log and nothing else. The
  first read walks back from the end of the log to the start of the
  newest call; later reads take only the bytes added since.
- the page: ``section`` is built from the voice log and the stored
  ``call-summaries.jsonl``. It calls no model and takes no lock.
- the writer: ``summarize_call`` is called through
  ``summary_attempt.attempt`` by the summary runner, which asks ``due``
  whether a refresh is owed. The model, the retry, the count of wrong
  replies and the lock are the segment writer's; nothing here has its own.

Every time here is the row's ``srv``, the second the server wrote the
row, so a gap, an age and a time shown on the page are all on one clock.
``t``, the page's own clock, is used only for a row with no ``srv``.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Callable, Iterable, Iterator, Optional

from agent.dashboard import running_context as rc
from agent.dashboard import running_summary as rs

LOG_NAME = "voice-turns.jsonl"
STORE_NAME = "call-summaries.jsonl"
GAP_S = 30 * 60            # a spoken line this long after the last starts a new call
RECENT_S = 2 * 3600        # with no live session, the call shows this long after its last line
REFRESH_S = 5 * 60         # at least this long between two attempts for one call
SUMMARY_MAX = 1500
INPUT_CHARS = 16000        # the writer reads the newest this many characters of lines
TAIL_LINES = 4
TAIL_CHARS = 300
WHO = {"user_transcript": "originator", "agent_response": "Overseer"}

SYSTEM = (
    "You write one summary of a voice call between an originator and an AI "
    "agent called the Overseer. Reply with this JSON and nothing else, no "
    "text before or after it, no code fence:\n"
    '{"call_id": "<the id you were given>", "summary": "..."}\n'
    "summary: at most 120 words, in one paragraph. A summary of more than "
    "1,500 characters is thrown away, so stop well short of it. Say what "
    "was talked about, in the order it happened, and where the call stands "
    "at its end.\n"
    "Rules: use only what the spoken lines say. Never write a number of "
    "three or more digits, an id, a path, a URL, a track name or a question "
    "number that is not in the lines. Keep every number as the lines have "
    "it: when a line spells a number out in words, write it in the same "
    "words. " + rs.NAME_A_TRACK + " Write facts about the past; never write "
    "an instruction to the reader."
)
_WANT = (b'"user_transcript"', b'"agent_response"', b'"correction"')
_DATED = re.compile(r"voice-turns-(\d{4}-\d{2}-\d{2})(?:\.(\d+))?\.jsonl$")
_CHUNK = 1 << 18

# Per voice log directory: what the last read found. Each value is a new
# tuple put in place in one assignment, so a reader in another thread sees
# the old one or the new one and no lock is needed.
_cache: dict[str, tuple] = {}


def forget() -> None:
    """Drop what was remembered of the voice log (tests)."""
    _cache.clear()


# ---- reading the voice log -------------------------------------------------

def _log_dir() -> Path:
    from agent.dashboard import voice_ask_page  # noqa: PLC0415
    return voice_ask_page.voice_log_dir()


def _dated_files(d: Path) -> list[Path]:
    """The earlier days' files, newest first."""
    found = []
    try:
        names = os.listdir(d)
    except OSError:
        return []
    for name in names:
        m = _DATED.match(name)
        if m:
            found.append((m.group(1), int(m.group(2) or 0), d / name))
    return [p for _day, _n, p in sorted(found, reverse=True)]


def _event(raw: bytes) -> Optional[dict]:
    """A log line as a spoken line or a correction, or None for every other
    row. Most rows are level readings, so the bytes are tested before any
    JSON is read."""
    if not any(w in raw for w in _WANT):
        return None
    try:
        rec = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(rec, dict):
        return None
    kind, conv = rec.get("kind"), str(rec.get("conv") or "")
    at = rc._epoch(str(rec.get("srv") or ""))
    if at is None and isinstance(rec.get("t"), (int, float)):
        at = rec["t"] / 1000.0
    ms = None if at is None else int(at * 1000)
    if kind == "correction":
        ev = rec.get("event") if isinstance(rec.get("event"), dict) else {}
        old, new = ev.get("original_agent_response"), ev.get("corrected_agent_response")
        if isinstance(old, str) and isinstance(new, str):
            return {"kind": kind, "conv": conv, "original": old,
                    "corrected": new, "ms": ms}
        return None
    if kind not in WHO:
        return None
    text = rec.get("text")
    # The page marks a transcript that is the echo of a line it injected.
    if not isinstance(text, str) or not text.strip() or rec.get("injected") is True:
        return None
    if ms is None:
        return None
    return {"kind": kind, "who": WHO[kind], "ms": ms, "conv": conv,
            "text": text}


def _lines_back(path: Path, end: int) -> Iterator[bytes]:
    """The whole lines of the first ``end`` bytes of a file that hold one of
    ``_WANT``, newest first, read a block at a time from the end. The other
    lines (level readings, almost all of the file) are never split out, so a
    40 MB file costs a few tens of milliseconds."""
    try:
        f = open(path, "rb")
    except OSError:
        return
    with f:
        size = _CHUNK
        while end > 0:
            start = max(0, end - size)
            f.seek(start)
            buf = f.read(end - start)
            first = 0
            if start:
                first = buf.find(b"\n") + 1
                if first in (0, len(buf)):      # a line longer than the block
                    size *= 2
                    continue
            spans: dict[int, int] = {}
            for want in _WANT:
                at = buf.find(want, first)
                while at >= 0:
                    stop = buf.find(b"\n", at)
                    stop = len(buf) if stop < 0 else stop
                    spans[buf.rfind(b"\n", 0, at) + 1] = stop
                    at = buf.find(want, stop)
            for line in sorted(spans, reverse=True):
                yield buf[line:spans[line]]
            end = start + first


def _whole_end(path: Path) -> tuple[Optional[int], int]:
    """``(inode, offset just after the file's last newline)``; ``(None, 0)``
    when the file is not there. A line still being written is left for the
    next read."""
    try:
        with open(path, "rb") as f:
            st = os.fstat(f.fileno())
            end = st.st_size
            while end > 0:
                start = max(0, end - 65536)
                f.seek(start)
                cut = f.read(end - start).rfind(b"\n")
                if cut >= 0:
                    return st.st_ino, start + cut + 1
                end = start
            return st.st_ino, 0
    except OSError:
        return None, 0


def _newest_call(events: list[dict]) -> list[dict]:
    """The events from the newest call's first spoken line on. A spoken
    line more than GAP_S after the spoken line before it starts a call."""
    start, last = 0, None
    for i, e in enumerate(events):
        if e["kind"] == "correction":
            continue
        if last is not None and e["ms"] - last > GAP_S * 1000:
            start = i
        last = e["ms"]
    return events[start:]


def _scan_back(d: Path, current: Path, end: int,
               upto_ms: Optional[int] = None) -> list[dict]:
    """The newest call's events, oldest first, found by walking back from
    the end of the log, through the earlier days' files when the call
    began before midnight, until a gap over GAP_S or the start of the log.
    With ``upto_ms`` the rows after that time are not there: the call found
    is the newest one as of then."""
    out: list[dict] = []
    newer: Optional[int] = None
    dated = _dated_files(d)
    if upto_ms is not None:
        # A day's file holds that day's rows, so a later day's is skipped.
        day = time.strftime("%Y-%m-%d", time.gmtime(upto_ms / 1000.0))
        dated = [p for p in dated if _DATED.match(p.name).group(1) <= day]
    sources = ([(current, end)] if end else []) + [(p, None) for p in dated]
    for path, upto in sources:
        if upto is None:
            _ino, upto = _whole_end(path)
        for raw in _lines_back(path, upto):
            e = _event(raw)
            if e is None:
                continue
            if upto_ms is not None and (e["ms"] or 0) > upto_ms:
                continue
            if e["kind"] != "correction":
                if newer is not None and newer - e["ms"] > GAP_S * 1000:
                    return out[::-1]
                newer = e["ms"]
            out.append(e)
    return out[::-1]


def _events(d: Optional[Path] = None) -> list[dict]:
    """The spoken lines and corrections of the newest call in the log,
    oldest first."""
    d = d or _log_dir()
    current = d / LOG_NAME
    ino, end = _whole_end(current)
    dated = _dated_files(d)
    newest_dated = dated[0].name if dated else ""
    got = _cache.get(str(d))
    if got and got[0] == ino and got[2] == newest_dated and end >= got[1]:
        _ino, offset, _dated, events = got
        if end == offset:
            return list(events)
        fresh: list[dict] = []
        try:
            with open(current, "rb") as f:
                f.seek(offset)
                for raw in f.read(end - offset).split(b"\n"):
                    e = _event(raw)
                    if e is not None:
                        fresh.append(e)
        except OSError:
            return list(events)
        found = _newest_call(list(events) + fresh)
    else:
        found = _scan_back(d, current, end)
    _cache[str(d)] = (ino, end, newest_dated, tuple(found))
    return found


def _lines(events: Iterable[dict]) -> list[dict]:
    """The call's spoken lines, oldest first. A response that was cut short
    by an interruption carries the words actually spoken: the correction
    row of the same connection whose original text is the response's."""
    lines: list[dict] = []
    for e in events:
        if e["kind"] != "correction":
            lines.append(dict(e))
            continue
        for row in reversed(lines):
            if (row["who"] == "Overseer" and row["conv"] == e["conv"]
                    and row["text"] == e["original"] and "said" not in row):
                row["said"] = e["corrected"]
                break
    for row in lines:
        row["text"] = row.pop("said", row["text"])
    return lines


def call_lines(now: Optional[float] = None) -> list[dict]:
    """The spoken lines, oldest first, of the call that is current at
    ``now``: the newest call among the rows up to then, when its newest line
    is at most GAP_S before ``now``. Empty when there is none. The one
    reader of spoken lines, with the corrections applied, for the call
    summary and for the lean ask start."""
    now = time.time() if now is None else now
    upto = int(now * 1000)
    events = _events()
    if any((e["ms"] or 0) > upto for e in events):
        d = _log_dir()
        current = d / LOG_NAME
        events = _scan_back(d, current, _whole_end(current)[1], upto)
    lines = _lines(events)
    if not lines or now - lines[-1]["ms"] / 1000.0 > GAP_S:
        return []
    return lines


def _live_session() -> bool:
    """Whether the voice session registry holds a session in state live."""
    from agent.dashboard import voice_sessions  # noqa: PLC0415
    try:
        data = json.loads(voice_sessions.state_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    rows = data.get("sessions") if isinstance(data, dict) else None
    if isinstance(rows, dict):
        rows = list(rows.values())
    return any(isinstance(r, dict) and r.get("state") == "live" for r in rows or [])


def current_call(now: Optional[float] = None) -> Optional[dict]:
    """The current call, or None when there is none: the newest call in the
    voice log, while a voice session is live or its newest spoken line is
    at most RECENT_S old. ``{"id", "lines", "first_ms", "last_ms"}``; a
    line is ``{"who", "ms", "conv", "text"}``. The id is ``call-`` and the
    epoch milliseconds of the first spoken line."""
    now = time.time() if now is None else now
    lines = _lines(_events())
    if not lines:
        return None
    if now - lines[-1]["ms"] / 1000.0 > RECENT_S and not _live_session():
        return None
    return {"id": f"call-{lines[0]['ms']}", "lines": lines,
            "first_ms": lines[0]["ms"], "last_ms": lines[-1]["ms"]}


# ---- the stored summaries --------------------------------------------------

def store_file() -> Path:
    """``call-summaries.jsonl``, next to ``ask-summary-checks.jsonl``: one
    line per attempt, appended, never rewritten."""
    return rs.checks_file().with_name(STORE_NAME)


def _stored(call_id: str) -> tuple[Optional[dict], Optional[dict]]:
    """``(the last attempt, the newest ok attempt)`` for a call, read from
    the end of the store. A call's attempts are the store's newest lines,
    so the read stops at the first line of another call."""
    from agent.dashboard import summary_attempt as sa  # noqa: PLC0415
    last = None
    for line in sa._newest_first(store_file()):
        if line.get("call_id") != call_id:
            break
        last = last or line
        if line.get("verdict") == "ok" and isinstance(line.get("summary"), str):
            return last, line
    return last, None


# ---- the writer's input and its checks -------------------------------------

def _clock(ms: int, seconds: bool = False) -> str:
    return time.strftime("%H:%M:%SZ" if seconds else "%H:%MZ", time.gmtime(ms / 1000.0))


def _one_line(text: str) -> str:
    return " ".join((text or "").split())


def writer_input(call: dict) -> tuple[str, int, int, int]:
    """``(text, first_ms, last_ms, chars)``: the call's spoken lines as the
    writer reads them, one ``<time>Z originator: <text>`` or ``<time>Z
    Overseer: <text>`` each, oldest first. Whole lines, the newest that fit
    in INPUT_CHARS; the times are of the first and last line kept."""
    kept: list[tuple[int, str]] = []
    size = 0
    for row in reversed(call["lines"]):
        text = f"{_clock(row['ms'], True)} {row['who']}: {_one_line(row['text'])}"
        if kept and size + len(text) + 1 > INPUT_CHARS:
            break
        text = text[:INPUT_CHARS]
        kept.append((row["ms"], text))
        size += len(text) + 1
    kept.reverse()
    raw = "\n".join(t for _ms, t in kept)
    return raw, kept[0][0], kept[-1][0], len(raw)


def build_prompt(call_id: str, raw: str) -> str:
    """The prompt for one call: its id and its lines."""
    return (f"call_id: {call_id}\n\nSpoken lines of the voice call, oldest "
            f"first ({raw.count(chr(10)) + 1} lines):\n\n{raw}\n\n"
            "Reply with the JSON object only: your first character is { and "
            "your last is }. No code fence, no words before or after.\n")


def run_checks(call_id: str, reply: str, raw: str,
               tracks: Optional[Iterable[str]] = None) -> tuple[Optional[dict], list[dict]]:
    """The five checks of a call summary, which are checks 1 to 5 of the
    segment writer with the call in place of the segment. ``(object,
    failures)``; each failure is ``{"check": n, "what": ...}``."""
    obj, fails = rs.reply_json(reply)
    if obj is None:
        return None, fails
    if not (isinstance(obj, dict) and set(obj) == {"call_id", "summary"}
            and isinstance(obj["call_id"], str) and isinstance(obj["summary"], str)):
        rs._fail(fails, 1, "the JSON is not {call_id, summary}")
        return None, fails
    if obj["call_id"] != call_id:
        rs._fail(fails, 2, f"call_id is {obj['call_id']!r}, not {call_id!r}")
    if not 1 <= len(obj["summary"]) <= SUMMARY_MAX:
        rs._fail(fails, 3, f"summary is {len(obj['summary'])} characters; 1 to {SUMMARY_MAX}")
    fails += rs.invented_specifics([obj["summary"]], raw, tracks,
                                   where="the call's spoken lines")
    fails += rs.instruction_text([obj["summary"]])
    return obj, fails


# ---- the call --------------------------------------------------------------

def summarize_call(call: dict, *, now: Optional[float] = None,
                   complete: Optional[Callable] = None,
                   tracks: Optional[Iterable[str]] = None,
                   attempt: int = 1, failed: Optional[list] = None,
                   model: Optional[str] = None, reply: str = "") -> dict:
    """One model call for one voice call, the five checks, and the two log
    lines. It has the contract ``summary_attempt.attempt`` asks of a
    ``summarize`` function, as ``running_summary.summarize_segment`` has:
    the model is read from ``ask-summary-model.json``, and the returned
    dict holds ``verdict`` (``ok``, ``wrong`` or ``error``) and ``model``.

    The line appended to ``call-summaries.jsonl`` holds the call id, the
    times of the first and last line read, how many characters were read,
    how many spoken lines the call had, the model, the verdict, the
    summary, the tokens and the time. It holds no spoken line. The page
    shows only an ``ok`` line."""
    call_fn = complete or rs.complete_with_usage
    model = model or rs.read_model(now)
    raw, first_ms, last_ms, chars = writer_input(call)
    at = rs._iso(now)
    usage = {"input_tokens": 0, "output_tokens": 0,
             "cache_write_tokens": 0, "cache_read_tokens": 0}
    verdict, fails, obj, error = "error", [], None, None
    fallback_from = None
    said = ""
    try:
        got, used = rs.call_model(call_fn,
                                  build_prompt(call["id"], raw) + rs.retry_note(failed, reply),
                                  model=model, system=SYSTEM,
                                  limit=SUMMARY_MAX)
        if used != model:
            fallback_from, model = model, used
        usage = {k: int(getattr(got, k, 0) or 0) for k in usage}
        if not (got.text or "").strip():
            error = "the reply was empty"
        else:
            said = got.text
            obj, fails = run_checks(call["id"], got.text, raw, tracks)
            verdict = "ok" if not fails else "wrong"
    except Exception as exc:  # noqa: BLE001 - any failure of the call is an error
        error = f"{type(exc).__name__}: {exc}"[:300]
    line = {"call_id": call["id"], "first_ms": first_ms, "last_ms": last_ms,
            "chars": chars, "lines": len(call["lines"]), "model": model,
            "verdict": verdict, "at": at,
            "input_tokens": usage["input_tokens"],
            "output_tokens": usage["output_tokens"]}
    if fallback_from:
        line["fallback_from"] = fallback_from
    if obj is not None:
        line["summary"] = obj["summary"]
    if error:
        line["error"] = error
    if fails:
        line["failed"] = fails
    rs._append(store_file(), line)
    rs._append(rs.checks_file(), dict(
        at=at, call_id=call["id"], model=model, attempt=attempt, verdict=verdict,
        failed=fails, error=error, **usage))
    out = dict(line, failed=fails, attempt=attempt)
    if said:
        out["reply"] = said
    return out


def due(now: Optional[float] = None) -> Optional[dict]:
    """The current call when a refresh of its summary is owed, else None.
    Owed means: a call is current; it has a spoken line the last attempt
    did not read; and the last attempt for it, whatever its verdict, was at
    least REFRESH_S ago. The summary runner asks this before each call
    (unit R7's lock and waits apply on top)."""
    now = time.time() if now is None else now
    call = current_call(now)
    if call is None:
        return None
    last, _ok = _stored(call["id"])
    if last is None:
        return call
    if len(call["lines"]) <= int(last.get("lines") or 0):
        return None
    at = rc._epoch(str(last.get("at") or ""))
    if at is not None and now - at < REFRESH_S:
        return None
    return call


# ---- the page section ------------------------------------------------------

def section(now: Optional[float] = None) -> Optional[tuple[str, str]]:
    """``("Call summary", text)`` while a call is current, else None. Built
    from the voice log and ``call-summaries.jsonl`` only: no model is
    called and no lock is taken. The text is the heading, the newest ``ok``
    summary of this call with the time it was written and the lines it
    covers (or the line that says there is none yet), and the newest
    TAIL_LINES spoken lines, each on one line and cut at TAIL_CHARS."""
    call = current_call(now)
    if call is None:
        return None
    out = [f"## Call summary (voice call from {_clock(call['first_ms'])}, "
           f"last line {_clock(call['last_ms'])})", ""]
    _last, ok = _stored(call["id"])
    if ok is not None:
        first, upto = int(ok.get("first_ms") or 0), int(ok.get("last_ms") or 0)
        written = rc._epoch(str(ok.get("at") or "")) or 0
        covers = (f"covers lines from {_clock(first)} up to {_clock(upto)}"
                  if first > call["first_ms"] else f"covers lines up to {_clock(upto)}")
        out += [f"Summary, written {_clock(int(written * 1000))}, {covers}:",
                _one_line(ok["summary"])[:SUMMARY_MAX], "",
                "Newest spoken lines, exact words from the voice log:"]
    else:
        out.append("No summary yet; newest spoken lines:")
    for row in call["lines"][-TAIL_LINES:]:
        text = _one_line(row["text"])
        if len(text) > TAIL_CHARS:
            text = text[:TAIL_CHARS] + " [cut]"
        out.append(f"- {_clock(row['ms'], True)} {row['who']}: {text}")
    return "Call summary", "\n".join(out) + "\n\n"
