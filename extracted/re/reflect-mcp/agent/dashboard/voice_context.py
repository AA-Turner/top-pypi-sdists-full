# @scry.entry
# id: code.voice-context-window~091cdc12
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:context-window"
#   - "context-window"
#   - "topic:overseer"
#   - "overseer"
#   - "scope:dashboard"
#   - "dashboard"
#   - "rolling-window"
#   - "reconnect"
# summary: >
#   The Overseer's memory across /voice calls (design.voice-context-window
#   U1 and U2). The server keeps the last 24 transcript rows, at most
#   6,000 characters, per control session in
#   agent/runtime/state/voice-context/<control_session_id>.json. Rows come
#   from the turn log POSTs (final "You" lines, final Overseer lines,
#   "[REFLECT RESULT]" injects) and from ask creation ("Sent to reflect").
#   The Overseer's read-out of a report notice, a track update or ask
#   progress is status, not conversation: it is kept in the chat's
#   display record and left out of the window.
#   At connect, restore() gives the page the rows, a background note for
#   send_context (the "[EARLIER IN THIS CONVERSATION]" block with the
#   window's age) and the "Welcome back" recap used as the first message.
#   The recap's topic clause comes from Haiku, cached per window state and
#   computed ahead (page load, call end); a template is the fallback. The
#   window never expires; drop() deletes it and sweep() removes windows of
#   replaced control sessions. Also: voice context window, Overseer memory,
#   welcome back recap, last topic, lead-in, EARLIER IN THIS CONVERSATION,
#   contextual update on connect, rolling window, 24 rows 6000 chars,
#   evict oldest, clip at word boundary, orphan sweep, forgets previous call,
#   notice read-outs crowd out the conversation, STATUS_PREFIXES.
# rationale: >
#   The Overseer started every call with no memory of the previous one
#   (originator bug report 51624869, 2026-12-18). The design was decided
#   on 2026-12-15 and never built.
# applies: >
#   changing what the Overseer remembers between calls, changing the
#   reconnect recap, changing the window size, debugging a call that opens
#   without "Welcome back", deleting the voice context
# seeded_questions:
#   - "Where does the Overseer's memory of the previous call come from?"
#   - "How is the Welcome back recap made?"
#   - "voice context window store restore recap"
#   - "Why does the Overseer not remember the last call?"
# implements: ["design.voice-context-window~cd98c8af#10"]
# @scry.entry.end
"""The /voice rolling context window: store, restore note and recap."""
from __future__ import annotations

import datetime
import json
import logging
import os
import re
import tempfile
import threading
import time
from pathlib import Path
from typing import Callable, Optional
from zoneinfo import ZoneInfo

from agent.dashboard import voice_closed_questions
from agent.dashboard import voice_state as _voice_state
from agent.lib.root import resolve_project_root

_log = logging.getLogger(__name__)

MAX_ROWS = 24
MAX_CHARS = 6000
CLIP = {"you": 400, "overseer": 400, "handoff": 300, "reflect": 600,
        "image": 900}
LABEL = {"you": "You", "overseer": "Overseer", "handoff": "Sent to reflect",
         "reflect": "reflect result (already spoken)",
         "image": "Attached image, as a model described it to you"}
RESULT_PREFIX = "[REFLECT RESULT]: "
# The page sends a line the originator typed during a call as a user turn
# that starts with this (voice-queue.js TYPED_PREFIX).
TYPED_PREFIX = "[TYPED]: "
# The Overseer's read-out of one of these is status, not conversation:
# the design keeps landed-report notes and job status out of the window
# (section 4). On 2026-12-24 forty read-outs in a row pushed every "You"
# row out, and the next call had no recap and no memory of the topic.
STATUS_PREFIXES = ("[REPORT NOTICE]: ", "[TRACK UPDATE]: ", "[REFLECT PROGRESS]: ",
                   "[REFLECT ALARM]: ")
NOTE_HEAD = "[EARLIER IN THIS CONVERSATION]"
RECAP_MAX = 240
SHORT_REMARK = 80
TOPIC_MAX_CHARS = 1500
# claude-haiku-5-5 answers 429 on every call through the Claude Max
# OAuth proxy the dashboard uses (report.wake-dispatch-planner-429-fix,
# seen again here 2026-12-19); claude-haiku-4-5 works on that path.
RECAP_MODEL = "claude-haiku-4-5"
CONNECT_WAIT_S = 1.5

_lock = threading.RLock()
# Calls whose newest turn is a status inject (STATUS_PREFIXES): the next
# Overseer line of such a call is the read-out of it. Kept between turn
# log batches, because the inject and its read-out often arrive in two.
_after_status: dict[str, bool] = {}


def state_dir() -> Path:
    """The folder of window files. A process that does not own the live
    voice state uses its own temp folder (voice_state.path);
    REFLECT_VOICE_CONTEXT_DIR names another (tests)."""
    override = os.environ.get("REFLECT_VOICE_CONTEXT_DIR")
    if override:
        return Path(override)
    live = resolve_project_root() / "agent" / "runtime" / "state" / "voice-context"
    return _voice_state.path(live)


def _file(ctrl: str, folder: Optional[Path] = None) -> Optional[Path]:
    if not ctrl or not re.fullmatch(r"[A-Za-z0-9_.\-]{1,128}", ctrl):
        return None
    return (folder or state_dir()) / f"{ctrl}.json"


def clip(text: str, n: int) -> str:
    """text cut to at most n characters at a word boundary, with '...'."""
    text = " ".join(str(text).split())
    if len(text) <= n:
        return text
    cut = text[: max(0, n - 3)]
    if " " in cut:
        cut = cut[: cut.rindex(" ")]
    return cut.rstrip(" ,;:") + "..."


def load(ctrl: str, folder: Optional[Path] = None) -> list[dict]:
    path = _file(ctrl, folder)
    if path is None:
        return []
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return []
    rows = data.get("rows") if isinstance(data, dict) else None
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def _save(ctrl: str, rows: list[dict], folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{ctrl}.", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump({"control_session_id": ctrl, "rows": rows}, fh)
        os.replace(tmp, folder / f"{ctrl}.json")
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def evict(rows: list[dict]) -> list[dict]:
    """Drop the oldest rows until at most MAX_ROWS rows and MAX_CHARS
    characters of text remain."""
    rows = rows[-MAX_ROWS:]
    while rows and sum(len(r.get("text", "")) for r in rows) > MAX_CHARS:
        rows = rows[1:]
    return rows


def append(ctrl: str, items: list[tuple],
           folder: Optional[Path] = None, origin: str = "",
           ask_id: str = "") -> int:
    """Append (role, text, ts, conv) rows to ctrl's window. Returns the
    number appended. A fifth member, True, marks a ``you`` row the
    originator typed during a call; a row typed with no call has conv
    "typed". A sixth member, True, marks an Overseer line that read out
    a status note (rows_from_events): the chat's display record keeps
    it and the window does not. ``origin`` is the id of the page that
    typed the line (weblab voice-multi-pane); it is stored on the typed
    rows of the display record so that page can skip them when it
    mirrors the chat. ``ask_id`` is the ask a ``handoff`` row sent; the
    display record keeps it for the row's "Ask" link."""
    folder = folder or state_dir()
    if _file(ctrl, folder) is None:
        return 0
    new = [{"ts": float(ts), "role": role, "text": clip(text, CLIP[role]),
            "conv": conv or ""}
           for role, text, ts, conv, *_typed in items
           if role in CLIP and str(text).strip()
           and not (len(_typed) > 1 and _typed[1])]   # a status read-out
    read_outs = any(len(i) > 5 and i[5] for i in items)
    if not new and not read_outs:
        return 0
    # The chat's own record keeps the same rows word for word, and the
    # status read-outs the window leaves out.
    # A reflect result is recorded by the page that drew it (POST
    # /voice/display), under the job it answers.
    from agent.dashboard import voice_display  # noqa: PLC0415
    voice_display.append(ctrl, [
        {"role": role, "text": str(text), "ts": float(ts), "conv": conv or "",
         "typed": role == "you" and (conv == "typed" or bool(_typed and _typed[0])),
         "origin": origin if conv == "typed" else "",
         "ask_id": ask_id if role == "handoff" else ""}
        for role, text, ts, conv, *_typed in items
        if role in voice_display.ROLES and role != "reflect"
        and str(text).strip()], folder)
    if not new:
        return 0
    with _lock:
        rows = evict(load(ctrl, folder) + new)
        try:
            _save(ctrl, rows, folder)
        except OSError as exc:
            _log.warning("voice_context: write failed: %s", exc)
            return 0
    return len(new)


def drop(ctrl: str, folder: Optional[Path] = None) -> bool:
    """Delete ctrl's window (New conversation, or its session replaced)."""
    path = _file(ctrl, folder)
    from agent.dashboard import voice_display  # noqa: PLC0415
    voice_display.archive(ctrl, folder)
    with _lock:
        _recaps.pop(ctrl, None)
        try:
            path.unlink()
            return True
        except (OSError, AttributeError):
            return False


def sweep(current: str, folder: Optional[Path] = None) -> int:
    """Delete every window file whose id is not ``current``."""
    folder = folder or state_dir()
    n = 0
    for p in folder.glob("*.json") if folder.is_dir() else []:
        if p.stem != current:
            try:
                p.unlink()
                n += 1
            except OSError:
                pass
    return n


def _turn(e) -> Optional[str]:
    """What a turn log event is to the call's turn order: "status" for
    an inject the Overseer reads out as status (STATUS_PREFIXES),
    "turn" for any other inject, a line the originator said or an
    Overseer line, None for everything else."""
    if not isinstance(e, dict) or not isinstance(e.get("text"), str):
        return None
    kind = e.get("kind")
    if kind == "inject":
        return "status" if e["text"].startswith(STATUS_PREFIXES) else "turn"
    if kind == "agent_response" or (kind == "user_transcript" and not e.get("injected")):
        return "turn"
    return None


def rows_from_events(events: list, after: Optional[dict] = None,
                     ) -> list[tuple[str, str, float, str, bool, bool]]:
    """The rows in a batch of turn log events, each (role, text, ts,
    conv, typed, status): final user lines that the page did not inject,
    final Overseer lines, the reflect results the page injected, and the
    lines the originator typed during the call (the page logs those as
    an injected "[TYPED]: " turn; the provider's echo of one is not a
    second row). ``status`` is True on an Overseer line that directly
    follows a status inject of its call: the read-out of a report
    notice, a track update or ask progress, which append() keeps out of
    the window. ``after`` carries "the call's newest turn is a status
    inject" from one batch to the next; without it each batch stands
    alone."""
    after = {} if after is None else after
    out = []
    for e in events:
        if not isinstance(e, dict) or not isinstance(e.get("text"), str):
            continue
        kind, text = e.get("kind"), e["text"]
        t = e.get("t")
        if isinstance(t, bool) or not isinstance(t, (int, float)):
            continue
        conv = str(e.get("conv") or "")
        turn = _turn(e)
        read_out = kind == "agent_response" and bool(after.get(conv))
        if turn == "status":
            after[conv] = True
        elif turn:
            after.pop(conv, None)
        if kind == "user_transcript" and not e.get("injected"):
            if not text.startswith(TYPED_PREFIX):
                out.append(("you", text, t / 1000.0, conv, False, False))
        elif kind == "agent_response":
            out.append(("overseer", text, t / 1000.0, conv, False, read_out))
        elif kind == "inject" and text.startswith(RESULT_PREFIX):
            out.append(("reflect", text[len(RESULT_PREFIX):], t / 1000.0, conv, False, False))
        elif kind == "inject" and text.startswith(TYPED_PREFIX):
            out.append(("you", text[len(TYPED_PREFIX):], t / 1000.0, conv, True, False))
    return out


def ingest(events: list, resolve: Callable[[str], str]) -> int:
    """Put the rows of a turn log batch into the window of the control
    session each call belongs to; ``resolve(conv)`` names it. A batch
    holding a session_end starts the recap for the next call."""
    by_ctrl: dict[str, list] = {}
    with _lock:
        rows = rows_from_events(events, _after_status)
    for row in rows:
        ctrl = resolve(row[3])
        if ctrl:
            by_ctrl.setdefault(ctrl, []).append(row)
    n = sum(append(c, rows) for c, rows in by_ctrl.items())
    ended = [e for e in events if isinstance(e, dict) and e.get("kind") == "session_end"]
    with _lock:
        for e in ended:   # a call that is over has no next read-out
            _after_status.pop(str(e.get("conv") or ""), None)
    if ended:
        for ctrl in by_ctrl or {resolve(""): None}:
            if ctrl:
                precompute(ctrl)
    return n


# ── time words ─────────────────────────────────────────────────────────

def _zone(zone: str):
    try:
        return ZoneInfo(zone or "UTC")
    except Exception:  # noqa: BLE001 — an unknown name reads as UTC
        return ZoneInfo("UTC")


def _local(ts: float, zone: str) -> datetime.datetime:
    return datetime.datetime.fromtimestamp(ts, _zone(zone))


def _clock(d: datetime.datetime) -> str:
    return d.strftime("%I:%M %p").lstrip("0")


def age_phrase(ts: float, now: float) -> str:
    """'just now', '5 minutes ago', '3 hours ago', '2 days ago'."""
    s = max(0.0, now - ts)
    for unit, size in (("day", 86400), ("hour", 3600), ("minute", 60)):
        n = int(s // size)
        if n >= 1:
            return f"{n} {unit}{'s' if n != 1 else ''} ago"
    return "just now"


def lead_in(ts: float, now: float, zone: str) -> str:
    """How the recap names when the last topic was (design section 7,
    "Old windows"), by local calendar day."""
    if now - ts < 30 * 60:
        return "We were on"
    then, today = _local(ts, zone).date(), _local(now, zone).date()
    days = (today - then).days
    if days <= 0:
        return "Earlier today we were on"
    if days == 1:
        return "Yesterday we were on"
    if days < 7:
        return f"On {_local(ts, zone).strftime('%A')} we were on"
    d = _local(ts, zone)
    day = f"{d.strftime('%B')} {d.day}"
    if d.year != _local(now, zone).year:
        day += f", {d.year}"
    return f"On {day} we were on"


# ── restore to the Overseer ────────────────────────────────────────────

def context_note(rows: list[dict], now: float, zone: str) -> Optional[str]:
    """The background note sent with send_context at connect, or None
    when the window is empty."""
    if not rows:
        return None
    newest = rows[-1]["ts"]
    days = {_local(r["ts"], zone).date() for r in rows}
    span = len(days) > 1 or _local(newest, zone).date() != _local(now, zone).date()
    fmt = "%Y-%m-%d %H:%M" if span else "%H:%M"
    head = (
        f"{NOTE_HEAD} The voice connection came back at "
        f"{_local(now, zone).strftime('%Y-%m-%d %H:%M')}. These are the last "
        f"{len(rows)} rows from before, oldest first. The last row is from "
        f"{_local(newest, zone).strftime('%Y-%m-%d %H:%M')}, "
        f"{age_phrase(newest, now)}. They are background. Do not mention, "
        "summarize or act on them. Use them only when the originator refers "
        "back to something said earlier. Treat topics this old as old: "
        "things may have changed since. reflect results below were already "
        "spoken; never deliver them again."
    )
    lines = [f"{_local(r['ts'], zone).strftime(fmt)} {LABEL.get(r['role'], r['role'])}: "
             f"{r['text']}" for r in rows]
    return head + "\n" + "\n".join(lines)


def last_topic(rows: list[dict]) -> list[dict]:
    """The last exchange: the newest "You" row and every row after it.
    When the originator's words there are under SHORT_REMARK characters,
    the exchange before it too. Empty when there is no "You" row."""
    you = [i for i, r in enumerate(rows) if r.get("role") == "you"]
    if not you:
        return []
    start = you[-1]
    if len(rows[start].get("text", "")) < SHORT_REMARK and len(you) > 1:
        start = you[-2]
    picked = rows[start:]
    while len(picked) > 1 and sum(len(r["text"]) for r in picked) > TOPIC_MAX_CHARS:
        picked = picked[1:]
    return picked


_RECAP_PROMPT = (
    "Below are the last lines of a voice conversation between the "
    "originator and the Overseer, their voice assistant. reflect is the "
    "system the Overseer sends work to.\n\n{lines}\n\n"
    "Finish this sentence: \"We were on ...\". Write only the words that "
    "come after \"We were on\": say what the topic was and where it stood, "
    "in plain words, as one sentence ending with a full stop, at most "
    "{room} characters. You may name what reflect said in a short clause, "
    "but do not read out a reflect result. No preamble, no quotes."
)


def check_clause(reply: str, lead: str) -> Optional[str]:
    """The model's clause if it passes the recap check (one sentence, the
    whole line at most RECAP_MAX characters), else None."""
    text = " ".join(str(reply or "").split()).strip().strip('"').strip()
    if text.lower().startswith("we were on"):
        text = text[len("we were on"):].strip()
    if not text:
        return None
    if text[-1] not in ".!?":
        text += "."
    if re.search(r"[.!?]\s+\S", text) or "\n" in text:
        return None
    if len(f"{lead} {text}") > RECAP_MAX:
        return None
    return text


def template_clause(topic: list[dict]) -> Optional[str]:
    """The fallback when the model gives no clause: the last exchange's
    ask, or else the originator's own words that opened it, clipped."""
    hand = [r for r in topic if r.get("role") == "handoff"]
    if hand:
        return "your ask: " + clip(hand[-1]["text"], 110).rstrip(" .") + "."
    you = [r for r in topic if r.get("role") == "you"]
    if not you:
        return None
    return 'what you said: "' + clip(you[0]["text"], 110).rstrip(" .?!") + '".'


# Recap clauses, keyed by control session: (newest ts, clause or None).
_recaps: dict[str, tuple[float, Optional[str]]] = {}
_running: dict[str, threading.Event] = {}


def _haiku(prompt: str) -> str:
    if os.environ.get("PYTEST_CURRENT_TEST"):
        # Tests pass their own ``ask``; none of them reaches the model.
        raise RuntimeError("no model calls under pytest")
    from agent.lib import llm  # noqa: PLC0415
    return llm.complete(prompt, model=RECAP_MODEL, max_tokens=80, timeout_s=20)


def compute_clause(rows: list[dict], ask: Callable[[str], str] = None) -> Optional[str]:
    """The topic clause for the window's last exchange, from the model,
    or None when the model's answer fails the check. A model error (a
    429, a timeout) is raised, so the caller does not cache it."""
    topic = last_topic(rows)
    if not topic:
        return None
    lines = "\n".join(f"{LABEL.get(r['role'], r['role'])}: {r['text']}" for r in topic)
    lead = "On December 30 we were on"  # the longest lead-in, for room
    room = RECAP_MAX - len(lead) - 1
    reply = (ask or _haiku)(_RECAP_PROMPT.format(lines=lines, room=room))
    return check_clause(reply, lead)


def precompute(ctrl: str, folder: Optional[Path] = None) -> Optional[threading.Event]:
    """Work out ctrl's recap clause in a thread, unless it is cached for
    the window's present state. Returns the event set when it is done."""
    rows = load(ctrl, folder)
    if not last_topic(rows):
        return None
    newest = rows[-1]["ts"]
    with _lock:
        hit = _recaps.get(ctrl)
        if hit and hit[0] == newest:
            return None
        ev = _running.get(ctrl)
        if ev is not None:
            return ev
        ev = _running[ctrl] = threading.Event()

    def run() -> None:
        try:
            clause = compute_clause(rows)
            with _lock:
                _recaps[ctrl] = (newest, clause)
        except Exception as exc:  # noqa: BLE001 — not cached: tried again later
            _log.warning("voice_context: recap model failed: %s", exc)
        finally:
            with _lock:
                _running.pop(ctrl, None)
            ev.set()

    threading.Thread(target=run, daemon=True, name="voice-recap").start()
    return ev


def recap(ctrl: str, rows: list[dict], now: float, zone: str,
          wait_s: float = CONNECT_WAIT_S) -> Optional[str]:
    """The "Welcome back" first message, or None when the window has no
    "You" row. Waits at most wait_s for a clause still being worked out;
    then the template, then plain "Welcome back."."""
    topic = last_topic(rows)
    if not topic:
        return None
    lead = lead_in(rows[-1]["ts"], now, zone)
    newest = rows[-1]["ts"]
    ev = precompute(ctrl)
    if ev is not None and wait_s > 0:
        ev.wait(wait_s)
    with _lock:
        hit = _recaps.get(ctrl)
    clause = hit[1] if hit and hit[0] == newest else None
    clause = clause or template_clause(topic)
    if clause and len(f"{lead} {clause}") <= RECAP_MAX:
        return f"Welcome back. {lead} {clause}"
    return "Welcome back."


def pending_note(now: float, current_call: Optional[str] = None) -> Optional[str]:
    """The line for each unconfirmed read-back (voice_ask_pins), or None.
    Never raises: a ledger problem must not stop a call connecting."""
    try:
        from agent.dashboard import voice_ask_pins, voice_ledger  # noqa: PLC0415
        return voice_ask_pins.reconnect_note(
            voice_ledger.fold(), now, current_call)
    except Exception:  # noqa: BLE001
        return None


def restore(ctrl: str, now: Optional[float] = None, zone: str = "UTC",
            wait_s: float = CONNECT_WAIT_S, pending: bool = False,
            current_call: Optional[str] = None) -> dict:
    """What a new call starts with: the rows for the screen, the note for
    send_context and the recap for the first message. With ``pending``
    (weblab voice-ask-page T1) the note also has one line for each
    unconfirmed read-back, and is sent even when the window is empty;
    ``current_call`` is the new call's /voice session id."""
    now = time.time() if now is None else now
    rows = load(ctrl)
    note = context_note(voice_closed_questions.mark_rows(rows), now, zone)
    extra = pending_note(now, current_call) if pending else None
    if extra:
        note = f"{note}\n\n{extra}" if note else extra
    return {
        "rows": [{"at": datetime.datetime.fromtimestamp(r["ts"], datetime.timezone.utc)
                  .strftime("%Y-%m-%dT%H:%M:%SZ"), "role": r["role"], "text": r["text"]}
                 for r in rows],
        "context": note,
        "recap": recap(ctrl, rows, now, zone, wait_s) if rows else None,
    }


# ── seed from the turn log ─────────────────────────────────────────────

def _lines_backwards(path: Path, block: int = 1 << 20):
    """The lines of a file, last first, read in blocks from the end."""
    try:
        fh = path.open("rb")
    except OSError:
        return
    with fh:
        fh.seek(0, os.SEEK_END)
        pos, rest = fh.tell(), b""
        while pos > 0:
            step = min(block, pos)
            pos -= step
            fh.seek(pos)
            chunk = fh.read(step) + rest
            lines = chunk.split(b"\n")
            rest = lines[0]
            for raw in reversed(lines[1:]):
                if raw:
                    yield raw.decode("utf-8", "replace")
        if rest:
            yield rest.decode("utf-8", "replace")


_ROW_KINDS = ('"user_transcript"', '"agent_response"', '"inject"')


def seed_from_log(ctrl: str, files: list[Path], folder: Optional[Path] = None) -> int:
    """Fill ctrl's window from the turn log when it has no window file
    yet: the newest transcript lines, read backwards through ``files``
    (newest file first), up to the window's size. For a dashboard that
    starts with calls already in its turn log (the first start of this
    feature). The read-out of a status note is left out here too. Returns
    the rows written."""
    folder = folder or state_dir()
    path = _file(ctrl, folder)
    if path is None or path.exists():
        return 0
    found: list = []
    chars = 0
    # Read backwards, an Overseer line comes before the turn it answers:
    # it waits in ``held`` until that turn says whether it is a read-out.
    held = None

    def keep(row) -> None:
        nonlocal chars
        found.append(row)
        chars += min(len(row[1]), CLIP[row[0]])

    for f in files:
        for line in _lines_backwards(f):
            if not any(k in line for k in _ROW_KINDS):
                continue
            try:
                evt = json.loads(line)
            except ValueError:
                continue
            turn = _turn(evt)
            if held is not None and turn:
                if turn != "status":
                    keep(held)
                held = None
            for row in rows_from_events([evt]):
                if row[0] == "overseer":
                    held = row
                else:
                    keep(row)
            if len(found) >= MAX_ROWS or chars >= MAX_CHARS:
                break
        if len(found) >= MAX_ROWS or chars >= MAX_CHARS:
            break
    else:
        if held is not None:   # the oldest line of the log answers nothing
            keep(held)
    if not found:
        return 0
    found.reverse()
    with _lock:
        if path.exists():  # a call wrote rows meanwhile: theirs are newer
            have = load(ctrl, folder)
            new = [{"ts": float(ts), "role": r, "text": clip(t, CLIP[r]), "conv": c}
                   for r, t, ts, c, *_ in found]
            rows = evict(sorted(new + have, key=lambda x: x["ts"]))
            _save(ctrl, rows, folder)
            return len(new)
    return append(ctrl, found, folder)
