# <!-- @scry.entry
# id: code.runtime-sent-log~98340f72
# kind: code
# status: active
# weight: 0.75
# tags:
#   - "scope:runtime"
#   - "runtime"
#   - "topic:instances"
#   - "instances"
#   - "topic:routing"
#   - "routing"
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:sent-log"
#   - "sent-log"
#   - "reply-to-sent"
#   - "in_reply_to"
# summary: >
#   The sent log: one JSONL line for each message a wake sends with
#   track send, kept in the sending track's .instances/.sent-log.jsonl.
#   record_send appends the line (only inside a wake, and only when the
#   sender is the wake's own track); find_sender_instance reads the
#   whole file and returns the instance that sent a given message, by
#   frontmatter id or by file stem. Dispatcher routing rule 2 reads it
#   after the routing log, so a reply to a readback, request or report
#   reaches the instance that sent it (reason reply-to-sent). Also:
#   .sent-log.jsonl, sent_log_path, strip_md, reply routed to idle
#   instance, reply-sticky, REFLECT_INSTANCE, REFLECT_WAKE_ID,
#   send_to_track, _pick_instance.
# rationale: >
#   The routing log holds only mail routed into a track, so a reply to
#   a message an instance sent was routed as new mail to any idle
#   instance (design.synthetic-track-instances~e05399ab, "Rule 2 in
#   full", amended 2026-12-17). A file of its own keeps the routing
#   log's readers and its single writer unchanged.
# applies: >
#   changing dispatcher routing rule 2, changing send_to_track, debugging
#   a reply that reached the wrong instance, reading .sent-log.jsonl,
#   adding a writer of inbox files
# seeded_questions:
#   - "Why did a reply go to an idle instance instead of the sender?"
#   - "Where is the record of messages a track sent?"
#   - "sent log reply-to-sent routing"
#   - "Which sends append a line to .sent-log.jsonl?"
#   - "sent-log.jsonl format"
# implements:
#   - "design.synthetic-track-instances~e05399ab"
# @scry.entry.end -->
"""The sent log: which instance of a track sent which message.

Written by ``send_to_track`` (agent/cli/ops/track.py) and read by
routing rule 2 in agent/runtime/dispatch.py. Contract:
design.synthetic-track-instances~e05399ab, section Q2, "Rule 2 in
full: a reply to a message the track sent".

Line shape::

    {"at":"2026-12-17T08:20:03Z","id":"<uuid>","msg_id":"<file stem>",
     "instance":5,"to":"architect","kind":"readback","in_reply_to":"<id>"}

``in_reply_to`` is present only when the sent message carried one.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

SENT_LOG_NAME = ".sent-log.jsonl"


def sent_log_path(track_dir: Path) -> Path:
    """The sent log of the track whose directory is ``track_dir``."""
    return track_dir / ".instances" / SENT_LOG_NAME


def strip_md(ref: str) -> str:
    """``ref`` without a trailing ``.md``.

    The originator's email replies carry the request's file name in
    ``in_reply_to``; both logs hold the file stem.
    """
    ref = str(ref).strip()
    return ref[:-3] if ref.endswith(".md") else ref


def wake_sender_instance(sender: str) -> int | None:
    """The sending instance when this process is a wake of ``sender``.

    None when the send is made outside a wake (no ``REFLECT_WAKE_ID``),
    or by a sender that is not the wake's own track (``originator``,
    ``interrupt``, another track's name). ``REFLECT_INSTANCE`` names an
    instance of ``REFLECT_TRACK`` only, so it says nothing about any
    other sender.
    """
    if not os.environ.get("REFLECT_WAKE_ID", "").strip():
        return None
    wake_track = os.environ.get("REFLECT_TRACK", "").strip()
    if not wake_track or sender != wake_track:
        return None
    try:
        n = int(os.environ.get("REFLECT_INSTANCE", "0") or "0")
    except ValueError:
        return None
    return n if n >= 0 else None


def record_send(
    tracks_dir: Path,
    *,
    sender: str,
    to: str,
    kind: str,
    msg_uuid: str,
    msg_stem: str,
    in_reply_to: str | None = None,
) -> bool:
    """Append one line for a message just sent. True when a line was written.

    Writes nothing outside a wake (see ``wake_sender_instance``) or when
    the sending track has no directory under ``tracks_dir``. Never
    raises: the message is already in the recipient's inbox, and this
    log only helps route the reply.
    """
    try:
        instance = wake_sender_instance(sender)
        if instance is None:
            return False
        sender_dir = Path(tracks_dir) / sender
        if not sender_dir.is_dir():
            return False
        entry: dict = {
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "id": str(msg_uuid),
            "msg_id": str(msg_stem),
            "instance": instance,
            "to": str(to),
            "kind": str(kind),
        }
        if in_reply_to:
            entry["in_reply_to"] = str(in_reply_to)
        line = (json.dumps(entry, separators=(",", ":")) + "\n").encode("utf-8")
        path = sent_log_path(sender_dir)
        path.parent.mkdir(parents=True, exist_ok=True)
        # One write of one whole line on an O_APPEND descriptor: two
        # instances sending in the same second each leave a whole line.
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, line)
        finally:
            os.close(fd)
        return True
    except Exception:
        return False


def find_sender_instance(sent_log: Path, ref: str) -> int | None:
    """Instance that sent the message ``ref`` names, or None.

    ``ref`` matches a line's ``id`` (frontmatter UUID v4) or its
    ``msg_id`` (file stem). The whole file is read, because the
    originator can answer a request days after it was sent. A line that
    does not parse is skipped. Several matches: the last line decides.
    """
    ref = strip_md(ref)
    if not ref or not sent_log.is_file():
        return None
    try:
        lines = sent_log.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    for line in reversed(lines):
        try:
            entry = json.loads(line)
            if not isinstance(entry, dict):
                continue
            if ref in (entry.get("msg_id"), entry.get("id")):
                n = int(entry["instance"])
                if n >= 0:
                    return n
        except (json.JSONDecodeError, KeyError, ValueError, TypeError):
            continue
    return None
