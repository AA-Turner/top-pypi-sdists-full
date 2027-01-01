# @scry.bind impl.bmk9-pp~00000001 spec.benchmark-planning-pass~47f7c8b0#FR1
# @scry.bind impl.bmk9-pp~00000002 spec.benchmark-planning-pass~47f7c8b0#FR2
# @scry.bind impl.bmk9-pp~00000003 spec.benchmark-planning-pass~47f7c8b0#FR3
# @scry.bind impl.bmk9-pp~00000004 spec.benchmark-planning-pass~47f7c8b0#FR4
# @scry.bind impl.bmk9-pp~00000005 spec.benchmark-planning-pass~47f7c8b0#FR5
# @scry.bind impl.bmk9-pp~00000006 spec.benchmark-planning-pass~47f7c8b0#FR6
# @scry.bind impl.bmk9-pp~00000007 spec.benchmark-planning-pass~47f7c8b0#FR7
# @scry.bind impl.bmk9-pp~00000008 spec.benchmark-planning-pass~47f7c8b0#FR8
# @scry.bind impl.bmk9-pp~00000009 spec.benchmark-planning-pass~47f7c8b0#FR9
# <!-- @scry.entry
# id: code.bmk9-planning-pass~fca7aeaa
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:planning-pass"
#   - "planning-pass"
#   - "topic:dispatcher"
#   - "dispatcher"
#   - "S-BMK9"
# summary: >
#   S-BMK9 planning pass implementation. Synchronous pre-wake dispatcher
#   step that converts unlinked inbox items into declared deliverables with
#   pre-committed estimates, task decompositions, and inbox linkage, then
#   produces the worker wake briefing. Injectable model_fn for testing.
#   Implements spec.benchmark-planning-pass~47f7c8b0 FR1–FR9.
#   Also: S-BMK9, planning pass, pre-wake dispatcher, unlinked item
#   detection, open vs attach judgment, task decomposition, acceptance
#   check, estimation, planning_cost_usd, worker briefing, no-anchoring
#   directive, inbox linkage, run_planning_pass, is_item_linked,
#   assemble_briefing, write_deliverable_to_disk, write_briefing_to_state,
#   "attach candidates not loaded" (the stderr line in the dispatch logs
#   when the candidate query fails, rule L28). A new request with no reply
#   mark gets no attach candidates (rule L30, own_thread.py). A reply
#   goes on the thread of the message it answers, by code (rule L31,
#   reply_thread.py). A decision marked no_option_chosen (a free-text
#   answer that picked no option) is not planned: no deliverable, stub,
#   link or model call. q1034 fh:
#   write_thread_stub / stub_at_consume open a titled thread at take
#   time (extras.thread_stub), open_thread_stubs lists them, and the
#   pass completes a batch (completed_stubs, stubs_remaining) with
#   tasks and estimates; the holder's signal file is thread-stubs.pending.
# rationale: >
#   Without this module the planning pass has no implementation. The key
#   design constraint: injectable model_fn so conformance tests run without
#   real API calls. The dispatcher calls run_planning_pass(); tests mock it.
# applies: >
#   implementing planning pass in the dispatcher, testing planning pass
#   logic, writing deliverable records from inbox items, assembling worker
#   briefings with no-anchoring directive, verifying estimation fields
# seeded_questions:
#   - "How does the planning pass detect unlinked inbox items?"
#   - "run_planning_pass inbox items deliverables tasks"
#   - "S-BMK9 implementation planning pass dispatcher"
#   - "No-anchoring directive worker briefing"
#   - "is_item_linked scry deliverable inbox_messages"
#   - "attach candidates not loaded planning pass log line"
#   - "Why does a consumed message get a thread with no tasks?"
#   - "Why did a question typed as an answer declare a build deliverable?"
#   - "no_option_chosen decision not planned"
#   - "thread stub at consume q1034 thread-stubs.pending"
# @scry.entry.end -->
"""S-BMK9 — Planning pass: pre-wake dispatcher step.

Implements spec.benchmark-planning-pass~47f7c8b0, all functional
requirements FR1–FR9.

The planning pass converts unlinked inbox items into declared
deliverables + tasks before the worker wake fires.  All model calls
go through the injectable `model_fn` parameter so conformance tests
run without a real API key.

Exports:
    InboxItemRef         — reference to an inbox message file
    TaskPlan             — model's proposed task (before ID assignment)
    PlanningJudgment     — open-vs-attach decision for one item (FR2)
    PlannedTask          — fully-specified task with extras dict
    PlannedDeliverable   — fully-specified deliverable with extras dict
    PlanningPassOutput   — full output of one planning pass run
    is_item_linked       — FR1: check if item is linked to a deliverable
    run_planning_pass    — FR1–FR9 main entry point
    assemble_briefing    — FR8+FR9: assemble worker wake briefing
    write_deliverable_to_disk  — write @scry.entry file for deliverable
    write_task_to_disk         — write @scry.entry file for task
    write_briefing_to_state    — write planning briefing to state file
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import textwrap
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from agent.lib.inbox_protocol import NO_OPTION_FIELD, gets_followup
from agent.lib.untrusted import strip_blocks
from agent.runtime.benchmark.bmk2_lifecycle import (
    ROLE_PLANNING_PASS,
    open_deliverable,
    open_task,
    record_inbox_linkage,
)
from agent.runtime.benchmark.bmk2_reconcile import (
    ORIGINATOR_SENDERS,
    run,
)
from agent.runtime.benchmark.own_thread import opens_own_thread
from agent.runtime.benchmark.reply_thread import (
    attach_reply,
    link_to_thread,
    replied_thread,
)
from agent.runtime.benchmark.records import Records
from agent.runtime.benchmark.bmk8_estimation import (
    compute_eta,
    enough_analogs,
    query_analogs,
)
from agent.runtime.holders import first_frontmatter

# ---------------------------------------------------------------------------
# FR9 — No-anchoring directive (verbatim; must appear in every briefing)
# ---------------------------------------------------------------------------

NO_ANCHORING_DIRECTIVE = (
    "An estimate is a forecast made by the planner, not a budget.\n"
    "Do the work to its acceptance check. Do not cut scope, stop\n"
    "early, or stretch work to match an estimate. Treat the estimate\n"
    "as a prediction about the work, not an instruction to fit within\n"
    "it."
)

# Injectable model call type: (prompt: str) → (json_text: str, cost_usd: float)
ModelFn = Callable[[str], tuple[str, float]]


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass
class InboxItemRef:
    """FR7: reference to one inbox message file."""

    path: str    # absolute or repo-relative path to the inbox .md file
    msg_at: str  # ISO 8601 timestamp from frontmatter 'at' field
    text: str    # file text without its untrusted-data blocks

    def __post_init__(self) -> None:
        # The planner does not see the wake prompt that says a block is
        # data, so it gets the message without them.
        self.text = strip_blocks(self.text or "")


@dataclass
class TaskPlan:
    """FR3: model's proposed task (before ID assignment)."""

    summary: str
    category: str         # S-BMK3 value
    acceptance_check: str


@dataclass
class PlanningJudgment:
    """FR2: open-vs-attach decision for one inbox item."""

    action: str           # "open_new" | "attach_open" | "attach_closed"

    # For action == "open_new":
    summary: str = ""
    category: str = ""
    acceptance_check: str = ""
    task_plans: list[TaskPlan] = field(default_factory=list)

    # For action == "attach_open" or "attach_closed":
    attach_to_id: str | None = None

    model_cost_usd: float = 0.0  # cost of THIS model call

    # 3-5 lesson search phrases for the wake briefing (request 603d7fb9).
    lesson_phrases: list[str] = field(default_factory=list)


@dataclass
class PlannedTask:
    """FR3+FR5: fully-specified task with complete extras dict."""

    scry_id: str
    deliverable_id: str
    extras: dict[str, Any]
    summary: str = ""          # document-level (not in extras)
    acceptance_check: str = "" # document-level (not in extras)


@dataclass
class PlannedDeliverable:
    """FR2+FR5: a new deliverable, fully specified for disk writing."""

    scry_id: str
    summary: str
    extras: dict[str, Any]       # complete extras including estimate_* fields
    tasks: list[PlannedTask]
    inbox_item_path: str         # the inbox message that triggered this
    acceptance_check: str = ""   # document-level (not in extras)
    # q1034 fh: for a completed stub, the model cost this pass added to
    # its planning_cost_usd (the writer adds it to the row's current
    # value, not to the snapshot's).
    cost_delta: float = 0.0


@dataclass
class AttachedDeliverable:
    """FR2+FR9: an existing deliverable updated by an attach."""

    deliverable_id: str
    updated_extras: dict[str, Any]  # extras with the new link(s)
    # Planner cost added by this pass's attach judgments. The writer
    # (dispatch._update_attached_records) re-reads the row inside its
    # transaction and adds this delta, rather than writing
    # updated_extras over fields another writer changed (L9).
    planning_cost_delta: float = 0.0


@dataclass
class PlanningPassOutput:
    """Full output of one planning pass run."""

    was_skipped: bool = False         # INV-BMK9-SKIP-ON-NO-UNLINKED
    new_deliverables: list[PlannedDeliverable] = field(default_factory=list)
    attached_deliverables: list[AttachedDeliverable] = field(default_factory=list)
    all_new_tasks: list[PlannedTask] = field(default_factory=list)
    total_planning_cost_usd: float = 0.0
    briefing: str = ""
    # (inbox item path, error) for items that could not be planned on
    # this pass. They stay unlinked and are retried on the next pass.
    failed_items: list[tuple[str, str]] = field(default_factory=list)
    # {inbox message stem: lesson search phrases} for every judged item;
    # the dispatcher stores them for the wake's lesson retrieval.
    lesson_phrases: dict[str, list[str]] = field(default_factory=dict)
    # Unlinked plan directives (frontmatter plan: and unit:) that code
    # adopts, with no model call. The pass writes nothing, so the
    # dispatcher adopts them where it writes the pass's other records
    # (agent.runtime.benchmark.plan_adopt; plan design 4.4).
    plan_items: list[InboxItemRef] = field(default_factory=list)
    # q1034 fh: thread stubs this pass completed (tasks + estimates
    # added, thread_stub cleared). The dispatcher updates these rows;
    # it does not insert them. Their tasks are in all_new_tasks.
    completed_stubs: list[PlannedDeliverable] = field(default_factory=list)
    # Open thread stubs of the track left after this pass (batch cap or
    # failures). Zero lets the dispatcher remove the holder's signal.
    stubs_remaining: int = 0


class PlanningAllFailed(RuntimeError):
    """Every model call of one planning pass failed.

    ``plan_items`` holds the pass's plan directives (the same list a
    pass that returns puts in ``PlanningPassOutput.plan_items``). They
    need no model, so the dispatcher adopts them by code before it
    records the failure.
    """

    def __init__(self, message: str, plan_items: list | None = None):
        super().__init__(message)
        self.plan_items: list = list(plan_items or [])


# ---------------------------------------------------------------------------
# FR1 — Unlinked-item detection
# ---------------------------------------------------------------------------


def is_item_linked(item_path: str, db_path: Path) -> bool:
    """FR1: Return True if the inbox item at item_path is linked to a
    deliverable record.

    A linkage exists when any deliverable's extras.inbox_messages list
    contains an entry whose 'msg_path' equals item_path.

    Args:
        item_path: Path to the inbox message file (must match exactly
                   what was stored in inbox_messages when linked).
        db_path:   Path to the scry project.db, which says whose ledgers
                   are read.

    Returns:
        True if linked, False if not linked or the records cannot be read.
    """
    if not db_path.exists():
        return False

    key = _message_key(item_path)

    def names_item(extras: dict) -> bool:
        for msg in extras.get("inbox_messages") or []:
            if not isinstance(msg, dict):
                continue
            if msg.get("msg_path") == item_path:
                return True
            if key and _message_key(str(msg.get("msg_path") or "")) == key:
                return True
        return False

    try:
        return bool(Records.for_db(db_path).deliverables(where=names_item))
    except OSError:
        return False


def _message_key(path: str) -> tuple[str, str] | None:
    """(track, file name) of a path under tracks/, else None. A message
    recovered to another instance's inbox keeps both."""
    parts = Path(path).parts
    if "tracks" not in parts[:-2]:
        return None
    return parts[parts.index("tracks") + 1], parts[-1]


# ---------------------------------------------------------------------------
# q1034 fh — a titled thread at take time
# ---------------------------------------------------------------------------

# The holder's state file that says "this track has thread stubs to
# complete". The dispatcher's job check stats this one file instead of
# reading ledgers for every holder on every tick.
STUB_SIGNAL_NAME = "thread-stubs.pending"
# Stubs completed per pass, so one tick's model time stays bounded.
_STUB_BATCH = 3


def _stub_subject(text: str, fallback: str) -> str:
    """The thread's title: the message subject, else its first heading,
    else the file stem."""
    subject = _frontmatter_value(first_frontmatter(text or ""), "subject")
    if subject:
        return subject
    for line in (text or "").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def _declares_plan_unit(text: str) -> bool:
    """A plan directive (frontmatter plan: and unit:) is adopted by code
    (plan_adopt); a stub for it would open a second thread for the same
    message."""
    fm = first_frontmatter(text or "")

    def clean(key: str) -> str:
        return str(fm.get(key, "") or "").strip().strip("'\"").strip()

    return bool(clean("plan") and clean("unit"))


# A take is never blocked for long by another writer of records.
_STUB_LOCK_WAIT_S = 4.0


def write_thread_stub(
    item: InboxItemRef,
    db_path: Path,
    owning_track: str,
    *,
    tracks_root: Path | None = None,
) -> str | None:
    """q1034 fh: the thread a message gets when its wake takes it and
    the planning pass has opened none.

    A deliverable titled by the message subject, linked to the message,
    with no tasks and no estimates; ``extras.thread_stub`` marks it for
    the planning pass to complete later. Returns its id, or None when
    the message is not planned (a readback, a kind with no followup, a
    plan directive), already linked, or the write failed. Never raises:
    a take is never blocked by this.
    """
    from agent.runtime.benchmark.record_ledger import tracks_root_for

    try:
        if _is_not_planned(item) or _declares_plan_unit(item.text or ""):
            return None
        if not db_path.exists() or is_item_linked(item.path, db_path):
            return None
        # L31: a reply joins the thread of the message it answers, so
        # it gets no thread of its own (no stub, nothing to complete).
        if attach_reply(
            item.text or "", item.path, item.msg_at, db_path, owning_track,
            tracks_root=tracks_root or tracks_root_for(db_path),
        ):
            return None
        subject = _stub_subject(item.text or "", Path(item.path).stem)
        now = _now_iso()
        extras: dict[str, Any] = {
            # Provisional: the pass that completes the stub sets the
            # model's category before any estimate is made.
            "category": "investigation",
            "owning_track": owning_track,
            "verified_done": False,
            "reopen_count": 0,
            "rework_count": 0,
            "planning_cost_usd": 0.0,
            "inbox_messages": [],
            "thread_stub": True,
        }
        extras = open_deliverable(ROLE_PLANNING_PASS, extras)
        extras = record_inbox_linkage(
            extras=extras,
            msg_path=item.path,
            linked_at=now,
            msg_at=item.msg_at,
            is_correction=False,
        )
        doc_id = _make_scry_id("deliverable", subject, salt=item.path)
        row = {
            "id": doc_id, "kind": "deliverable", "summary": subject,
            "status": "active", "weight": 0.7, "extras": extras,
            "created_at": now, "updated_at": now,
        }
        ledger_root = tracks_root or tracks_root_for(db_path)
        with Records.at(ledger_root).write(timeout=_STUB_LOCK_WAIT_S) as w:
            w.insert(row, "declare", "thread-stub")
        return doc_id
    except Exception as exc:  # noqa: BLE001 — fail-open at take time
        print(
            f"[thread-stub] not written for {item.path}: "
            f"{type(exc).__name__}: {exc}",
            file=sys.stderr,
        )
        return None
    return None


def stub_at_consume(
    dest: Path, track: str, project_root: Path, state_dir: Path
) -> str | None:
    """The take-time hook for the boot sweep and ``reflect inbox consume
    --id``: write the stub for the consumed message and leave the
    holder's stub signal for the dispatcher. Fail-open, never raises."""
    try:
        dest = Path(dest)
        text = dest.read_text(encoding="utf-8", errors="replace")
        if _is_not_planned(InboxItemRef(str(dest), "", text)):
            return None
        if _declares_plan_unit(text):
            return None
        from agent.lib.scry_path import resolve_project_db

        fm = first_frontmatter(text)
        item = InboxItemRef(
            path=str(dest), msg_at=str(fm.get("at", "") or ""), text=text)
        doc_id = write_thread_stub(
            item, resolve_project_db(Path(project_root)), track)
        if doc_id:
            state_dir = Path(state_dir)
            state_dir.mkdir(parents=True, exist_ok=True)
            with open(state_dir / STUB_SIGNAL_NAME, "a",
                      encoding="utf-8") as fh:
                fh.write(doc_id + "\n")
        return doc_id
    except Exception as exc:  # noqa: BLE001 — a consume never blocks
        print(
            f"[thread-stub] {dest}: {type(exc).__name__}: {exc}",
            file=sys.stderr,
        )
        return None


def open_thread_stubs(db_path: Path, owning_track: str) -> list[dict]:
    """The track's deliverable rows still marked thread_stub, oldest
    first. Reads the ledgers (Records). Never raises."""
    from agent.runtime.benchmark.bmk2_lifecycle import (
        STATUS_DECLARED,
        STATUS_IN_PROGRESS,
    )

    if not db_path.exists():
        return []

    def is_stub(extras: dict) -> bool:
        return (
            bool(extras.get("thread_stub"))
            and extras.get("owning_track") == owning_track
            and extras.get("lifecycle_status")
            in (STATUS_DECLARED, STATUS_IN_PROGRESS)
        )

    try:
        rows = Records.for_db(db_path).deliverables(where=is_stub)
    except Exception:  # noqa: BLE001 — no records, no stubs
        return []
    rows.sort(key=lambda r: str(r.get("created_at") or ""))
    return rows


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _slugify(text: str, max_len: int = 24) -> str:
    """Convert text to a kebab-case slug for use in scry IDs."""
    s = text.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = s.strip("-")
    return s[:max_len].strip("-") or "item"


def _make_scry_id(kind: str, summary: str, salt: str = "") -> str:
    """Generate a deterministic scry ID for dispatcher-created records.

    Uses sha256(summary + salt) truncated to 8 hex chars as the hash
    component.  This is the dispatcher-side equivalent of scry_mint
    for records created synchronously without MCP access.
    """
    slug = _slugify(summary, 20)
    h = hashlib.sha256(f"{summary}\x00{salt}".encode()).hexdigest()[:8]
    return f"{kind}.{slug}~{h}"


def _load_recent_deliverables(
    db_path: Path, owning_track: str, limit: int = 20
) -> list[dict]:
    """Load the track's recent deliverables (open + recently closed).

    L10 (design.benchmark-lifecycle-loop~4ff27575 section 10): a message
    is linked only to a deliverable of the track whose inbox it arrived
    in, so the attach candidates are only that track's deliverables.
    The limit applies to the filtered list.

    L24 (section 21): the order is last activity, latest first: the
    latest of ``created_at``, each link's ``linked_at``, ``started_at``
    and ``closed_at``, compared as text. ``updated_at`` is not read,
    because a repair or relabel of old rows writes it. Ties go by id.

    L28 (section 24): a read that fails writes one line on stderr,
    where the dispatcher's planning lines go, and returns no
    candidates. A database file that does not exist writes nothing.
    """
    if not db_path.exists():
        return []

    def activity(row: dict) -> str:
        extras = row["extras"]
        times = [row["created_at"], extras.get("started_at"), extras.get("closed_at")]
        times += [m.get("linked_at") for m in extras.get("inbox_messages") or []
                  if isinstance(m, dict)]
        return max(str(t) for t in [*times, ""] if t is not None)

    try:
        rows = Records.for_db(db_path).deliverables(
            where=lambda ex: ex.get("owning_track") == owning_track)
        rows.sort(key=lambda r: r["id"])
        rows.sort(key=activity, reverse=True)
    except Exception as exc:  # noqa: BLE001 - L28: say so, attach nothing
        print(
            f"[dispatch][planning-pass] attach candidates not loaded for "
            f"{owning_track}: {type(exc).__name__}: "
            f"{' '.join(str(exc).split())}",
            file=sys.stderr,
        )
        return []
    return [{"id": r["id"], "summary": r["summary"] or "", "extras": r["extras"]}
            for r in rows[:limit]]


def _frontmatter_kind(text: str) -> str:
    """Return the `kind` value from the first frontmatter block, or ""."""
    if not text.startswith("---"):
        return ""
    lines = text.splitlines()
    for line in lines[1:]:
        if line.strip() == "---":
            break
        key, sep, value = line.partition(":")
        if sep and key.strip() == "kind":
            return value.strip().strip("'\"").strip().lower()
    return ""


def _is_unchosen_decision(text: str) -> bool:
    """A decision message whose answer picked no option (the registry
    marks it ``no_option_chosen``). The free text may be a question back,
    so code, not the model, keeps it from declaring a build."""
    fm = first_frontmatter(text)
    return (_frontmatter_value(fm, "kind").lower() == "decision"
            and _frontmatter_value(fm, NO_OPTION_FIELD).lower() == "true")


def _is_not_planned(item: InboxItemRef) -> bool:
    """Whether a message creates no work to plan: no deliverable, link or
    model call. A readback (L12), a kind that gets no followup (L14), or
    a decision that chose no option."""
    kind = _frontmatter_kind(item.text or "")
    return (kind == "readback" or not gets_followup(kind)
            or _is_unchosen_decision(item.text or ""))


def _is_run(text: str) -> bool:
    """Whether the message is one run of a scheduled task (L22)."""
    fm = first_frontmatter(text)
    return run(
        _frontmatter_value(fm, "from") or None,
        _frontmatter_value(fm, "kind").lower() or None,
    )


def candidates_for(text: str, recent_deliverables: list[dict]) -> list[dict]:
    """L22, L30: the deliverables a message may be attached to.

    A scheduled run has none, so each run opens its own deliverable. Nor
    has a request with no reply mark that does not call itself an
    addendum, amendment or correction (L30). The dispatcher's pass and
    the benchmark's replay both get here through ``_judge_item``.
    """
    if _is_run(text) or opens_own_thread(text):
        return []
    return recent_deliverables


def _load_deliverable_by_id(
    deliverable_id: str, db_path: Path
) -> dict[str, Any] | None:
    """Load extras for a specific deliverable by scry ID."""
    if not db_path.exists():
        return None
    try:
        row = Records.for_db(db_path).get(deliverable_id)
    except OSError:
        return None
    if row is None or row["kind"] != "deliverable":
        return None
    return row["extras"] or {}


def _attach_target_ok(
    target_id: str,
    owning_track: str,
    attached_by_id: dict[str, "AttachedDeliverable"],
    db_path: Path,
) -> bool:
    """L10: True when target_id is a deliverable owned by owning_track."""
    if not target_id:
        return False
    if target_id in attached_by_id:
        extras = attached_by_id[target_id].updated_extras
    else:
        extras = _load_deliverable_by_id(target_id, db_path)
    if extras is None:
        return False
    return extras.get("owning_track") == owning_track


# ---------------------------------------------------------------------------
# FR2 — Model prompt + judgment
# ---------------------------------------------------------------------------

_OPEN_VS_ATTACH_PROMPT = """\
You are the planning pass for a software project management system.

Your task: analyze an inbox message and decide whether it represents
NEW work (open a new deliverable) or a CORRECTION to existing work
(attach to an open or closed deliverable).

## Inbox message

{inbox_text}

## Recent deliverables (for attach decision)

{recent_deliverables}

## Instructions

Respond ONLY with valid JSON in one of two shapes:

Shape A — new work:
{{
  "action": "open_new",
  "summary": "<one-line deliverable summary>",
  "lesson_phrases": ["<search phrase>", "<search phrase>", "<search phrase>"],
  "category": "<one of: spec-writing, code-shipping, design, investigation, review, ops, ambient, benchmark>",
  "acceptance_check": "<machine-verifiable predicate: probe command, URL, or file path>",
  "tasks": [
    {{
      "summary": "<one-line task summary>",
      "category": "<category from enum above>",
      "acceptance_check": "<predicate>"
    }}
  ]
}}

Shape B — correction to open deliverable:
{{
  "action": "attach_open",
  "attach_to_id": "<deliverable scry ID>",
  "lesson_phrases": ["<search phrase>", "<search phrase>", "<search phrase>"]
}}

Shape C — correction to closed deliverable:
{{
  "action": "attach_closed",
  "attach_to_id": "<deliverable scry ID>",
  "lesson_phrases": ["<search phrase>", "<search phrase>", "<search phrase>"]
}}

Rules:
- If no recent deliverable matches, use shape A.
- For shape A, include at least one task.
- Category must be exactly one of the 8 values listed.
- Acceptance check must be a verifiable predicate (not a goal).
- lesson_phrases: 3 to 5 short phrases (2 to 5 words each) to search
  the project's library of lessons learned before doing this work. Name
  the tools, systems, components, techniques and failure modes the work
  will touch (e.g. "playwright viewport screenshot", "git worktree land
  lock", "sqlite fts5 query"). No dates, numbers, IDs, hashes or
  people's names.
"""


def _parse_judgment_json(raw_json: str) -> dict:
    """Decode the first JSON object in the model's reply.

    The planner model often answers with the JSON object followed by a
    "**Reasoning:**" paragraph (23 of 73 passes in the 2026-12-16
    dispatcher log). Strict json.loads rejected those replies, so the
    item was never planned. Decode from the first "{" and ignore any
    text before or after the object.
    """
    if not isinstance(raw_json, str):
        raise ValueError(f"Planning pass model returned non-JSON: {raw_json!r}")
    start = raw_json.find("{")
    if start == -1:
        raise ValueError(f"Planning pass model returned non-JSON: {raw_json!r}")
    try:
        data, _end = json.JSONDecoder().raw_decode(raw_json, start)
    except ValueError as exc:
        raise ValueError(
            f"Planning pass model returned non-JSON: {raw_json!r}"
        ) from exc
    if not isinstance(data, dict):
        raise ValueError(f"Planning pass model returned non-JSON: {raw_json!r}")
    return data


def _frontmatter_value(fm: dict[str, str], key: str) -> str:
    """A frontmatter value without its YAML quotes."""
    value = fm.get(key, "").strip()
    if value.startswith('"'):
        try:
            return str(json.loads(value)).strip()
        except ValueError:
            pass
    return value.strip("'\"").strip()


# L27: the one acceptance line of a model-planned deliverable.
PLANNED_ACCEPTANCE = (
    "what the message asks for. The planner writes no acceptance of its own."
)


def _plan_peer_report_as_review(judgment: PlanningJudgment, text: str) -> None:
    """A new deliverable for another track's report is a review of it.

    A report tells the receiver what the sender did. The planner model
    wrote that work up as the receiver's own: on 2026-12-25 a report that
    asked for nothing became "Publish 0.10.1053 to PyPI" on the trading
    track. So code writes the title, category and the one task. The
    model still decides open or attach.
    """
    fm = first_frontmatter(text)
    sender = _frontmatter_value(fm, "from")
    if (
        judgment.action != "open_new"
        or _frontmatter_value(fm, "kind").lower() != "report"
        or not sender
        or sender in ORIGINATOR_SENDERS
    ):
        return
    subject = _frontmatter_value(fm, "subject")
    title = f"Review: {subject or 'report'} (report from {sender})"
    acceptance = (
        "The report is read; anything it asks of this track is done or has "
        "its own followup."
    )
    judgment.summary = title
    judgment.category = "review"
    judgment.acceptance_check = acceptance
    judgment.task_plans = [
        TaskPlan(summary=title, category="review", acceptance_check=acceptance)
    ]


def _judge_item(
    item: InboxItemRef,
    recent_deliverables: list[dict],
    model_fn: ModelFn,
) -> PlanningJudgment:
    """FR2: Run the open-vs-attach model judgment for one inbox item."""
    recent_summary_lines: list[str] = []
    for d in candidates_for(item.text or "", recent_deliverables)[:10]:
        status = (d.get("extras") or {}).get("lifecycle_status", "?")
        recent_summary_lines.append(
            f"- ID: {d['id']}  status: {status}  summary: {d['summary']}"
        )
    recent_text = (
        "\n".join(recent_summary_lines)
        if recent_summary_lines
        else "(none — open new deliverable)"
    )

    prompt = _OPEN_VS_ATTACH_PROMPT.format(
        inbox_text=item.text[:3000],  # guard against giant items
        recent_deliverables=recent_text,
    )

    try:
        raw_json, cost = model_fn(prompt)
    except Exception as exc:
        raise ValueError(f"Planning pass model call failed: {exc}") from exc

    data = _parse_judgment_json(raw_json)
    judgment = _judgment_from_data(data, cost)
    # L30: code, not the model, decides that this message opens a thread.
    # An attach answer (an id read out of the message) becomes a new one
    # titled by the subject.
    if judgment.action != "open_new" and opens_own_thread(item.text or ""):
        subject = _frontmatter_value(first_frontmatter(item.text), "subject")
        judgment = _judgment_from_data(
            {"summary": subject or "unnamed deliverable"}, cost)
    _plan_peer_report_as_review(judgment, item.text or "")
    from agent.runtime.lesson_retrieval import normalize_phrases
    judgment.lesson_phrases = normalize_phrases(data.get("lesson_phrases"))
    return judgment


def _judgment_from_data(data: dict, cost: float) -> PlanningJudgment:
    """Build the PlanningJudgment from the model's decoded answer.

    L27: the planner writes no acceptance of its own. The deliverable
    gets PLANNED_ACCEPTANCE and its tasks get none; whatever the model
    returned in ``acceptance_check`` is dropped and written nowhere.
    The prompt still asks for the field because a change to its text
    moves which messages the model attaches
    (lesson.planner-prompt-text-moves-attach-decisions~f313779e).
    """
    action = data.get("action", "open_new")

    if action == "open_new":
        raw_tasks = data.get("tasks") or []
        task_plans = [
            TaskPlan(
                summary=t.get("summary", "task"),
                category=t.get("category", "code-shipping"),
                acceptance_check="",
            )
            for t in raw_tasks
            if isinstance(t, dict)
        ]
        if not task_plans:
            task_plans = [
                TaskPlan(
                    summary=data.get("summary", "unnamed task"),
                    category=data.get("category", "code-shipping"),
                    acceptance_check="",
                )
            ]
        return PlanningJudgment(
            action="open_new",
            summary=data.get("summary", "unnamed deliverable"),
            category=data.get("category", "code-shipping"),
            acceptance_check=PLANNED_ACCEPTANCE,
            task_plans=task_plans,
            model_cost_usd=cost,
        )
    elif action in ("attach_open", "attach_closed"):
        return PlanningJudgment(
            action=action,
            attach_to_id=data.get("attach_to_id"),
            model_cost_usd=cost,
        )
    else:
        # Fallback: treat unknown action as open_new with minimal content
        return PlanningJudgment(
            action="open_new",
            summary=data.get("summary", "unnamed deliverable"),
            category=data.get("category", "code-shipping"),
            acceptance_check=PLANNED_ACCEPTANCE,
            task_plans=[
                TaskPlan(
                    summary=data.get("summary", "task"),
                    category=data.get("category", "code-shipping"),
                    acceptance_check="",
                )
            ],
            model_cost_usd=cost,
        )


# ---------------------------------------------------------------------------
# FR5 — Estimation helpers
# ---------------------------------------------------------------------------


def _iso_z(when: datetime) -> str:
    """A datetime as the UTC string the records use: 2026-12-17T13:14:20Z."""
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _apply_estimation(
    extras: dict[str, Any],
    category: str,
    model: str,
    reflect_version: str,
    declared_at: str,
    queue_depth: int,
    db_path: Path,
    wakes_tsv_path: Path | None = None,
    track: str | None = None,
    kind: str = "deliverable",
    work_model: str | None = None,
) -> dict[str, Any]:
    """FR5: Add all estimate_* fields to an extras dict.

    Calls query_analogs and compute_eta from bmk8_estimation.py.
    Returns a copy of extras with the estimate fields populated.

    Two models are involved and they are different things:

    * ``model`` is the planning pass model. It is written to
      ``estimate_model`` (S-BMK1: "planning pass model") and is not
      what the analogs are matched on.
    * ``work_model`` is the model the owning track's wakes run on. The
      analogs are the finished records that model did. It is written
      to ``estimate_work_model``. When the caller gives none, ``model``
      is used for both.

    ``kind`` is the record being estimated. A task is matched against
    finished tasks, never against whole deliverables.

    With fewer than MIN_ANALOGS matches the numeric fields stay None
    (the sparse-data rule; INV-BMK8-SPARSITY-PROPAGATED covers zero).
    ``estimate_analogs`` records how many analogs were found either way.
    """
    result = dict(extras)
    lookup_model = work_model or model

    analog = query_analogs(
        category=category,
        model=lookup_model,
        kind=kind,
        limit=20,
        db_path=db_path if db_path.exists() else None,
    )
    grounded = enough_analogs(analog)

    # compute_eta cannot accept None for estimate_wall_clock_min.
    # In the sparse case, leave ETA fields as None.
    if not grounded or analog.median_wall_clock_min is None:
        estimate_expected_start = None
        estimate_eta = None
    else:
        # compute_eta expects declared_at as a datetime object
        declared_dt = datetime.fromisoformat(
            declared_at.replace("Z", "+00:00")
        )
        eta = compute_eta(
            declared_at=declared_dt,
            queue_depth=queue_depth,
            estimate_wall_clock_min=analog.median_wall_clock_min,
            wakes_tsv_path=wakes_tsv_path,
            track=track,
        )
        # Stored as ISO strings: the dispatcher writes extras with
        # json.dumps, which refuses a datetime, so a datetime here made
        # the insert of every estimated record fail.
        estimate_expected_start = _iso_z(eta.estimate_expected_start)
        estimate_eta = _iso_z(eta.estimate_eta)

    result["estimate_declared_at"] = declared_at
    result["estimate_cost_usd"] = analog.median_cost_usd if grounded else None
    result["estimate_turns"] = analog.median_turns if grounded else None
    result["estimate_wall_clock_min"] = (
        analog.median_wall_clock_min if grounded else None
    )
    result["estimate_expected_start"] = estimate_expected_start
    result["estimate_eta"] = estimate_eta
    result["estimate_model"] = model
    result["estimate_reflect_version"] = reflect_version
    result["estimate_work_model"] = lookup_model
    result["estimate_analogs"] = analog.matches
    return result


# ---------------------------------------------------------------------------
# FR2+FR3+FR5+FR6+FR7 — run_planning_pass
# ---------------------------------------------------------------------------


def _planned_tasks_for(
    judgment: PlanningJudgment,
    deliverable_scry_id: str,
    *,
    owning_track: str,
    model: str,
    reflect_version: str,
    declared_at: str,
    queue_depth: int,
    db_path: Path,
    wakes_tsv_path: Path | None,
    work_model: str | None,
) -> list[PlannedTask]:
    """FR3+FR5: the judgment's task plans as fully-specified tasks.
    Used for a new deliverable and for a completed thread stub alike."""
    planned_tasks: list[PlannedTask] = []
    for i, tp in enumerate(judgment.task_plans):
        task_base: dict[str, Any] = {
            "deliverable_id": deliverable_scry_id,
            "category": tp.category,
            "owning_track": owning_track,
            "verified_done": False,
            "reopen_count": 0,
            "rework_count": 0,
        }
        # FR5: estimate task
        task_base = _apply_estimation(
            extras=task_base,
            category=tp.category,
            model=model,
            reflect_version=reflect_version,
            declared_at=declared_at,
            queue_depth=queue_depth + i,
            db_path=db_path,
            wakes_tsv_path=wakes_tsv_path,
            track=owning_track,
            kind="task",
            work_model=work_model,
        )
        # task summary stored separately from extras
        task_base = open_task(task_base)
        task_scry_id = _make_scry_id(
            "task", tp.summary,
            salt=f"{deliverable_scry_id}:{i}"
        )
        planned_tasks.append(
            PlannedTask(
                scry_id=task_scry_id,
                deliverable_id=deliverable_scry_id,
                extras=task_base,
                summary=tp.summary,
                acceptance_check=tp.acceptance_check,
            )
        )
    return planned_tasks


def run_planning_pass(
    inbox_items: list[InboxItemRef],
    followup_items: list[InboxItemRef],
    model_fn: ModelFn,
    db_path: Path,
    owning_track: str,
    model: str,
    reflect_version: str,
    wakes_tsv_path: Path | None = None,
    queue_depth: int = 0,
    work_model: str | None = None,
    project_root: Path | None = None,
) -> PlanningPassOutput:
    """FR1–FR9 — main planning pass entry point.

    Checks each inbox_item for linkage.  If all are linked, returns
    immediately with was_skipped=True (INV-BMK9-SKIP-ON-NO-UNLINKED).

    For each unlinked item:
      - FR2: runs open-vs-attach judgment via model_fn
      - FR3: for new deliverables, decomposes into tasks
      - FR5: estimates each deliverable and task
      - FR6: accumulates planning_cost_usd
      - FR7: records inbox_messages linkage

    Finally assembles the worker briefing (FR8+FR9).

    Args:
        inbox_items:     list of InboxItemRef for inbox .md files
        followup_items:  list of InboxItemRef for followup .md files
                         (not used in linkage check for now; reserved)
        model_fn:        Injectable (prompt) → (json_text, cost_usd)
        db_path:         Path to scry project.db
        owning_track:    track name (e.g. "reflect-worker")
        model:           the planning pass model ID, written to
                         estimate_model
        work_model:      the model the owning track's wakes run on;
                         analogs are matched on it. None: ``model``.
        reflect_version: reflect_version string for estimate stamp
        wakes_tsv_path:  optional path to wakes TSV for ETA
        queue_depth:     estimated items ahead in queue
        project_root:    the project whose plan ledgers say which
                         messages are plan directives adopted by code.
                         Such a message gets no model call here; it is
                         returned in ``plan_items``. None: every message
                         takes the model call.

    Returns:
        PlanningPassOutput
    """
    declared_at = _now_iso()

    # L12, L14: readbacks and messages that get no followup get no
    # deliverable, no link and no model call. They are dropped before the
    # unlinked check, so a pass whose only unlinked mail is of these
    # kinds is skipped.
    # FR1: check for unlinked items
    unlinked = [
        item for item in inbox_items
        if not _is_not_planned(item) and not is_item_linked(item.path, db_path)
    ]

    # q1034 fh: threads opened at take time, waiting for tasks and
    # estimates. A pass with no unlinked mail still runs for these.
    stubs = open_thread_stubs(db_path, owning_track)
    stub_batch = stubs[:_STUB_BATCH]

    if not unlinked and not stubs:
        # INV-BMK9-SKIP-ON-NO-UNLINKED
        output = PlanningPassOutput(was_skipped=True)
        output.briefing = assemble_briefing([], [])
        return output

    # FR2, plan directives: a message with plan: and unit: is adopted by
    # code. The one exception is a later message of a unit that was never
    # adopted (its first message was read before adoption existed); that
    # one takes the model call below, like an undeclared directive.
    plan_items: list[InboxItemRef] = []
    if project_root is not None:
        from agent.runtime.benchmark import plan_adopt
        rest: list[InboxItemRef] = []
        for item in unlinked:
            if plan_adopt.route(item.text or "", project_root) == "adopt":
                plan_items.append(item)
            else:
                rest.append(item)
        unlinked = rest

    recent_deliverables = _load_recent_deliverables(db_path, owning_track)
    total_planning_cost = 0.0
    new_deliverables: list[PlannedDeliverable] = []
    attached_by_id: dict[str, AttachedDeliverable] = {}
    all_new_tasks: list[PlannedTask] = []
    failed_items: list[tuple[str, str]] = []
    lesson_phrases: dict[str, list[str]] = {}

    for item in unlinked:
        # One message that cannot be planned must not stop the others
        # on the same pass. A failed item stays unlinked and is tried
        # again on the next pass.
        try:
            judgment = _judge_item(item, recent_deliverables, model_fn)
            total_planning_cost += judgment.model_cost_usd

            # L22: a run was shown no candidates. An attach answer all
            # the same writes nothing; the item is tried on the next pass.
            if judgment.action != "open_new" and _is_run(item.text or ""):
                raise ValueError(
                    "a scheduled run opens its own deliverable; the model "
                    f"answered {judgment.action!r}"
                )
            if judgment.lesson_phrases:
                lesson_phrases[Path(item.path).stem] = judgment.lesson_phrases

            # L31: code, not the model, puts a reply on the thread of
            # the message it answers.
            replied = replied_thread(
                item.text or "", item.path, db_path, owning_track)
            if replied:
                judgment = PlanningJudgment(
                    action="attach_open", attach_to_id=replied,
                    model_cost_usd=judgment.model_cost_usd,
                    lesson_phrases=judgment.lesson_phrases,
                )

            # L10: an attach target must exist and belong to this track.
            # Otherwise nothing is written to it: the item is judged once
            # more with no attach candidates, so it gets its own
            # deliverable on this track in the same pass. If the model
            # still answers attach, the item fails and is retried on the
            # next pass.
            if judgment.action in ("attach_open", "attach_closed"):
                bad_target = judgment.attach_to_id or ""
                if not _attach_target_ok(
                    bad_target, owning_track, attached_by_id, db_path
                ):
                    judgment = _judge_item(item, [], model_fn)
                    total_planning_cost += judgment.model_cost_usd
                    if judgment.lesson_phrases:
                        lesson_phrases[Path(item.path).stem] = (
                            judgment.lesson_phrases
                        )
                    if judgment.action != "open_new":
                        raise ValueError(
                            f"attach target {bad_target!r} is missing or "
                            f"not owned by track {owning_track!r}; "
                            f"re-judgment answered {judgment.action!r}"
                        )

            if judgment.action == "open_new":
                # Build base extras for the deliverable
                base_extras: dict[str, Any] = {
                    "category": judgment.category,
                    "owning_track": owning_track,
                    "verified_done": False,
                    "reopen_count": 0,
                    "rework_count": 0,
                    "planning_cost_usd": 0.0,  # will update after tasks
                    "inbox_messages": [],
                }

                # FR5: estimate the deliverable
                base_extras = _apply_estimation(
                    extras=base_extras,
                    category=judgment.category,
                    model=model,
                    reflect_version=reflect_version,
                    declared_at=declared_at,
                    queue_depth=queue_depth,
                    db_path=db_path,
                    wakes_tsv_path=wakes_tsv_path,
                    track=owning_track,
                    kind="deliverable",
                    work_model=work_model,
                )

                # FR1 (bmk2): set lifecycle via open_deliverable
                base_extras = open_deliverable(ROLE_PLANNING_PASS, base_extras)

                # FR7: record inbox linkage
                base_extras = record_inbox_linkage(
                    extras=base_extras,
                    msg_path=item.path,
                    linked_at=declared_at,
                    msg_at=item.msg_at,
                    is_correction=False,
                )

                # FR3: build tasks
                deliverable_scry_id = _make_scry_id(
                    "deliverable", judgment.summary, salt=item.path
                )

                planned_tasks = _planned_tasks_for(
                    judgment, deliverable_scry_id,
                    owning_track=owning_track, model=model,
                    reflect_version=reflect_version,
                    declared_at=declared_at, queue_depth=queue_depth,
                    db_path=db_path, wakes_tsv_path=wakes_tsv_path,
                    work_model=work_model,
                )

                # FR6: sum planning_cost_usd
                base_extras["planning_cost_usd"] = total_planning_cost

                pd = PlannedDeliverable(
                    scry_id=deliverable_scry_id,
                    summary=judgment.summary,
                    extras=base_extras,
                    tasks=planned_tasks,
                    inbox_item_path=item.path,
                    acceptance_check=judgment.acceptance_check,
                )
                new_deliverables.append(pd)
                all_new_tasks.extend(planned_tasks)

            elif judgment.action in ("attach_open", "attach_closed"):
                # Load the existing deliverable and link the message.
                # A deliverable already attached earlier on this pass is
                # taken from that result, so two corrections to it both
                # count and both links survive.
                target_id = judgment.attach_to_id or ""
                if target_id in attached_by_id:
                    existing = dict(attached_by_id[target_id].updated_extras)
                else:
                    existing = _load_deliverable_by_id(target_id, db_path)
                if existing is not None:
                    updated = link_to_thread(
                        existing, item.text or "", item.path,
                        declared_at, item.msg_at,
                    )
                    updated["planning_cost_usd"] = (
                        float(updated.get("planning_cost_usd") or 0.0)
                        + judgment.model_cost_usd
                    )
                    prior_delta = (
                        attached_by_id[target_id].planning_cost_delta
                        if target_id in attached_by_id else 0.0
                    )
                    attached_by_id[target_id] = AttachedDeliverable(
                        deliverable_id=target_id,
                        updated_extras=updated,
                        planning_cost_delta=prior_delta + judgment.model_cost_usd,
                    )
        except Exception as exc:  # noqa: BLE001
            failed_items.append((item.path, f"{type(exc).__name__}: {exc}"))
            continue

    # q1034 fh: complete the stub batch. The thread keeps its subject
    # title; the pass adds the model's tasks and estimates and clears
    # thread_stub. A stub whose message file is gone is completed with
    # no tasks and no model call, so it cannot retry forever.
    completed_stubs: list[PlannedDeliverable] = []
    for stub in stub_batch:
        stub_id = stub["id"]
        stub_extras = dict(stub.get("extras") or {})
        links = stub_extras.get("inbox_messages") or []
        last = links[-1] if links and isinstance(links[-1], dict) else {}
        msg_path = str(last.get("msg_path") or "")
        try:
            try:
                text = Path(msg_path).read_text(
                    encoding="utf-8", errors="replace")
            except OSError:
                text = ""
            extras = dict(stub_extras)
            extras["thread_stub"] = False
            if not text:
                extras["thread_stub_message_missing"] = True
                completed_stubs.append(PlannedDeliverable(
                    scry_id=stub_id,
                    summary=stub.get("summary") or "",
                    extras=extras, tasks=[], inbox_item_path=msg_path,
                ))
                continue
            judgment = _judge_item(
                InboxItemRef(
                    path=msg_path,
                    msg_at=str(last.get("msg_at") or ""),
                    text=text,
                ),
                [],  # a stub already owns its thread; no attach
                model_fn,
            )
            total_planning_cost += judgment.model_cost_usd
            if judgment.lesson_phrases:
                lesson_phrases[Path(msg_path).stem] = judgment.lesson_phrases
            extras["category"] = (
                judgment.category or stub_extras.get("category")
                or "investigation"
            )
            extras = _apply_estimation(
                extras=extras,
                category=extras["category"],
                model=model,
                reflect_version=reflect_version,
                declared_at=declared_at,
                queue_depth=queue_depth,
                db_path=db_path,
                wakes_tsv_path=wakes_tsv_path,
                track=owning_track,
                kind="deliverable",
                work_model=work_model,
            )
            extras["planning_cost_usd"] = (
                float(stub_extras.get("planning_cost_usd") or 0.0)
                + judgment.model_cost_usd
            )
            if judgment.acceptance_check:
                extras["acceptance_check"] = judgment.acceptance_check
            tasks = _planned_tasks_for(
                judgment, stub_id,
                owning_track=owning_track, model=model,
                reflect_version=reflect_version,
                declared_at=declared_at, queue_depth=queue_depth,
                db_path=db_path, wakes_tsv_path=wakes_tsv_path,
                work_model=work_model,
            )
            completed_stubs.append(PlannedDeliverable(
                scry_id=stub_id,
                summary=stub.get("summary") or "",
                extras=extras, tasks=tasks, inbox_item_path=msg_path,
                acceptance_check=judgment.acceptance_check,
                cost_delta=judgment.model_cost_usd,
            ))
            all_new_tasks.extend(tasks)
        except Exception as exc:  # noqa: BLE001 — one stub never stops the rest
            failed_items.append(
                (msg_path or stub_id, f"{type(exc).__name__}: {exc}"))
            continue

    attempted = len(unlinked) + len(stub_batch)
    if failed_items and len(failed_items) >= attempted:
        # Every model call of this pass failed (for example the model
        # is down). Raise so the dispatcher backs the holder off,
        # whether or not the pass also holds plan directives (plan
        # design 4.4, unit P20): a unit's first message was adopted
        # before this pass ran, so the failure has nothing to hide for.
        # The exception carries the directives set aside, and the
        # dispatcher still handles those by code.
        path, err = failed_items[-1]
        raise PlanningAllFailed(
            f"planning failed for all {attempted} item(s); "
            f"last: {path}: {err}",
            plan_items=plan_items,
        )

    # FR6: update planning_cost_usd on all new deliverables to final total
    for pd in new_deliverables:
        pd.extras["planning_cost_usd"] = total_planning_cost

    briefing = assemble_briefing(new_deliverables, all_new_tasks)

    return PlanningPassOutput(
        was_skipped=False,
        new_deliverables=new_deliverables,
        attached_deliverables=list(attached_by_id.values()),
        all_new_tasks=all_new_tasks,
        total_planning_cost_usd=total_planning_cost,
        briefing=briefing,
        failed_items=failed_items,
        lesson_phrases=lesson_phrases,
        plan_items=plan_items,
        completed_stubs=completed_stubs,
        stubs_remaining=len(stubs) - len(completed_stubs),
    )


# ---------------------------------------------------------------------------
# FR8 + FR9 — Briefing assembly
# ---------------------------------------------------------------------------


def assemble_briefing(
    deliverables: list[PlannedDeliverable],
    tasks: list[PlannedTask],
) -> str:
    """FR8+FR9: Assemble the worker wake briefing.

    Briefing contains:
      - deliverable ID + acceptance check for each new deliverable
      - task IDs + summaries + acceptance checks for each task
      - the no-anchoring directive (FR9, verbatim)

    Briefing must NOT include estimate values, ETAs, or planning pass
    version info (INV-BMK9-BRIEFING-NO-ESTIMATES).
    """
    if not deliverables and not tasks:
        lines = [
            "## Planning pass",
            "",
            "No new deliverables this wake.",
            "",
            "---",
            NO_ANCHORING_DIRECTIVE,
        ]
        return "\n".join(lines)

    return render_planning_section(
        [render_deliverable_block(pd) for pd in deliverables]
    )


def render_deliverable_block(pd: PlannedDeliverable) -> str:
    """Render one deliverable and its tasks as briefing Markdown.

    No estimates, ETAs or version info (INV-BMK9-BRIEFING-NO-ESTIMATES).
    """
    acceptance = pd.acceptance_check or pd.summary
    lines: list[str] = [
        f"### Deliverable: {pd.scry_id}",
        f"**{pd.summary}**",
        _acceptance_line(acceptance),
        "",
    ]
    for t in pd.tasks:
        t_summary = t.summary or t.scry_id
        lines.append(f"- Task: {t.scry_id}")
        lines.append(f"  Summary: {t_summary}")
        if pd.extras.get("plan_unit") and t.acceptance_check == acceptance:
            continue  # the one task of a plan unit repeats its deliverable
        if t.acceptance_check:
            lines.append("  " + _acceptance_line(t.acceptance_check))
    return "\n".join(lines)


def _acceptance_line(text: str) -> str:
    """``Acceptance: <text>``. A plan unit's acceptance check is the
    paragraph of its section that starts with "Acceptance" (plan design
    4.4); it is shown as written, not labelled twice."""
    return text if text.lstrip().startswith("Acceptance") \
        else f"Acceptance: {text}"


PLAN_IS_A_GUESS = (
    "This section was made from the message. The message says what to do: "
    "take no step it does not ask for, and do not publish, release, deploy "
    "or delete anything because a task here names it."
)


def render_planning_section(blocks: list[str]) -> str:
    """Wrap rendered deliverable blocks in the '## Planning pass' section.

    Always ends with the FR9 no-anchoring directive (verbatim).
    """
    lines: list[str] = ["## Planning pass", ""]
    for block in blocks:
        lines.append(block.strip("\n"))
        lines.append("")
    lines.append(PLAN_IS_A_GUESS)
    lines.append("")
    lines.append("---")
    lines.append(NO_ANCHORING_DIRECTIVE)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Disk-writing helpers
# ---------------------------------------------------------------------------


def _scry_entry_comment(
    scry_id: str,
    kind: str,
    summary: str,
    extras: dict[str, Any],
) -> str:
    """Build the @scry.entry comment block for a deliverable or task file."""
    tags_yaml = (
        '  - "scope:substrate"\n'
        '  - "topic:benchmarks"\n'
        '  - "topic:planning-pass"'
    )
    return textwrap.dedent(f"""\
        <!-- @scry.entry
        id: {scry_id}
        kind: {kind}
        status: active
        weight: 0.7
        tags:
        {tags_yaml}
        summary: >
          {summary}
        @scry.entry.end -->
    """)


def write_deliverable_to_disk(
    pd: PlannedDeliverable,
    output_dir: Path,
) -> Path:
    """Write a @scry.entry file for a planned deliverable.

    The file is written to output_dir/{deliverable-slug}.md.
    Returns the path written.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    slug = _slugify(pd.summary, 32)
    path = output_dir / f"{slug}.md"

    extras_json = json.dumps(pd.extras, indent=2, default=str)
    marker = _scry_entry_comment(pd.scry_id, "deliverable", pd.summary, pd.extras)

    content = (
        f"{marker}\n"
        f"# Deliverable: {pd.summary}\n\n"
        f"**ID:** {pd.scry_id}\n\n"
        f"```json\n{extras_json}\n```\n"
    )
    path.write_text(content, encoding="utf-8")
    return path


def write_task_to_disk(
    task: PlannedTask,
    output_dir: Path,
) -> Path:
    """Write a @scry.entry file for a planned task."""
    output_dir.mkdir(parents=True, exist_ok=True)
    summary = task.summary or task.scry_id
    slug = _slugify(summary, 32)
    path = output_dir / f"task-{slug}.md"

    extras_json = json.dumps(task.extras, indent=2, default=str)
    marker = _scry_entry_comment(task.scry_id, "task", summary, task.extras)

    content = (
        f"{marker}\n"
        f"# Task: {summary}\n\n"
        f"**ID:** {task.scry_id}\n"
        f"**Deliverable:** {task.deliverable_id}\n\n"
        f"```json\n{extras_json}\n```\n"
    )
    path.write_text(content, encoding="utf-8")
    return path


def write_briefing_to_state(
    briefing: str,
    state_dir: Path,
) -> Path:
    """Write the planning briefing to state_dir/bmk9-briefing.md.

    The briefing.py wake assembler picks this up if present and
    injects it into the worker wake briefing.
    """
    state_dir.mkdir(parents=True, exist_ok=True)
    path = state_dir / "bmk9-briefing.md"
    path.write_text(briefing, encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# Per-holder plan file (design.synthetic-track-instances~e05399ab,
# "Planning briefing follows the message", invariants P1-P4)
# ---------------------------------------------------------------------------
#
# Each holder (n=0 or an instance n>=1) has its own plan file:
#   n=0  -> <track>/state/bmk9-briefing.md
#   n>=1 -> <track>/.instances/{n}/state/bmk9-briefing.md
# The file holds one block per planned message, keyed by the message
# stem.  Writers append (P3, and two passes before a wake both survive);
# the briefing builder takes the whole file, shows only blocks whose stem
# this BOOT consumed (P1), and the file is gone afterwards (P4).  A
# sidecar lock file serialises the dispatcher's append with the wake's
# take, so an append can never land in a file the reader already took.

PLAN_FILENAME = "bmk9-briefing.md"
_PLAN_LOCK_FILENAME = ".bmk9-briefing.lock"
_PLAN_OPEN = "<!-- bmk9-plan msg="
_PLAN_OPEN_END = " -->"
_PLAN_CLOSE = "<!-- /bmk9-plan -->"


class _PlanLock:
    """Exclusive flock on state_dir/.bmk9-briefing.lock (never deleted)."""

    def __init__(self, state_dir: Path) -> None:
        self._path = state_dir / _PLAN_LOCK_FILENAME
        self._fh: Any = None

    def __enter__(self) -> "_PlanLock":
        import fcntl
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = open(self._path, "a")
        fcntl.flock(self._fh.fileno(), fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc: Any) -> None:
        import fcntl
        try:
            fcntl.flock(self._fh.fileno(), fcntl.LOCK_UN)
        finally:
            self._fh.close()


def append_plans_to_state(
    deliverables: list[PlannedDeliverable],
    state_dir: Path,
) -> Path | None:
    """Append one keyed block per new deliverable to the holder's plan file.

    The key is the stem of the inbox message the deliverable was planned
    from (``Path(pd.inbox_item_path).stem``).  Returns the plan file path,
    or None when there was nothing to write.
    """
    if not deliverables:
        return None
    chunks: list[str] = []
    for pd in deliverables:
        stem = Path(pd.inbox_item_path).stem
        chunks.append(
            f"{_PLAN_OPEN}{stem}{_PLAN_OPEN_END}\n"
            f"{render_deliverable_block(pd)}\n"
            f"{_PLAN_CLOSE}\n"
        )
    path = state_dir / PLAN_FILENAME
    with _PlanLock(state_dir):
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("".join(chunks))
    return path


def parse_plan_blocks(text: str) -> list[tuple[str, str]]:
    """Return [(message_stem, block_markdown), ...] from a plan file.

    Text outside keyed blocks (e.g. a file written by an older dispatcher
    in the unkeyed format) is ignored: it cannot be tied to a consumed
    message, so P1 forbids showing it.
    """
    out: list[tuple[str, str]] = []
    stem: str | None = None
    buf: list[str] = []
    for line in text.splitlines():
        if line.startswith(_PLAN_OPEN) and line.endswith(_PLAN_OPEN_END):
            stem = line[len(_PLAN_OPEN):-len(_PLAN_OPEN_END)].strip()
            buf = []
        elif line.strip() == _PLAN_CLOSE and stem is not None:
            out.append((stem, "\n".join(buf).strip("\n")))
            stem = None
            buf = []
        elif stem is not None:
            buf.append(line)
    return out


def take_plans_from_state(state_dir: Path) -> list[tuple[str, str]]:
    """Read and remove the holder's plan file; return its keyed blocks.

    Every briefing build for the holder, full or light, calls this, so a
    plan the consuming wake did not show never reaches a later wake (P4).
    """
    path = state_dir / PLAN_FILENAME
    if not path.exists():
        return []
    with _PlanLock(state_dir):
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return []
        try:
            path.unlink()
        except FileNotFoundError:
            pass
    return parse_plan_blocks(text)


def planning_section_for_consumed(
    state_dir: Path,
    consumed_stems: list[str] | set[str],
) -> str | None:
    """Take the holder's plans; render those whose message this BOOT consumed.

    Returns None when no block matches (no '## Planning pass' section).
    """
    blocks = take_plans_from_state(state_dir)
    wanted = set(consumed_stems or ())
    shown = [b for stem, b in blocks if stem in wanted]
    if not shown:
        return None
    return render_planning_section(shown)
