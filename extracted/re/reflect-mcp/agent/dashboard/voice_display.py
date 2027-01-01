# @scry.entry
# id: code.voice-display-record~5e67fee1
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:display-record"
#   - "display-record"
#   - "topic:transcript"
#   - "transcript"
#   - "topic:overseer"
#   - "overseer"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   The display record of the /voice chat: every line the chat showed
#   (typed and spoken lines, Overseer replies, sent asks, ask results,
#   addenda, and the tool steps behind an Overseer reply) stored word for word, with its line breaks, links, ask and
#   ref text, one JSON line each, in
#   agent/runtime/state/voice-context/<control_session_id>.display.jsonl.
#   It is separate from the context window (voice_context.py), which is
#   the Overseer's short memory and clips each row to 400 characters, keeps
#   24 rows and collapses whitespace. GET /voice/context draws the chat
#   after a page refresh from this record (newest RESTORE_ROWS rows), and
#   from the window only for rows older than the record's first row. New
#   conversation archives the record to a .dropped- file instead of
#   deleting it. Also: voice display record, chat restore after refresh,
#   typed message lost on reload, links lost after refresh, full transcript
#   store, unclipped rows, display.jsonl, POST /voice/display, markdown
#   survives reload, Overseer chat history.
# rationale: >
#   After a page refresh the chat was rebuilt from the context window, so
#   typed replies lost their links past character 400, lost their line
#   breaks, and older rows were evicted (originator bug ad aacaac66,
#   2026-12-21). The model's memory and the screen's record have different
#   limits, so each gets its own store.
# applies: >
#   changing what the chat shows after a reload, adding a kind of chat row,
#   debugging a missing message or link after refresh, changing the New
#   conversation reset
# seeded_questions:
#   - "Where does the chat get its rows after a page refresh?"
#   - "Why were typed messages and links lost on refresh?"
#   - "voice display record vs context window"
#   - "How do I keep a chat row from being clipped?"
# @scry.entry.end
"""The /voice chat's display record: what the screen showed, unclipped."""
from __future__ import annotations

import datetime
import hashlib
import json
import logging
import os
import threading
import time
from pathlib import Path
from typing import Optional

from agent.dashboard import voice_context as _ctx

_log = logging.getLogger(__name__)

# One row's text is kept up to this many characters (a guard against a
# runaway body, not a display limit; a long report fits several times).
MAX_TEXT = 200_000
# The page draws the newest this-many rows after a refresh. The file keeps
# every row.
RESTORE_ROWS = 200
# "links" is a row of links the Overseer posted (voice_post_link.py);
# "steps" holds the tool calls behind a reply as JSON (voice_steps.py).
ROLES = ("you", "overseer", "handoff", "reflect", "addendum", "links", "steps")
# The most one live poll reads; a longer backlog comes in further polls.
MAX_READ = 4 << 20
# The cursor of a record that does not exist yet.
NO_CURSOR = "0:0"

_lock = threading.RLock()


def _path(ctrl: str, folder: Optional[Path] = None) -> Optional[Path]:
    base = _ctx._file(ctrl, folder or _ctx.state_dir())
    return None if base is None else base.with_name(f"{ctrl}.display.jsonl")


def row_key(role: str, text: str, ask: str = "", ref: str = "") -> str:
    """The identity of a row a page sends, so two open tabs sending the
    same line store it once."""
    raw = "\x1f".join((role, ask, ref, text))
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:20]


def _parse(raw: bytes, base: int = 0) -> list[dict]:
    """The rows in ``raw``, a whole number of lines starting at byte
    ``base`` of the file. Each row carries ``_off``, the byte offset of its
    line, which is its id for the live mirror (GET /voice/live)."""
    rows, pos = [], 0
    for line in raw.split(b"\n"):
        start, pos = pos, pos + len(line) + 1
        if not line.strip():
            continue
        try:
            row = json.loads(line.decode("utf-8"))
        except ValueError:
            continue
        if isinstance(row, dict) and isinstance(row.get("text"), str) \
                and row.get("role") in ROLES and isinstance(row.get("ts"), (int, float)):
            row["_off"] = base + start
            rows.append(row)
    return rows


def _whole_lines(raw: bytes) -> bytes:
    """``raw`` cut after its last newline: a line still being written is
    not a line yet."""
    return raw[:raw.rfind(b"\n") + 1] if raw else raw


# path -> (inode, bytes read, the keys in them). A long chat's record is
# megabytes; parsing it all to dedupe one append held a send for 0.1 s.
_keys_read: dict[str, tuple[int, int, set]] = {}


def _stored_keys(path: Path) -> set:
    """The keys of the rows on disk, reading only what was appended since
    the last call. A renamed or shorter file is read again from its start.
    Call under ``_lock``."""
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        _keys_read.pop(str(path), None)
        return set()
    try:
        st = os.fstat(fd)
        ino, off, keys = _keys_read.get(str(path), (0, 0, set()))
        if ino != st.st_ino or off > st.st_size or (off and os.pread(fd, 1, off - 1) != b"\n"):
            off, keys = 0, set()
        raw = _whole_lines(os.pread(fd, st.st_size - off, off))
    except OSError:
        return set()
    finally:
        os.close(fd)
    keys.update(r["key"] for r in _parse(raw) if r.get("key"))
    _keys_read[str(path)] = (st.st_ino, off + len(raw), keys)
    return keys


def parse_cursor(cursor) -> Optional[tuple[int, int]]:
    """``"<inode>:<offset>"`` as (inode, offset), or None when it is not
    a cursor."""
    try:
        ino, off = str(cursor).split(":")
        ino, off = int(ino), int(off)
    except ValueError:
        return None
    return (ino, off) if ino >= 0 and off >= 0 else None


def snapshot(ctrl: str, folder: Optional[Path] = None) -> tuple[list[dict], str]:
    """Every stored row of ctrl's chat, oldest first by time, and the
    cursor just after the last whole line that read took. The two come
    from one read, so a pane that restores these rows and then polls from
    the cursor misses nothing and draws nothing twice."""
    path = _path(ctrl, folder)
    if path is None:
        return [], NO_CURSOR
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return [], NO_CURSOR
    try:
        ino = os.fstat(fd).st_ino
        chunks = []
        while True:
            chunk = os.read(fd, 1 << 20)
            if not chunk:
                break
            chunks.append(chunk)
    except OSError:
        return [], NO_CURSOR
    finally:
        os.close(fd)
    raw = _whole_lines(b"".join(chunks))
    rows = _parse(raw)
    rows.sort(key=lambda r: r["ts"])
    return rows, f"{ino}:{len(raw)}"


def load(ctrl: str, folder: Optional[Path] = None) -> list[dict]:
    """Every stored row of ctrl's chat, oldest first."""
    return snapshot(ctrl, folder)[0]


def read_from(ctrl: str, cursor, folder: Optional[Path] = None) -> dict:
    """The rows written after ``cursor``, for GET /voice/live:
    ``{rows, cursor, reset}``.

    ``cursor`` is the ``<inode>:<offset>`` an earlier read or GET
    /voice/context returned; None or an unreadable cursor reads from the
    start of the file. Only the bytes after the offset are read, so a poll
    costs what is new, not the length of the conversation. Rows come back
    in write order, each ``{id, at, ts, role, text, ref?, ask?, typed?, conv?,
    origin?, turn?}`` where ``id`` is the byte offset of the row's line and ``ts``
    is when the line was spoken, in seconds (the pane puts a row where it
    was spoken, not where it was written). A line
    still being written (no newline yet) is left for the next poll.

    ``reset`` is true when the file is not the one the cursor points into
    (New conversation renamed it, so a new file has a new inode) or is
    shorter than the cursor: the pane clears its chat and redraws from GET
    /voice/context. A reset carries no rows and the cursor of the file's
    present end. A cursor from before the file existed (``0:0``) reads the
    first file from its start with no reset."""
    want = parse_cursor(cursor) if cursor not in (None, "") else (0, 0)
    path = _path(ctrl, folder)
    if want is None:
        want = (0, 0)
    try:
        fd = os.open(path, os.O_RDONLY) if path is not None else None
    except OSError:
        fd = None
    if fd is None:
        return {"rows": [], "cursor": NO_CURSOR, "reset": want[0] != 0}
    try:
        st = os.fstat(fd)
        ino, off = want
        reset = (ino != 0 and ino != st.st_ino) or off > st.st_size
        if reset:
            end = _whole_lines(_tail_read(fd, 0, st.st_size))
            return {"rows": [], "cursor": f"{st.st_ino}:{len(end)}", "reset": True}
        raw = _whole_lines(_tail_read(fd, off, st.st_size - off))
    except OSError:
        return {"rows": [], "cursor": f"{want[0]}:{want[1]}", "reset": False}
    finally:
        os.close(fd)
    rows = []
    for r in _parse(raw, off):
        out = {"id": r.pop("_off"), "at": _iso(r["ts"]), "ts": r["ts"],
               "role": r["role"], "text": r["text"]}
        for name in ("ref", "ask", "ask_id", "conv", "origin", "turn"):
            if r.get(name):
                out[name] = r[name]
        if r.get("typed"):
            out["typed"] = True
        rows.append(out)
    return {"rows": rows, "cursor": f"{st.st_ino}:{off + len(raw)}", "reset": False}


def _tail_read(fd: int, offset: int, size: int) -> bytes:
    """Up to MAX_READ bytes from ``offset`` (the rest comes on the next
    poll)."""
    return os.pread(fd, min(max(size, 0), MAX_READ), offset) if size > 0 else b""


def append(ctrl: str, items: list[dict], folder: Optional[Path] = None) -> int:
    """Append rows {role, text, ts, conv?, ref?, ask?, typed?, key?} to
    ctrl's record (``turn`` is the id of the reflect chat turn a typed
    line started). A row whose key is already stored is skipped. Returns
    the number written."""
    path = _path(ctrl, folder)
    if path is None:
        return 0
    with _lock:
        seen = set(_stored_keys(path)) if any(i.get("key") for i in items) else set()
        out = []
        for it in items:
            role, text = it.get("role"), it.get("text")
            if role not in ROLES or not isinstance(text, str) or not text.strip():
                continue
            key = str(it.get("key") or "")
            if key and key in seen:
                continue
            seen.add(key)
            row = {"ts": float(it.get("ts") or time.time()), "role": role,
                   "text": text[:MAX_TEXT]}
            for name in ("conv", "ref", "ask", "ask_id", "key", "origin", "turn"):
                if it.get(name):
                    row[name] = str(it[name])[:MAX_TEXT if name == "ask" else 2000]
            if it.get("typed"):
                row["typed"] = True
            out.append(row)
        if not out:
            return 0
        if any(r["role"] == "you" for r in out):
            # The final line replaces the live words the mirror panes show.
            from agent.dashboard import voice_interim_words  # noqa: PLC0415
            voice_interim_words.clear(ctrl, "you")
        # The Overseer's reply words are not cleared here: the final row
        # lands near the start of the speech, and a mirror pane keeps
        # growing its row until the calling pane has said the whole reply
        # (or says it was cut). The words expire by themselves.
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out)
            fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
            try:
                os.write(fd, payload.encode("utf-8"))
            finally:
                os.close(fd)
        except OSError as exc:
            _log.warning("voice_display: write failed: %s", exc)
            return 0
    # The push sockets of the mirror panes read the new rows now.
    from agent.dashboard import voice_interim_words  # noqa: PLC0415
    voice_interim_words.notify()
    return len(out)


def archive(ctrl: str, folder: Optional[Path] = None) -> bool:
    """New conversation: the record is renamed, not deleted (wake.md
    Entry 0018), and no longer restored."""
    path = _path(ctrl, folder)
    if path is None:
        return False
    from agent.dashboard import voice_interim_words  # noqa: PLC0415
    voice_interim_words.clear(ctrl)
    with _lock:
        try:
            path.rename(path.with_name(
                f"{ctrl}.dropped-{int(time.time())}.display.jsonl"))
            return True
        except OSError:
            return False


def _iso(ts: float) -> str:
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc) \
        .strftime("%Y-%m-%dT%H:%M:%SZ")


def restore_rows(ctrl: str, window_rows: list[dict],
                 limit: int = RESTORE_ROWS,
                 folder: Optional[Path] = None,
                 shown: Optional[list[dict]] = None) -> list[dict]:
    """What the page draws after a refresh: the newest ``limit`` rows of
    the record as {at, role, text, ref?, ask?, typed?}. Context-window
    rows (``window_rows``, dicts with ts) older than the record's first
    row come before them, so a conversation that began before the record
    did keeps what the window still has. ``shown`` is the record's rows when
    the caller already read them (``snapshot``)."""
    if shown is None:
        shown = load(ctrl, folder)
    first = shown[0]["ts"] if shown else None
    older = [r for r in window_rows
             if r.get("role") != "image"       # for the model, not the chat
             and (first is None or r.get("ts", 0) < first)]
    out = []
    for r in older + shown:
        row = {"at": _iso(r["ts"]), "role": r["role"], "text": r["text"]}
        for name in ("ref", "ask", "ask_id", "turn"):
            if r.get(name):
                row[name] = r[name]
        if r.get("typed"):
            row["typed"] = True
        out.append(row)
    return out[-limit:] if limit else out
