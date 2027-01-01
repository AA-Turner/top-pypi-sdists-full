# <!-- @scry.entry
# id: code.planner-reply-thread-rule~69b2b273
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:planning-pass", "planning-pass", "topic:threads", "threads", "scope:reflect-worker"]
# summary: >
#   Rule L31 (question 1035, answer lp): a message with a reply mark
#   (in_reply_to) goes on the thread of the message it answers, decided by
#   code, not the model. The answered message's deliverable is looked up on
#   the receiving track; if the answered message is not linked there, its
#   own reply mark is followed, up to five steps. The planning pass and the
#   take-time stub hook both use it. Also: replied_thread, link_to_thread,
#   attach_reply, reply chain, reply-sticky thread, same thread as the
#   message answered, lesson_phrases still come from the model.
# rationale: >
#   The planner model chose a thread from the ten most recently updated
#   ones, and 7 of 50 reply-marked messages landed on a different thread
#   from the message they answered.
# applies: >
#   changing which thread a reply joins, debugging a reply that opened its
#   own thread, changing how an attached message is counted
# seeded_questions:
#   - "Which thread does a message with in_reply_to go on?"
#   - "Why did a reply attach to this deliverable without the model choosing it?"
#   - "L31 replied_thread"
# @scry.entry.end -->
"""L31: a reply joins the thread of the message it answers."""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent.lib import message_index
from agent.runtime.benchmark.bmk2_lifecycle import apply_correction, record_inbox_linkage
from agent.runtime.benchmark.bmk2_reconcile import notice
from agent.runtime.benchmark.records import Records
from agent.runtime.holders import first_frontmatter

# How far back a chain of replies is followed.
_MAX_STEPS = 5
_ABSENT = frozenset({"", "null", "none", "~", "false"})


def _value(fm: dict[str, str], key: str) -> str:
    return str(fm.get(key, "") or "").strip().strip("'\"").strip()


def _tracks_dir(msg_path: str) -> Path | None:
    """The ``tracks`` folder a message file sits under."""
    parts = Path(msg_path).parts
    if "tracks" not in parts[:-2]:
        return None
    return Path(*parts[: parts.index("tracks") + 1])


def _find(tracks_dir: Path, track: str, msg_id: str) -> tuple[str, Path] | None:
    """(holding track, file) of a message: this track's folders first."""
    path = message_index.find_in_track(tracks_dir, track, msg_id)
    if path:
        return track, path
    hit = message_index.find(tracks_dir, msg_id)
    if not hit:
        return None
    path = message_index.find_in_track(tracks_dir, hit[0], msg_id)
    return (hit[0], path) if path else None


def _thread_of(key: tuple[str, str], db_path: Path, owning_track: str) -> str | None:
    """The track's deliverable that links the message (track, file name),
    the latest linked when several do."""
    def linked_at(extras: dict) -> str:
        stamps = []
        for msg in extras.get("inbox_messages") or []:
            if not isinstance(msg, dict):
                continue
            parts = Path(str(msg.get("msg_path") or "")).parts
            if "tracks" not in parts[:-2]:
                continue
            if (parts[parts.index("tracks") + 1], parts[-1]) == key:
                stamps.append(str(msg.get("linked_at") or "0"))
        return max(stamps, default="")

    def holds(extras: dict) -> bool:
        return extras.get("owning_track") == owning_track and bool(linked_at(extras))

    rows = Records.for_db(db_path).deliverables(where=holds)
    if not rows:
        return None
    return max(rows, key=lambda r: linked_at(r.get("extras") or {}))["id"]


def replied_thread(text: str, msg_path: str, db_path: Path, owning_track: str) -> str | None:
    """The deliverable a reply-marked message belongs on, or None when the
    message has no reply mark or nothing on this track holds what it
    answers. Never raises: the model then decides, as before."""
    try:
        msg_id = _value(first_frontmatter(text), "in_reply_to")
        tracks_dir = _tracks_dir(msg_path)
        if msg_id.lower() in _ABSENT or tracks_dir is None or not db_path.exists():
            return None
        seen: set[str] = set()
        while msg_id.lower() not in _ABSENT and msg_id not in seen and len(seen) < _MAX_STEPS:
            seen.add(msg_id)
            found = _find(tracks_dir, owning_track, msg_id)
            if not found:
                return None
            track, path = found
            doc_id = _thread_of((track, path.name), db_path, owning_track)
            if doc_id:
                return doc_id
            older = path.read_text(encoding="utf-8", errors="replace")
            msg_id = _value(first_frontmatter(older), "in_reply_to")
    except Exception as exc:  # noqa: BLE001 - the model still decides
        print(f"[reply-thread] {msg_path}: {type(exc).__name__}: {exc}", file=sys.stderr)
    return None


def link_to_thread(
    extras: dict[str, Any], text: str, msg_path: str, linked_at: str, msg_at: str,
) -> dict[str, Any]:
    """The deliverable's extras with this later message linked.

    L21: a notice (a peer's report, a broadcast) asks for no change to the
    work, so it is a continuation and no counter or state moves. Any other
    message is a correction.
    """
    fm = first_frontmatter(text)
    if notice(_value(fm, "from"), _value(fm, "kind").lower()):
        return record_inbox_linkage(
            extras=extras, msg_path=msg_path, linked_at=linked_at, msg_at=msg_at,
            is_correction=False, relation="continuation", relation_by="kind")
    return record_inbox_linkage(
        extras=apply_correction(extras), msg_path=msg_path, linked_at=linked_at,
        msg_at=msg_at, is_correction=True)


def attach_reply(
    text: str, msg_path: str, msg_at: str, db_path: Path, owning_track: str,
    *, tracks_root: Path,
) -> str | None:
    """The take-time form: link a reply to the thread of the message it
    answers and write it. None when there is no such thread."""
    doc_id = replied_thread(text, msg_path, db_path, owning_track)
    if not doc_id:
        return None
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        records = Records.at(tracks_root)
        with records.write() as w:
            current = records.extras(doc_id)
            if current is None:
                return None
            updated = link_to_thread(current, text, msg_path, now, msg_at)
            link = updated["inbox_messages"][-1]
            w.update(doc_id, updated,
                     "correction" if link.get("is_correction") else "link",
                     "thread-stub")
    except Exception as exc:  # noqa: BLE001 - the message still gets a thread
        print(f"[reply-thread] {msg_path}: {type(exc).__name__}: {exc}", file=sys.stderr)
        return None
    return doc_id
