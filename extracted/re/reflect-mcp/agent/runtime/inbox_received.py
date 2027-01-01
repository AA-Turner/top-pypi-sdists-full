# <!-- @scry.entry
# id: code.inbox-received-at~c6d60ab3
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:inbox"
#   - "inbox"
#   - "msg_at"
# summary: >
#   The one rule for when an inbox message was received, used for
#   inbox_messages[].msg_at on deliverable rows (the Benchmarks
#   "Received" figure and wait_time). The time is the message's
#   frontmatter `at:`, else the time stamp at the start of its file
#   name, else the time the file was written (its mtime, which a move
#   between inbox folders keeps). A stated time later than the file's
#   write time is a sender's guess and is replaced by the write time.
#   Always ISO 8601 UTC with colons. Also: msg_at, received time,
#   received_at, 1970-01-01, epoch msg_at, .routing-n0 message with no
#   at, dashed time stamp, message at later than pickup, InboxItemRef.
# rationale: >
#   The planning pass wrote msg_at 1970-01-01 for messages with no
#   `at:` line, copied the dashed file-name form unchanged, and kept
#   sender-guessed times up to 20 minutes after the file was written
#   (followup 2026-12-19T00-18-19Z).
# applies: >
#   linking an inbox message to a deliverable, reading when a message
#   arrived, repairing msg_at on ledger rows
# seeded_questions:
#   - "When was an inbox message received?"
#   - "Why is msg_at 1970-01-01?"
#   - "msg_at later than linked_at"
#   - "inbox message received time rule"
# @scry.entry.end -->
"""When an inbox message was received: ``received_at(path, text)``."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from agent.runtime.holders import first_frontmatter, normalize_ts

_NAME_TS = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}[-:]\d{2}[-:]\d{2}Z)")

# A stated time this far past the write time is still taken as stated
# (clock skew between writers on one box is a second or two).
SKEW_S = 60


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(iso: str) -> datetime:
    return datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def stated_at(path: Path | str, text: str | None) -> str | None:
    """The time the message states: frontmatter ``at:``, else the file name stamp."""
    fm = first_frontmatter(text or "")
    got = normalize_ts(fm.get("at"))
    if got:
        return got
    m = _NAME_TS.match(Path(path).name)
    return normalize_ts(m.group(1)) if m else None


def written_at(path: Path | str) -> str | None:
    """The file's mtime as ISO UTC, or None when it cannot be read."""
    try:
        return _iso(datetime.fromtimestamp(Path(path).stat().st_mtime, timezone.utc))
    except OSError:
        return None


def pick(stated: str | None, written: str | None) -> str | None:
    """The stated time unless it is missing or later than the write time."""
    if stated and written:
        if (_parse(stated) - _parse(written)).total_seconds() > SKEW_S:
            return written
        return stated
    return stated or written


def received_at(path: Path | str, text: str | None = None) -> str | None:
    """When the message at ``path`` was received, ISO UTC with colons.

    None only when the message states no time and its file cannot be
    read; the caller decides what to store then.
    """
    if text is None:
        try:
            text = Path(path).read_text(encoding="utf-8")
        except OSError:
            text = ""
    return pick(stated_at(path, text), written_at(path))
