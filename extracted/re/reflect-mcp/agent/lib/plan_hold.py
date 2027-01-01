# @scry.entry
# id: code.plan-held-delivery~b2a9a97a
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:plan", "plan", "topic:held-delivery", "held-delivery", "scope:substrate", "kind:code", "code"]
# summary: >
#   Held delivery of a plan unit (plan design section 6, unit P6): what a
#   unit still waits on at the moment it is sent, and the blocked followup
#   written in place of a wake. The message itself goes to the track's
#   inbox/.consumed/ and the followup carries `held_delivery: dispatch`,
#   which the lifecycle reconciler reads: the unit's deliverable has not
#   started until the followup has a `## Released` section. Also:
#   held_delivery, held unit, blocked-on-trigger at dispatch, no wake,
#   waiting_on units, waiting_on_questions.
# rationale: >
#   A track that wakes on a unit that cannot start does nothing but park
#   it; the originator chose to have code hold it (question 815).
# applies: changing how a plan unit is delivered while it waits, reading a followup written by dispatch
# seeded_questions:
#   - "What is held_delivery: dispatch in a followup?"
#   - "Why did a plan unit not wake its track?"
# @scry.entry.end
"""Held delivery of a plan unit (plan design section 6)."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from agent.lib import plan as P
from agent.lib import plan_ledger as L
from agent.lib import plan_release as R

MARK_KEY = "held_delivery"
MARK = "dispatch"


def waits(plan: P.Plan, uid: str, root: Path) -> dict | None:
    """What the unit still waits on, or None when it can start now:
    ``{units, questions, reasons}``. The conditions are the ones
    ``release_ready`` checks, so a unit held here is one it will release."""
    u = plan.unit(uid)
    events = L.read_events(plan.id, root)
    states = P.load_question_states(root) if u.blocked_by_question else None
    reasons = R.not_ready_reasons(plan, uid, root, events, states)
    if not reasons:
        return None
    units, questions = R.open_blockers(plan, uid, root, events, states)
    return {"units": units, "questions": questions, "reasons": reasons}


def write_followup(track_dir: Path, msg_path: Path, wait: dict) -> Path:
    """Write the blocked followup of a held message. ``msg_path`` is the
    copy in ``inbox/.consumed/``; the file name follows the one a wake
    gives the followup it makes from a message."""
    from agent.cli.ops import followup as fu
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    stem = msg_path.stem
    path = track_dir / "followup" / fu.BLOCKED_SUBDIR_NAME / f"{now}-{stem}.md"
    head = [f"consumed_from: {msg_path}", f"msg_id: {stem}", "status: open",
            "provenance: held-delivery", f"{MARK_KEY}: {MARK}"]
    if wait["units"]:
        head.append(f"waiting_on: [{', '.join(wait['units'])}]")
    if wait["questions"]:
        head.append(f"{fu.QUESTIONS_KEY}: "
                    f"{fu.format_questions(wait['questions'])}")
    body = msg_path.read_text(encoding="utf-8", errors="replace")
    text = (
        "---\n" + "\n".join(head) + "\n---\n\n"
        f"# Followup: {stem}\n\n"
        "> **HELD BY DISPATCH**\n"
        ">\n"
        "> `reflect plan dispatch` wrote this file because the unit could\n"
        "> not start when it was sent. No wake had read the message. It\n"
        "> moves to followup/ by itself when what it waits on is done.\n"
        "> When the unit's work is on main, close it with\n"
        f"> `reflect followup close {path.name} --landed`\n"
        "> If the unit cannot be delivered, close it with\n"
        f"> `reflect followup close {path.name} --failed \"<why>\"`\n\n"
        f"{body}\n\n"
        "## Progress\n\n(empty on creation)\n\n"
        "## Remaining\n\n(populated as items ship)\n"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.rename(path)
    return path
