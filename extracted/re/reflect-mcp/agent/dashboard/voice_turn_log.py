# @scry.entry
# id: code.voice-turn-log~1642741b
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:turn-taking"
#   - "turn-taking"
#   - "topic:instrumentation"
#   - "instrumentation"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   Server side of the /voice turn-signal log (unit U0 of
#   design.voice-turn-queue~dda47cfd). POST /voice/turns/log takes a batch
#   of page events ({"events": [...]}, each with kind and t) and appends
#   one JSON line per event, plus a server timestamp, to
#   agent/runtime/state/voice-turns.jsonl. The file rotates daily (UTC):
#   on the first write of a new day the old file is renamed
#   voice-turns-YYYY-MM-DD.jsonl and kept. Retention (originator,
#   2026-12-16): conversation rows are kept; vad, vol and mode rows are
#   dropped from day files more than 14 days old, by expire_signal_rows,
#   which runs right after each daily rotation. No off-box archive (D1 if
#   ever built). Batches are capped at 500 events. Text is stored in full:
#   a row is cut only when its line would pass 256 KB (MAX_LINE_BYTES),
#   and that row carries truncated and the original length (text_len).
#   Until 2026-12-17 the cap was 8 KB and a longer row kept 2,048
#   characters of its text. Transcript text stays on this machine
#   (agent/runtime/state is gitignored). Also: voice_turn_log,
#   /voice/turns/log, voice-turns.jsonl, turn signal log, vad_score log,
#   volume log, mode changes, daily rotation, U0, floor tracker data,
#   retention, 14-day expiry, signal row expiry, expire_signal_rows,
#   line cap, truncated flag, text_len, transcript cut off, 2048
#   characters, full transcript text, verbatim record.
# rationale: >
#   U1 ships the FloorTracker with guessed thresholds (2.0 s silence, 6 s
#   reply pending, volume levels); U4 needs real turn timings from live
#   sessions to set them, and this endpoint records those timings.
# applies: >
#   changing the /voice turn log endpoint, reading voice-turns.jsonl,
#   tuning FloorTracker thresholds, changing turn log rotation, changing
#   turn log retention
# seeded_questions:
#   - "Where does the /voice turn-signal log get written?"
#   - "voice-turns.jsonl rotation"
#   - "How long are vad, vol and mode rows kept in the turn log?"
#   - "turn log retention expire signal rows 14 days"
#   - "How does /voice/turns/log batch events?"
#   - "Why is a voice transcript cut off at 2,048 characters in the turn log?"
#   - "turn log line cap truncated text_len"
# @scry.entry.end
"""POST /voice/turns/log: append batched /voice turn signals to a JSONL file."""
from __future__ import annotations

import json
import logging
import os
import re
import tempfile
import threading
import time
from pathlib import Path

from fastapi import Request
from fastapi.responses import JSONResponse

from agent.dashboard import voice_state as _voice_state
from agent.lib.root import resolve_project_root

_log = logging.getLogger(__name__)

STATE_DIR = resolve_project_root() / "agent" / "runtime" / "state"
LOG_FILE = STATE_DIR / "voice-turns.jsonl"

MAX_EVENTS_PER_POST = 500
# The log is the only copy of what was said in a call, and the
# originator's memoir projects copy from it word for word. So text is
# stored in full. The cap is a guard against a runaway page, set far past
# any spoken turn (the longest row before this was about 10 KB).
MAX_LINE_BYTES = 262144  # 256 KB, every kind
_KIND_MAX = 40
_CUT_KEYS = ("text", "event")

_lock = threading.Lock()

# Called with each posted batch after it is written: the voice context
# window (voice_context.ingest) reads the transcript rows from it.
HOOKS: list = []

# Retention (originator, 2026-12-16): signal rows are only needed for
# threshold tuning; conversation rows are kept. Any kind not listed here
# is kept, so new conversation kinds are safe by default.
EXPIRE_KINDS = frozenset({"vad", "vol", "mode"})
EXPIRE_AFTER_DAYS = 14
_DAY_FILE = re.compile(r"-(\d{4}-\d{2}-\d{2})(?:\.\d+)?\.jsonl$")


def _utc_date(ts: float) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(ts))


def rotate_if_stale(path: Path, now: float | None = None) -> Path | None:
    """Rename path to <stem>-<date>.jsonl when it was last written on an
    earlier UTC day. Returns the rotated path, or None."""
    now = time.time() if now is None else now
    try:
        mtime = path.stat().st_mtime
    except FileNotFoundError:
        return None
    day = _utc_date(mtime)
    if day == _utc_date(now):
        return None
    target = path.with_name(f"{path.stem}-{day}{path.suffix}")
    n = 1
    while target.exists():  # a second rotation the same day never overwrites
        target = path.with_name(f"{path.stem}-{day}.{n}{path.suffix}")
        n += 1
    os.replace(path, target)
    return target


def _expired_kind(raw: bytes) -> bool:
    """True when raw is a JSON line whose kind is in EXPIRE_KINDS."""
    try:
        rec = json.loads(raw)
    except ValueError:
        return False
    return isinstance(rec, dict) and rec.get("kind") in EXPIRE_KINDS


def trim_file(path: Path) -> int:
    """Drop EXPIRE_KINDS rows from path; keep every other line byte-for-byte
    and in order. Atomic: temp file in the same directory, then rename, so
    a failure leaves the original intact. Returns rows dropped."""
    lines = path.read_bytes().splitlines(keepends=True)
    kept = [ln for ln in lines if not _expired_kind(ln)]
    dropped = len(lines) - len(kept)
    if not dropped:
        return 0
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp",
                               dir=path.parent)
    try:
        os.fchmod(fd, path.stat().st_mode & 0o7777)  # mkstemp makes 0600
        with os.fdopen(fd, "wb") as fh:
            fh.writelines(kept)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise
    return dropped


def expire_signal_rows(directory: Path, stem: str = "voice-turns",
                       now: float | None = None) -> int:
    """Trim EXPIRE_KINDS rows from rotated day files whose filename date is
    more than EXPIRE_AFTER_DAYS days before today (UTC). The live file and
    newer day files are untouched. Age comes from the filename, not mtime,
    because a trim rewrites the file. Returns total rows dropped."""
    now = time.time() if now is None else now
    cutoff = _utc_date(now - EXPIRE_AFTER_DAYS * 86400)
    total = 0
    for path in sorted(directory.glob(f"{stem}-*.jsonl")):
        m = _DAY_FILE.search(path.name)
        if not m or m.group(1) >= cutoff:
            continue
        try:
            total += trim_file(path)
        except OSError as exc:
            _log.warning("voice_turn_log: expiry failed for %s: %s", path, exc)
    return total


def _clean(evt) -> dict | None:
    """Validate one page event: an object with a short str kind and numeric t."""
    if not isinstance(evt, dict):
        return None
    kind = evt.get("kind")
    t = evt.get("t")
    if not isinstance(kind, str) or not kind or len(kind) > _KIND_MAX:
        return None
    if isinstance(t, bool) or not isinstance(t, (int, float)):
        return None
    return evt


def _capped(record: dict, ascii_only: bool) -> str:
    """One JSON line for record, at most MAX_LINE_BYTES long.

    A line under the cap is returned whole. Over the cap, the largest of
    text and event is cut to the longest prefix that fits, and the row
    gets truncated and <key>_len, the length before the cut in
    characters. Raises UnicodeEncodeError when ascii_only is false and
    the record holds a lone surrogate."""
    def dumps(obj) -> str:
        return json.dumps(obj, default=str, ensure_ascii=ascii_only)

    def size(obj) -> int:
        return len(dumps(obj).encode())

    line = dumps(record)
    if len(line.encode()) <= MAX_LINE_BYTES:
        return line
    record = dict(record)
    record["truncated"] = True
    keys = sorted((k for k in _CUT_KEYS if k in record),
                  key=lambda k: size(record[k]), reverse=True)
    for key in keys:
        val = record[key] if isinstance(record[key], str) else dumps(record[key])
        record[key + "_len"] = len(val)
        record[key] = ""
        room = MAX_LINE_BYTES - size(record)
        lo, hi = 0, max(0, min(len(val), room))  # a character is >= 1 byte
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if size(val[:mid]) - 2 <= room:  # 2: the quotes
                lo = mid
            else:
                hi = mid - 1
        record[key] = val[:lo]
        line = dumps(record)
        if len(line.encode()) <= MAX_LINE_BYTES:
            return line
    # Still too long without text or event: keep what places the row.
    return dumps({"srv": record.get("srv"), "kind": record["kind"],
                  "t": record["t"], "conv": record.get("conv"),
                  "truncated": True})


def _line(evt: dict, srv: str) -> str:
    record = {"srv": srv, **evt}
    try:
        return _capped(record, ascii_only=False)
    except UnicodeEncodeError:
        # A lone surrogate cannot be written as UTF-8. Escaped (\udXXX)
        # it reads back as the same text, so the row is kept, not lost.
        return _capped(record, ascii_only=True)


def append_events(events: list, path: Path | None = None,
                  now: float | None = None) -> tuple[int, int]:
    """Append valid events to the log. Returns (written, dropped)."""
    # A dashboard process that does not own the live state (a second
    # instance) logs to its own temp folder: voice_state.path().
    path = _voice_state.path(LOG_FILE) if path is None else path
    now = time.time() if now is None else now
    srv = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now))
    good = [e for e in (_clean(x) for x in events) if e is not None]
    dropped = len(events) - len(good)
    if not good:
        return 0, dropped
    lines = "".join(_line(e, srv) + "\n" for e in good)
    rotated = None
    with _lock:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            rotated = rotate_if_stale(path, now)
            with path.open("a", encoding="utf-8") as fh:
                fh.write(lines)
        except OSError as exc:
            _log.warning("voice_turn_log: write failed: %s", exc)
            return 0, len(events)
    if rotated is not None:
        # Once a UTC day, on its first write. Day files are no longer
        # appended to, so the trim runs outside the lock.
        expire_signal_rows(path.parent, path.stem, now)
    return len(good), dropped


def register_routes(app, authed_fn, denied_fn) -> None:
    @app.post("/voice/turns/log")
    async def voice_turns_log(request: Request):
        """Append a batch of turn signals: {"events": [{kind, t, ...}, ...]}."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            return JSONResponse({"error": "json body required"}, status_code=400)
        events = body.get("events") if isinstance(body, dict) else None
        if not isinstance(events, list):
            return JSONResponse({"error": "events list required"}, status_code=400)
        if len(events) > MAX_EVENTS_PER_POST:
            return JSONResponse(
                {"error": f"at most {MAX_EVENTS_PER_POST} events per post"},
                status_code=413)
        written, dropped = append_events(events)
        for hook in HOOKS:
            try:
                hook(events)
            except Exception as exc:  # noqa: BLE001 — the log stays written
                _log.warning("voice_turn_log: hook failed: %s", exc)
        return JSONResponse({"ok": True, "written": written, "dropped": dropped})
