# @scry.entry
# id: code.action-request-waiters~2f082a87
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:cli", "cli", "topic:action-items", "action-items",
#        "topic:question-registry", "question-registry", "waiters",
#        "shared-acts"]
# summary: >
#   Waiters recorded outside `action-item create` (action-items plan unit
#   U4): a hand `followup block --question N` records one on the open
#   request, the migrate backfill records one for each followup blocked
#   before that, and a successful dashboard restart closes the open
#   dashboard-restart request as done. Also: record_block, backfill,
#   act_done, open_act, by_hand, Nothing waits on these, followup blocked
#   on an answered question is released.
# rationale: >
#   A followup blocked by hand had no waiter, so its question showed
#   under "Nothing waits on these" and could not be traced to its thread.
# applies: >
#   changing what blocking a followup on a question records, backfilling
#   waiters, what a dashboard restart closes
# seeded_questions:
#   - "Does followup block --question record a waiter?"
#   - "How are waiters backfilled for blocked followups?"
#   - "What closes the dashboard restart request?"
# depends_on:
#   - "code.question-requests~f982dc20"
#   - "code.shared-acts~4e3686dd"
# implements:
#   - "design.action-items-into-question-registry~9a50d987#6,7"
# @scry.entry.end
"""Waiters for followups blocked by hand, and closing a shared act."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from agent.cli.ops import action_requests as reg
from agent.cli.ops import followup as fu
from agent.cli.ops.action_request_file import _release_if_closed, ask_id_of
from agent.cli.ops.followup import link_header
from agent.lib import question_requests as REQ


def _live(doc: dict, ref: str, instance: Optional[int]) -> Optional[dict]:
    return next((w for w in REQ.active_waiters(doc) if w["followup"] == ref
                 and (w.get("instance") or 0) == (instance or 0)), None)


def record_block(track: str, instance: Optional[int], path: Path, numbers: list[int], *,
                 work: Optional[str], criteria: str, tracks_dir: Path) -> list[str]:
    """Record the followup at ``path`` as a waiter on each of ``numbers``
    that the registry holds open. A number that is already closed releases
    the followup with what it holds. Returns warnings; never raises, so a
    registry fault does not undo the block."""
    ref = f"fu:{track}/{path.name}"
    said: list[str] = []
    try:
        root = reg.root_of(tracks_dir)
        ask_id = ask_id_of(path.read_text(errors="replace"))
    except Exception as exc:  # noqa: BLE001
        return [f"no waiter was recorded: {exc}"]
    for n in numbers:
        try:
            doc = reg.doc_of(root, n)
            if doc is None:
                continue
            if doc["state"] == "open":
                prior = _live(doc, ref, instance) or {}
                if prior and not work and not criteria:
                    continue
                REQ.add_waiter(n, {
                    "followup": ref, "instance": instance,
                    "work": work or prior.get("work"),
                    "criteria": criteria or prior.get("criteria"),
                    "ask_id": ask_id, "by_hand": bool(prior.get("by_hand")) or not prior},
                    root=root)
            said += _release_if_closed([{"n": n}], root, tracks_dir)
        except Exception as exc:  # noqa: BLE001
            said.append(f"no waiter was recorded on question {n}: {exc}")
    return said


def backfill(tracks_dir: Path, root: Path, *, dry_run: bool = False) -> list[dict]:
    """One waiter for each blocked followup on each open number it waits on
    that has none for it. Sends nothing and edits no followup."""
    docs = reg.docs(root)
    added = []
    for track, instance, folder in fu._blocked_holders(tracks_dir):
        for path in fu._list_md(folder):
            try:
                text = path.read_text(errors="replace")
                numbers = fu.question_numbers(link_header(text).get(fu.QUESTIONS_KEY))
            except OSError:
                continue
            ref = f"fu:{track}/{path.name}"
            for n in numbers:
                doc = docs.get(n)
                if doc is None or doc["state"] != "open" or _live(doc, ref, instance):
                    continue
                if not dry_run:
                    REQ.add_waiter(n, {"followup": ref, "instance": instance,
                                       "ask_id": ask_id_of(text), "by_hand": True}, root=root)
                added.append({"question": n, "followup": ref, "instance": instance})
    return added


def open_act(root: Path, act: str) -> Optional[int]:
    """The number of the open request of the shared act ``act``."""
    return next((n for n, d in sorted(reg.docs(root).items())
                 if d["state"] == "open" and d.get("act") == act), None)


def act_done(root: Path, act: str, evidence: str) -> Optional[int]:
    """Record the open request of ``act`` as done and release its waiters.
    None when no request is open."""
    n = open_act(root, act)
    if n is not None:
        REQ.done(n, evidence, root=root)
    return n
