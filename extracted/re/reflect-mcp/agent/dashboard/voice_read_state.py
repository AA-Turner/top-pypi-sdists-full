# @scry.entry
# id: code.voice-ask-read-state~e1768c74
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:voice", "voice", "topic:voice-asks", "voice-asks",
#        "topic:read-state", "read-state", "unread", "scope:dashboard",
#        "dashboard", "blue-dot"]
# summary: >
#   The read state of a voice ask (originator voice call, 2026-12-20):
#   working while any part of it runs, unread when a result or a track
#   update is newer than what has been read, read otherwise. A result is
#   read when the Overseer finished speaking it on a call (an interrupted
#   or dropped read-out does not count) or when the originator opened the
#   ask on screen, or, with no call up, when the page drew the result in
#   full while visible. The state lives on the ask's own record as
#   read_through (the time of the newest result covered), read_at and
#   read_via, so it is saved with the job store and survives a restart. An
#   addendum's result and a track update carry a newer time and turn the
#   ask back to unread. Asks that finished before this was built count as
#   read (a cutoff file written on first use). The Overseer reads the
#   state in list_reflect_asks. Also: unread dot, blue dot, ask read
#   state, read_through, read_via, spoken, opened, shown, mark read,
#   latest result, legacy cutoff, working unread read, do not repeat
#   results already discussed.
# rationale: >
#   The Asks list showed only a spinner or a check, so the originator
#   could not tell which results they had not heard, and the Overseer
#   could not tell which results it had already given. A time-based mark
#   on the ask keeps the rule one comparison: a result is unread when it
#   is newer than the last read.
# applies: >
#   changing when an ask counts as read, adding a new kind of result to
#   an ask, showing or reading the read state, debugging a blue dot that
#   will not clear or will not come back
# seeded_questions:
#   - "When does a voice ask count as read?"
#   - "Where is the read state of a voice ask stored?"
#   - "Why is an ask unread again after an addendum?"
#   - "voice ask unread blue dot rule"
#   - "read_through read_via ask record"
# @scry.entry.end
"""Read state of a voice ask: working, unread or read (see the marker)."""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Iterable, Optional

from agent.lib.root import resolve_project_root

# A job whose result can be read: it ended, and not by being cancelled.
TERMINAL = ("done", "error", "timeout", "turn_limit")
ENDED = TERMINAL + ("cancelled",)

# How a result was read.
VIA_SPOKEN = "spoken"   # the Overseer finished speaking it on a call
VIA_OPENED = "opened"   # the originator opened the ask on screen
VIA_SHOWN = "shown"     # typed chat, no call: drawn in full, page visible
VIAS = (VIA_SPOKEN, VIA_OPENED, VIA_SHOWN)

WORKING, UNREAD, READ = "working", "unread", "read"

CUTOFF_NAME = "voice-read-state-since.txt"


def _iso_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def cutoff_file() -> Path:
    """The file holding the time this feature first ran. REFLECT_VOICE_
    READ_CUTOFF overrides the time itself (tests)."""
    return (resolve_project_root() / "agent" / "runtime" / "state"
            / CUTOFF_NAME)


def legacy_cutoff() -> str:
    """Results at or before this time count as read: the asks that
    finished before the read state existed would otherwise all show a
    blue dot. Written on first use and then kept."""
    override = os.environ.get("REFLECT_VOICE_READ_CUTOFF")
    if override is not None:
        return override
    path = cutoff_file()
    try:
        text = path.read_text().strip()
        if text:
            return text
    except OSError:
        pass
    now = _iso_now()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(now + "\n")
    except OSError:
        pass
    return now


def result_time(job: dict) -> str:
    """When a job's result landed: its finished_at, or "" when it has no
    result to read (still running, or cancelled)."""
    if job.get("status") in TERMINAL:
        return job.get("finished_at") or job.get("started_at") or ""
    return ""


def latest_result_at(root: dict, addenda: Iterable[dict],
                     updates: Iterable[dict]) -> str:
    """The time of the newest thing on an ask the originator can read:
    the ask's result, an addendum's result, or a track update. "" when
    there is none."""
    times = [result_time(root)]
    times += [result_time(a) for a in addenda]
    times += [u.get("at") or "" for u in updates]
    return max(times)


def state_of(root: dict, addenda: Iterable[dict], updates: Iterable[dict],
             cutoff: Optional[str] = None) -> dict:
    """The read state of one ask as {state, latest_at, read_through,
    read_at, read_via}. ``root`` is the ask's record, ``addenda`` the
    records of its addenda, ``updates`` its track updates.

    working: the ask or one of its addenda is running.
    unread:  a result or track update is newer than what was read.
    read:    everything readable has been read, or there is nothing to
             read (a cancelled ask).
    """
    addenda = list(addenda)
    cut = legacy_cutoff() if cutoff is None else cutoff
    latest = latest_result_at(root, addenda, updates)
    through = root.get("read_through") or ""
    out = {"latest_at": latest, "read_through": through,
           "read_at": root.get("read_at"), "read_via": root.get("read_via")}
    if any(j.get("status") == "running" for j in [root] + addenda):
        out["state"] = WORKING
    elif latest and latest > max(through, cut):
        out["state"] = UNREAD
    else:
        out["state"] = READ
    return out


def mark_read(root: dict, covered_at: str, via: str,
              now: Optional[str] = None) -> bool:
    """Record on the ask ``root`` that everything up to ``covered_at``
    was read, in the way ``via``. Never moves the mark back. Returns True
    when the record changed."""
    if via not in VIAS or not covered_at:
        return False
    before = root.get("read_through") or ""
    if covered_at <= before:
        return False
    root["read_through"] = covered_at
    root["read_at"] = now or _iso_now()
    root["read_via"] = via
    return True
