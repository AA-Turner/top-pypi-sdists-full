# @scry.entry
# id: code.dashboard-core-thread-state~5b6c2ca5
# kind: code
# status: active
# weight: 0.75
# tags:
#   - "topic:dashboard-react"
#   - "dashboard-react"
#   - "topic:threads"
#   - "threads"
#   - "topic:deliverable-ledger"
#   - "deliverable-ledger"
#   - "scope:dashboard"
#   - "dashboard"
#   - "stepper"
# summary: >
#   The one function that gives a thread's state and its four step
#   markers (React migration unit TR1, design 7.11.7). derive() takes
#   what the ledger and the followup folders say about one deliverable
#   (lifecycle_status, the followups found with their folder state and
#   who a blocked one waits on, whether the holding instance has a wake
#   running, the wake entries) and returns the state (done, you,
#   working, blocked, queued, unknown) and the steps Message, Followup,
#   Wakes, Report, each with a marker (done, current, pending, warn,
#   unknown) and what its caption needs. No I/O: the Threads list, the
#   thread page and the track's tab count all call it, so they cannot
#   differ. A value the ledger cannot give is None, never 0. Unit TR3:
#   with no followup, a first message that is a note (kind btw or
#   broadcast) and is in a .consumed folder makes the thread done, and
#   the Followup step is pending with kind none_by_rule. Also: thread
#   state table, step tables, default step, reports four cases, derived
#   wake entry, not known is never none, waiting on you, read note is
#   done, none by rule, note kinds, is_read_note.
# rationale: >
#   Three places show a thread's state. One pure function is the only
#   way they stay the same, and it is what the unit tests check row by
#   row against the tables of the design.
# applies: >
#   changing when a thread is Done, Working or Blocked, changing a step
#   marker or its caption, adding a thread state, debugging a thread
#   that shows the wrong state
# seeded_questions:
#   - "How is a thread's state worked out?"
#   - "Why does a done thread show Wakes not known?"
#   - "thread step marker rules"
#   - "Which step does a thread page open on?"
# implements: ["design.reflect-dashboard-react-migration~5ce94ef1"]
# @scry.entry.end
"""A thread's state and step markers (design 7.11.7). No I/O."""
from __future__ import annotations

from typing import Any, Iterable

from agent.lib.inbox_protocol import got_followup_when_sent

STATES = ("done", "you", "working", "blocked", "queued", "unknown")
OPEN_STATES = ("you", "working", "blocked", "queued", "unknown")
STEPS = ("message", "followup", "wakes", "report")
MARKERS = ("done", "current", "pending", "warn", "unknown")

# The words the ledger and the folders use.
FOLLOWUP_OPEN, FOLLOWUP_BLOCKED, FOLLOWUP_DONE = "open", "blocked", "done"
ORIGINATOR = "originator"
def _step(marker: str, kind: str, *, at: str | None = None, count: int | None = None,
          names: list[str] | None = None) -> dict:
    return {"marker": marker, "kind": kind, "at": at, "count": count, "names": names}


def _waits_on(f: dict) -> list[str]:
    """Who a blocked followup waits on; "none" is not a name."""
    return [w for w in (f.get("waiting_on") or []) if w and w != "none"]


def _items(f: dict) -> list[dict]:
    """The open action items that block this followup."""
    return f.get("items") or []


def _on_you(f: dict) -> bool:
    """Whether a blocked followup waits on the originator now: it names
    them, and not every one of its open action items is deferred."""
    if ORIGINATOR not in _waits_on(f):
        return False
    items = _items(f)
    return not items or any(not i.get("deferred") for i in items)


def _finished_on_you(followups: list[dict]) -> bool:
    """Whether every followup still open waits only on the originator's
    answer to work that is finished. An item with no ``work`` field, and
    a followup with no item, count as stopped work."""
    live = [f for f in followups if f["state"] != FOLLOWUP_DONE]
    return bool(live) and all(
        f["state"] == FOLLOWUP_BLOCKED and _on_you(f) and set(_waits_on(f)) == {ORIGINATOR}
        and _items(f) and all(i.get("work") == "finished" for i in _items(f) if not i.get("deferred"))
        for f in live)


def thread_state(lifecycle_status: str | None, followups: list[dict], note_read: bool = False) -> str:
    """The first rule of the state table that holds. ``note_read``: the
    first message is a note and a wake has read it (unit TR3)."""
    blocked = [f for f in followups if f["state"] == FOLLOWUP_BLOCKED]
    opened = [f for f in followups if f["state"] == FOLLOWUP_OPEN]
    if followups and not blocked and not opened:
        return "done"
    if not followups and (lifecycle_status == "accepted" or note_read):
        return "done"
    if any(_on_you(f) for f in blocked):
        return "you"
    if blocked:
        return "blocked"
    if any(f.get("running") for f in opened):
        return "working"
    if opened or (not followups and lifecycle_status == "declared"):
        return "queued"
    return "unknown"


def report_paths(wakes: Iterable[dict]) -> list[str]:
    """Every report path the wake entries list, each once, in order."""
    out: list[str] = []
    for w in wakes:
        for p in w.get("reports") or ():
            if isinstance(p, str) and p and p not in out:
                out.append(p)
    return out


def reports_unknown(wakes: Iterable[dict]) -> int:
    """Entries that do not say whether a report was written: `reports`
    is null (the transcript could not be read) or the key is absent."""
    return sum(1 for w in wakes if w.get("reports") is None)


def is_read_note(kind: str | None, where: str | None) -> bool:
    """Whether a first message of this kind, found in this place
    ("inbox" or "consumed"), is a note that a wake has read. A note is a
    message that got no followup when it was sent (rule L14): `btw` is
    retired, but one consumed before has none, so it stays a read note
    and old threads do not reopen."""
    return not got_followup_when_sent(kind) and where == "consumed"


def derive(*, lifecycle_status: str | None, first_message_at: str | None, has_message: bool,
           followups: list[dict], wakes: list[dict] | None,
           first_message_kind: str | None = None,
           first_message_where: str | None = None) -> dict[str, Any]:
    """State and steps of one thread.

    ``followups``: each ``{"state": open|blocked|done, "waiting_on":
    [names], "running": bool, "closed_at": iso or None}``, and for a
    blocked one ``"items"``: its open action items, each ``{"work":
    finished|stopped|None, "deferred": bool}``.
    ``wakes``: the ledger's ``extras.wakes``, or None when the row has
    no such key.
    ``first_message_kind``: the first message's ``kind:``, or None when
    it is not known. ``first_message_where``: "inbox" or "consumed",
    the folder its file is in, or None when the file is not found.
    With no followup, a note (kind btw or broadcast) that is in a
    consumed folder makes the thread done, and the Followup step says
    that none is made for a note.
    """
    note_read = not followups and is_read_note(first_message_kind, first_message_where)
    state = thread_state(lifecycle_status, followups, note_read)
    done = state == "done"
    entries = list(wakes or [])

    # Message
    if has_message:
        message = _step("done", "sent", at=first_message_at)
    else:
        message = _step("unknown", "unknown")

    # Followup
    blocked = [f for f in followups if f["state"] == FOLLOWUP_BLOCKED]
    opened = [f for f in followups if f["state"] == FOLLOWUP_OPEN]
    finished = _finished_on_you(followups)
    if finished:
        followup = _step("done", "finished")
    elif any(_on_you(f) for f in blocked):
        followup = _step("warn", "you")
    elif blocked and all(ORIGINATOR in _waits_on(f) and set(_waits_on(f)) == {ORIGINATOR}
                         for f in blocked):
        followup = _step("warn", "deferred")
    elif blocked:
        names: list[str] = []
        for f in blocked:
            names += [w for w in _waits_on(f) if w not in names]
        followup = _step("warn", "waiting", names=names or None)
    elif opened:
        followup = _step("done", "open")
    elif followups:
        closed = [f["closed_at"] for f in followups if f.get("closed_at")]
        followup = _step("done", "closed", at=max(closed) if closed else None)
    elif note_read:
        followup = _step("pending", "none_by_rule")
    elif lifecycle_status == "declared":
        followup = _step("pending", "not_read")
    else:
        followup = _step("unknown", "not_found")

    # Wakes
    if state == "working":
        wakes_step = _step("current", "running", count=len(entries) or None)
    elif state == "queued" and any(f.get("busy") for f in opened):
        # The instance that holds the commitment is running other work.
        wakes_step = _step("pending", "busy", count=len(entries) or None)
    elif entries:
        wakes_step = _step("done", "count", count=len(entries))
    elif not done:
        wakes_step = _step("pending", "none_recorded")
    else:
        wakes_step = _step("unknown", "unknown")

    # Report
    paths = report_paths(entries)
    if finished:
        # Finished work waiting on the originator shows on its report,
        # also when no report is linked to the thread.
        report = _step("warn", "you", count=len(paths) or None)
    elif paths:
        report = _step("done", "count", count=len(paths))
    elif wakes_step["marker"] == "unknown":
        report = _step("unknown", "unknown")
    elif reports_unknown(entries):
        report = _step("unknown", "unknown")
    elif not done:
        report = _step("pending", "not_yet")
    else:
        report = _step("pending", "none_recorded")

    steps = {"message": message, "followup": followup, "wakes": wakes_step, "report": report}
    return {"state": state, "steps": steps, "default_step": default_step(steps)}


def default_step(steps: dict[str, dict]) -> str:
    """The last step whose marker is done, current or warn; Message when none is."""
    for name in reversed(STEPS):
        if steps[name]["marker"] in ("done", "current", "warn"):
            return name
    return "message"
