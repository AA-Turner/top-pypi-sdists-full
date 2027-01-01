# <!-- @scry.entry
# id: code.msg-at-repair~9f19c876
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:benchmark-ledger"
#   - "benchmark-ledger"
#   - "msg_at"
# summary: >
#   One-off repair of inbox_messages[].msg_at on deliverable rows, run
#   as `reflect benchmark repair-msg-at [--dry-run]`. For each linked
#   message it finds the message file (its path, or the .consumed/
#   folder beside it) and sets msg_at by the rule in
#   agent/runtime/inbox_received.py; a message whose file is gone keeps
#   its stated time, or its file-name stamp when that time is
#   1970-01-01. Either way msg_at is never later than the entry's
#   linked_at, and it is ISO UTC with colons. Each changed record gets one
#   ledger line; a second run changes nothing.
#   Also: repair-msg-at, fix msg_at 1970, dashed msg_at, msg_at after
#   linked_at, received time repair.
# rationale: >
#   Rows linked before the received-time rule hold 1970-01-01, dashed
#   times and times later than the link (followup 2026-12-19T00-18-19Z),
#   which put wrong figures on the Benchmarks card and into wait_time.
# applies: >
#   repairing msg_at on deliverable rows, checking which rows hold a bad
#   received time, re-running the msg_at repair after a restore
# seeded_questions:
#   - "How do I fix msg_at 1970 on deliverable rows?"
#   - "reflect benchmark repair-msg-at"
#   - "msg_at repair ledger"
# @scry.entry.end -->
"""Set inbox_messages[].msg_at on deliverable rows by the received-time rule."""
from __future__ import annotations

import re
from contextlib import nullcontext
from pathlib import Path
from typing import Any

from agent.runtime.benchmark.records import Records
from agent.runtime.holders import normalize_ts
from agent.runtime.inbox_received import pick, stated_at, written_at

EVENT = "repair-msg-at"
_NAME_TS = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}[-:]\d{2}[-:]\d{2}Z)")


def find_message(msg_path: str) -> Path | None:
    """The message file: its linked path, or the ``.consumed/`` beside it."""
    if not msg_path:
        return None
    p = Path(msg_path)
    for cand in (p, p.parent / ".consumed" / p.name):
        if cand.is_file():
            return cand
    return None


def entry_msg_at(entry: dict[str, Any]) -> str | None:
    """The msg_at this entry should hold, or None to leave it as it is."""
    path = str(entry.get("msg_path") or "")
    f = find_message(path)
    if f is not None:
        try:
            text = f.read_text(encoding="utf-8")
        except OSError:
            text = ""
        got = pick(stated_at(f, text), written_at(f))
    else:
        old = normalize_ts(entry.get("msg_at"))
        if old and old.startswith("1970-"):
            old = None
        if old is None:
            m = _NAME_TS.match(Path(path).name)
            old = normalize_ts(m.group(1)) if m else None
        got = old
    # A message is received before it is linked.
    return pick(got, normalize_ts(entry.get("linked_at")))


def repaired_extras(extras: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """(extras with msg_at set, how many entries changed)."""
    msgs = extras.get("inbox_messages")
    if not isinstance(msgs, list):
        return extras, 0
    out, changed = [], 0
    for e in msgs:
        if isinstance(e, dict):
            new = entry_msg_at(e)
            if new and new != e.get("msg_at"):
                e = {**e, "msg_at": new}
                changed += 1
        out.append(e)
    if not changed:
        return extras, 0
    return {**extras, "inbox_messages": out}, changed


def _rows(records: Records) -> list[tuple[str, dict[str, Any]]]:
    return sorted(
        (r["id"], r["extras"])
        for r in records.deliverables(where=lambda ex: ex.get("inbox_messages"))
    )


def repair(
    tracks_root: Path, db_path: Path, *, dry_run: bool = False, by: str = "cli",
) -> dict[str, Any]:
    """Returns ``{"dry_run", "rows": [{"id", "changed"}], "entries"}``."""
    res: dict[str, Any] = {"dry_run": bool(dry_run), "rows": [], "entries": 0}
    if not Path(db_path).exists():
        return res
    records = Records.at(tracks_root)
    with nullcontext() if dry_run else records.write() as w:
        for did, current in _rows(records):
            new, changed = repaired_extras(current)
            if not changed:
                continue
            res["rows"].append({"id": did, "changed": changed})
            res["entries"] += changed
            if not dry_run:
                w.update(did, new, EVENT, by)
    return res
