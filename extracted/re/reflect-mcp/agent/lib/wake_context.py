# @scry.entry
# id: code.wake-context-record~1d35e15e
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:wake-context", "wake-context", "topic:wake-page", "wake-page",
#        "topic:dashboard", "dashboard", "topic:runtime", "runtime",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   The per-wake context record: one small JSON file, context.json, next
#   to a wake's transcript.jsonl, written once when the wake ends. It
#   holds what the wake page's header needs for a finished wake and that
#   is gone or costly to read afterwards: the last focus (status.yaml
#   clears it at exit), the sleep summary, the newest per-minute summary
#   (progress-summary.json is overwritten by the next wake), the ids of
#   the messages that started the wake, and the messages it sent. Also
#   sent_from_transcript, which reads a running wake's sends from its
#   transcript a new slice at a time. Originator request 90e78de0 unit 3.
#   Also: context.json, wake context record, write_record, read_record,
#   sent messages of a wake, wake page header data, finished wake focus.
# rationale: >
#   The events log, the only other place these facts live for a finished
#   wake, is about 494 MB a day; the page must not scan it on load.
# applies: >
#   changing what the wake page header shows for a finished wake,
#   changing what a wake writes when it ends, reading a wake's sends
# seeded_questions:
#   - "Where does a finished wake's focus come from on the wake page?"
#   - "What is context.json in a wake directory?"
#   - "wake context record write_record read_record"
#   - "How does the dashboard know which messages a wake sent?"
# @scry.entry.end
# @scry.bind wake-context-record report.reflect-worker-n7-wake-page-context-opinion~12e2eb76
"""The per-wake context record (context.json) and a wake's sends."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import tempfile
from pathlib import Path

RECORD_NAME = "context.json"
SCHEMA = 1
_MAX_TEXT = 2000
_SEND_TOOLS = ("mcp__reflect__track", "mcp__reflect__inbox")
_MD_PATH = re.compile(r'/[^\s"\\]+\.md')


def _text(v: object) -> str | None:
    s = str(v or "").strip()
    return s[:_MAX_TEXT] if s else None


def sent_entry(recipient: str, path: str) -> dict | None:
    """One sent message as the record keeps it; None when no file was written."""
    if not path or not path.endswith(".md"):
        return None
    return {"to": str(recipient or "?"), "name": Path(path).name}


def write_record(wake_dir: Path, *, wake: str, track: str, instance: int, status: dict,
                 progress: dict, sleep_summary: str | None, sent: list[tuple[str, str]],
                 ended_at: dt.datetime | None = None) -> Path:
    """Write context.json into ``wake_dir`` (atomic replace) and return its path.

    ``status`` is the instance's status.yaml as it was before the exit
    write cleared it; ``progress`` is progress-summary.json, kept only
    when it belongs to this wake; ``sent`` is (recipient, inbox path) per
    send, and a send with no written file is left out.
    """
    ps = progress if str(progress.get("wake_id") or "").strip() in ("", wake) else {}
    summary = _text(ps.get("summary"))
    rec = {
        "schema": SCHEMA,
        "wake": wake,
        "track": track,
        "instance": int(instance),
        "ended_at": (ended_at or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "focus": _text(status.get("focus")),
        "goal": _text(status.get("goal")),
        "acceptance": [str(a)[:_MAX_TEXT] for a in status.get("acceptance") or []],
        "sleep_summary": _text(sleep_summary),
        "summary": {"text": summary, "at": str(ps.get("timestamp") or "") or None} if summary else None,
        "initiating_messages": [str(m) for m in (status.get("initiating_messages") or [])],
        # The followups and mail the wake said it was on: how a followup
        # wake is traced back to the message behind it.
        "working_on": [str(n) for n in (status.get("working_on") or [])],
        "sent": [e for r, p in sent if (e := sent_entry(r, p)) is not None],
    }
    wake_dir.mkdir(parents=True, exist_ok=True)
    target = wake_dir / RECORD_NAME
    fd, tmp = tempfile.mkstemp(dir=str(wake_dir), prefix=".context-", suffix=".json")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(rec, f, indent=1)
        os.replace(tmp, target)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return target


def read_record(wake_dir: Path) -> dict | None:
    """The wake's context.json, or None when it has none or it is unreadable."""
    try:
        rec = json.loads((wake_dir / RECORD_NAME).read_text())
    except (OSError, ValueError):
        return None
    return rec if isinstance(rec, dict) and rec.get("schema") == SCHEMA else None


# Per transcript: (inode, bytes read, pending tool ids → recipient, sends found).
_scan_cache: dict[Path, tuple[int, int, dict[str, str], list[dict]]] = {}


def _scan_line(line: str, pending: dict[str, str], found: list[dict]) -> None:
    if '"tool_use_id"' in line and pending:
        try:
            content = json.loads(line).get("data", {}).get("content") or []
        except ValueError:
            return
        for item in content if isinstance(content, list) else []:
            if not isinstance(item, dict) or item.get("tool_use_id") not in pending:
                continue
            to = pending.pop(item["tool_use_id"])
            m = _MD_PATH.search(json.dumps(item.get("content")))
            if m and not item.get("is_error"):
                found.append({"to": to, "name": Path(m.group(0)).name})
        return
    if not any(t in line for t in _SEND_TOOLS) or '"send"' not in line:
        return
    try:
        content = json.loads(line).get("data", {}).get("content") or []
    except ValueError:
        return
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict) or block.get("name") not in _SEND_TOOLS:
            continue
        inp = block.get("input") or {}
        if inp.get("action") == "send" and block.get("id"):
            pending[block["id"]] = str(inp.get("to") or inp.get("track") or "?")


def sent_from_transcript(path: Path | None) -> list[dict]:
    """Messages a wake sent with the reflect track or inbox tool, read from
    its transcript. Only the bytes added since the last call are read."""
    if path is None:
        return []
    try:
        st = path.stat()
    except OSError:
        return []
    ino, done, pending, found = _scan_cache.get(path, (st.st_ino, 0, {}, []))
    if ino != st.st_ino or st.st_size < done:
        ino, done, pending, found = st.st_ino, 0, {}, []
    if st.st_size > done:
        try:
            with path.open("rb") as f:
                f.seek(done)
                chunk = f.read(st.st_size - done)
        except OSError:
            return list(found)
        end = chunk.rfind(b"\n") + 1  # a line still being written is read next time
        for raw in chunk[:end].splitlines():
            _scan_line(raw.decode("utf-8", "replace"), pending, found)
        done += end
    _scan_cache[path] = (ino, done, pending, found)
    return list(found)
