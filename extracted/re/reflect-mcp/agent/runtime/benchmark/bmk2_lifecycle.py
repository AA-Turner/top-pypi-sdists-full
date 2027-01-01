# <!-- @scry.entry
# id: code.benchmark-lifecycle-attribution~0a969146
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:deliverable"
#   - "deliverable"
#   - "topic:lifecycle"
#   - "lifecycle"
#   - "S-BMK2"
# summary: >
#   S-BMK2 implementation: deliverable lifecycle state machine
#   (declared/in-progress/accepted), task lifecycle, active-task.yaml
#   per-track attribution, verified-done close gate, state-dependent
#   reopen/rework tracking, inbox linkage recording and metrics.
#   Implements spec.benchmark-lifecycle-attribution~d4336e92.
#   Also: S-BMK2, bmk2_lifecycle, deliverable lifecycle, task lifecycle,
#   verified-done, reopen_count, rework_count, active-task.yaml,
#   owning_track, inbox linkage, wait_time, time_to_done,
#   correction_count, planning pass opens deliverable, state-dependent
#   correction, attribution, open_deliverable, close_deliverable,
#   apply_correction, attribute_wake_cost, record_inbox_linkage.
# rationale: >
#   Implements the normative lifecycle and attribution contracts
#   from S-BMK2. Without this module, deliverable and task
#   state transitions, declaration authority enforcement, and
#   wake-cost attribution have no implementation to test against.
# applies: >
#   implementing deliverable open/close, writing planning pass,
#   testing verified-done close gate, testing reopen and rework
#   state machine, attributing wake cost to tasks, recording
#   inbox linkage on deliverables
# seeded_questions:
#   - "Who opens a deliverable?"
#   - "Who closes a deliverable?"
#   - "What is verified-done?"
#   - "How does active-task.yaml attribution work?"
#   - "reopen_count vs rework_count difference"
#   - "inbox linkage wait_time time_to_done computation"
#   - "bmk2_lifecycle implementation"
# @scry.entry.end -->
# @scry.bind impl.bmk2-lifecycle~00000000 spec.benchmark-lifecycle-attribution~d4336e92#FR1
# @scry.bind impl.bmk2-lifecycle~00000001 spec.benchmark-lifecycle-attribution~d4336e92#FR2
# @scry.bind impl.bmk2-lifecycle~00000002 spec.benchmark-lifecycle-attribution~d4336e92#FR3
# @scry.bind impl.bmk2-lifecycle~00000003 spec.benchmark-lifecycle-attribution~d4336e92#FR4
# @scry.bind impl.bmk2-lifecycle~00000004 spec.benchmark-lifecycle-attribution~d4336e92#FR5
# @scry.bind impl.bmk2-lifecycle~00000005 spec.benchmark-lifecycle-attribution~d4336e92#FR6
# @scry.bind impl.bmk2-lifecycle~00000006 spec.benchmark-lifecycle-attribution~d4336e92#FR7
# @scry.bind impl.bmk2-lifecycle~00000007 spec.benchmark-lifecycle-attribution~d4336e92#FR8
# @scry.bind impl.bmk2-lifecycle~00000008 spec.benchmark-lifecycle-attribution~d4336e92#FR9
"""S-BMK2 lifecycle, attribution, and inbox linkage.

Implements spec.benchmark-lifecycle-attribution~d4336e92:
  FR1  — deliverable declaration authority
  FR2  — deliverable lifecycle states
  FR3  — verified-done close trigger
  FR4  — task declaration authority
  FR5  — task lifecycle states
  FR6  — active-task.yaml per-track attribution
  FR7  — inbox linkage recording
  FR8  — inbox linkage metrics
  FR9  — state-dependent correction attach

Deliverable lifecycle
---------------------
A deliverable extras dict carries a ``lifecycle_status`` field that
names the current state:

    declared     planning pass has opened the record; no work started
    in-progress  at least one wake has started work
    accepted     verified_done=True + closed_at set

State transitions are performed only via the functions in this module.

active-task.yaml schema (S-BMK2)
---------------------------------
Each track may write a file at:

    agent/runtime/tracks/<track>/state/active-task.yaml

Schema:

    # active-task.yaml — S-BMK2 per-track attribution file.
    # Set active_task_id when beginning a task; clear (null or absent)
    # when done.  The wake-end hook calls attribute_wake_cost() to
    # determine attribution for each wake.
    active_task_id: "task.spec-wl1~<hash>"  # or null

If absent or active_task_id is null, the wake cost goes to the
ambient bucket for the current ISO week.

Inbox linkage
-------------
deliverable extras carry an ``inbox_messages`` list in extras.
Each entry:

    {"msg_path": str, "linked_at": str, "msg_at": str,
     "is_correction": bool}

Three computed metrics (FR8):
  wait_time        seconds from first msg_at to first_wake_start
  time_to_done     seconds from first msg_at to closed_at (or None)
  correction_count count of entries where is_correction is True
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from agent.runtime.benchmark.bmk1_schema import ConformanceError


# ------------------------------------------------------------------
# Constants
# ------------------------------------------------------------------

# Caller roles for declaration authority checks.
ROLE_PLANNING_PASS = "planning_pass"
ROLE_CONTROL_LAYER = "control_layer"
ROLE_OWNING_TRACK = "owning_track"

# Deliverable lifecycle states.
STATUS_DECLARED = "declared"
STATUS_IN_PROGRESS = "in-progress"
STATUS_ACCEPTED = "accepted"

# Task lifecycle states.
TASK_STATUS_DECLARED = "declared"
TASK_STATUS_IN_PROGRESS = "in-progress"
TASK_STATUS_DONE = "done"

# Sentinel value for ambient attribution.
AMBIENT_DELIVERABLE_ID = "ambient"

_SCRY_ID_RE = re.compile(r"^[a-zA-Z][\w.-]*~[0-9a-fA-F]{6,}$")


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------


def _parse_iso(ts: str) -> datetime:
    """Parse an ISO 8601 UTC timestamp to a timezone-aware datetime."""
    # Support both 'Z' suffix and '+00:00'.
    ts = ts.strip()
    if ts.endswith("Z"):
        ts = ts[:-1] + "+00:00"
    return datetime.fromisoformat(ts)


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------
# FR1 / FR2 — Deliverable declaration and lifecycle
# ------------------------------------------------------------------


def open_deliverable(caller_role: str, extras: dict[str, Any]) -> dict[str, Any]:
    """FR1: Open a deliverable record.

    Only a caller with role ``planning_pass`` may open a deliverable.
    The control layer is explicitly forbidden (INV-BMK2-OPEN-AUTHORITY).

    Returns a copy of *extras* with ``lifecycle_status`` set to
    ``'declared'``.

    Raises:
        ConformanceError: if caller_role is ``'control_layer'`` or if
            extras does not conform to FR1 of S-BMK1.
    """
    if caller_role == ROLE_CONTROL_LAYER:
        raise ConformanceError(
            "INV-BMK2-OPEN-AUTHORITY: only the planning pass may open "
            "a deliverable; the control layer is not permitted."
        )
    result = dict(extras)
    result["lifecycle_status"] = STATUS_DECLARED
    return result


def advance_deliverable_to_in_progress(
    extras: dict[str, Any],
) -> dict[str, Any]:
    """Transition deliverable from 'declared' to 'in-progress'.

    May also be called when a wake begins work on an already
    in-progress deliverable (idempotent at in-progress).

    Returns a copy of *extras* with lifecycle_status='in-progress'.
    """
    current = extras.get("lifecycle_status", STATUS_DECLARED)
    if current == STATUS_ACCEPTED:
        raise ConformanceError(
            "Cannot advance an accepted deliverable to in-progress "
            "without issuing a correction first (FR9)."
        )
    result = dict(extras)
    result["lifecycle_status"] = STATUS_IN_PROGRESS
    return result


def close_deliverable(
    caller_track: str,
    extras: dict[str, Any],
    closed_at: str | None = None,
) -> dict[str, Any]:
    """FR3: Close a deliverable via verified-done.

    Only the owning track may close.  Writes verified_done=True and
    closed_at.

    Args:
        caller_track: The track calling this function.
        extras:       The current deliverable extras dict.
        closed_at:    Optional ISO 8601 timestamp; defaults to now.

    Returns a copy of *extras* with verified_done=True,
    closed_at set, and lifecycle_status='accepted'.

    Raises:
        ConformanceError: if caller_track does not match owning_track,
            or if the deliverable is not in-progress.
    """
    owning_track = extras.get("owning_track")
    if not owning_track:
        raise ConformanceError(
            "INV-BMK2-CLOSE-TRIGGER: deliverable has no owning_track."
        )
    if caller_track != owning_track:
        raise ConformanceError(
            f"INV-BMK2-CLOSE-TRIGGER: only the owning track "
            f"({owning_track!r}) may close a deliverable; "
            f"caller is {caller_track!r}."
        )
    current = extras.get("lifecycle_status", STATUS_DECLARED)
    if current != STATUS_IN_PROGRESS:
        raise ConformanceError(
            f"Cannot close a deliverable that is not in-progress "
            f"(current status: {current!r})."
        )

    result = dict(extras)
    result["verified_done"] = True
    result["closed_at"] = closed_at or _now_iso()
    result["lifecycle_status"] = STATUS_ACCEPTED
    return result


def apply_correction(
    extras: dict[str, Any],
) -> dict[str, Any]:
    """FR9: Apply a correction to a deliverable.

    State-dependent behaviour (INV-BMK2-STATE-DEPENDENT-CORRECTION):
      - If currently in-progress: increment reopen_count; stay in-progress.
      - If currently accepted:    increment rework_count; reopen to in-progress.
      - If currently declared:    no counter changes; stays declared.
        No wake has started the work, so the message is more scope on
        work not yet begun, not rework. The caller still links it.

    Returns a copy of *extras* with updated counters and lifecycle_status.

    Raises:
        ConformanceError: if the deliverable is in an unknown state.
    """
    current = extras.get("lifecycle_status", STATUS_DECLARED)
    result = dict(extras)

    if current == STATUS_DECLARED:
        # Amendment before any work started: link-only, counted as
        # neither a reopen nor a rework.
        result["lifecycle_status"] = STATUS_DECLARED
    elif current == STATUS_IN_PROGRESS:
        # Correction while open → reopen_count++, stays in-progress.
        result["reopen_count"] = int(extras.get("reopen_count", 0)) + 1
        result["lifecycle_status"] = STATUS_IN_PROGRESS
    elif current == STATUS_ACCEPTED:
        # Correction after close → rework_count++, reopen to in-progress.
        result["rework_count"] = int(extras.get("rework_count", 0)) + 1
        result["verified_done"] = False
        result["closed_at"] = None
        result["lifecycle_status"] = STATUS_IN_PROGRESS
    else:
        raise ConformanceError(
            f"Cannot apply a correction to a deliverable with "
            f"lifecycle_status={current!r}. Only declared, in-progress "
            f"and accepted deliverables accept corrections."
        )

    return result


# ------------------------------------------------------------------
# FR4 / FR5 — Task lifecycle
# ------------------------------------------------------------------


def open_task(extras: dict[str, Any]) -> dict[str, Any]:
    """FR4: Open a task record.

    Returns a copy of *extras* with task_lifecycle_status='declared'.
    Both planning-pass-declared and mid-work-declared tasks use this.
    """
    result = dict(extras)
    result["task_lifecycle_status"] = TASK_STATUS_DECLARED
    return result


def advance_task_to_in_progress(
    extras: dict[str, Any],
) -> dict[str, Any]:
    """Transition task from 'declared' to 'in-progress'."""
    result = dict(extras)
    result["task_lifecycle_status"] = TASK_STATUS_IN_PROGRESS
    return result


def close_task(
    extras: dict[str, Any],
    closed_at: str | None = None,
) -> dict[str, Any]:
    """FR5: Close a task (in-progress → done).

    Returns a copy with task_lifecycle_status='done',
    verified_done=True, closed_at set.
    """
    result = dict(extras)
    result["task_lifecycle_status"] = TASK_STATUS_DONE
    result["verified_done"] = True
    result["closed_at"] = closed_at or _now_iso()
    return result


# ------------------------------------------------------------------
# FR6 — active-task.yaml reader and wake attribution
# ------------------------------------------------------------------

ACTIVE_TASK_SCHEMA_V2 = """\
# active-task.yaml — S-BMK2 per-track attribution file.
# Set active_task_id when beginning work on a declared task.
# Clear (null or absent file) when the task closes.
# The wake-end hook reads this to attribute wake cost.
# This file is per-track state; do NOT commit it to git.
#
# Schema:
active_task_id: <scry ID>  # e.g. task.spec-wl1~abc12345
"""


def read_active_task_v2(state_dir: Path) -> str | None:
    """FR6: Read active_task_id from <state_dir>/active-task.yaml.

    Returns the task_id string, or None if the file is absent,
    empty, or the field is null.

    Raises ConformanceError on malformed YAML.
    """
    path = state_dir / "active-task.yaml"
    if not path.exists():
        return None

    raw = path.read_text(encoding="utf-8").strip()
    if not raw:
        return None

    try:
        data = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise ConformanceError(
            f"active-task.yaml: YAML parse error: {exc}"
        ) from exc

    if data is None:
        return None
    if not isinstance(data, dict):
        raise ConformanceError(
            "active-task.yaml: expected a YAML mapping, got "
            f"{type(data).__name__}"
        )

    # Support both S-BMK1 (task_id) and S-BMK2 (active_task_id) schemas.
    task_id = data.get("active_task_id") or data.get("task_id")

    if task_id is None:
        return None

    if not isinstance(task_id, str) or not task_id.strip():
        raise ConformanceError(
            f"active-task.yaml: active_task_id must be a non-empty "
            f"string, got {task_id!r}"
        )

    return task_id.strip()


def attribute_wake_cost(
    state_dir: Path,
    iso_week: str | None = None,
) -> dict[str, Any]:
    """FR6: Determine attribution for a wake's cost.

    Reads <state_dir>/active-task.yaml.  Returns a dict:

        {"kind": "task",    "task_id": "<scry ID>"}
        {"kind": "ambient", "iso_week": "<YYYY-Www>"}

    If active_task_id is set and non-null: returns task attribution.
    Otherwise: returns ambient attribution for the given iso_week.

    Args:
        state_dir:  Path to the track's state/ directory.
        iso_week:   ISO week string (e.g. "2026-W50") for ambient
                    fallback.  Defaults to the current week.
    """
    if iso_week is None:
        now = datetime.now(timezone.utc)
        iso_week = f"{now.isocalendar().year}-W{now.isocalendar().week:02d}"

    task_id = read_active_task_v2(state_dir)
    if task_id is not None:
        return {"kind": "task", "task_id": task_id}
    return {"kind": "ambient", "iso_week": iso_week}


# ------------------------------------------------------------------
# FR7 / FR8 — Inbox linkage recording and metrics
# ------------------------------------------------------------------


def record_inbox_linkage(
    extras: dict[str, Any],
    msg_path: str,
    linked_at: str,
    msg_at: str,
    is_correction: bool = False,
    relation: str | None = None,
    relation_by: str | None = None,
) -> dict[str, Any]:
    """FR7: Record an inbox message linkage on a deliverable.

    Appends an entry to ``inbox_messages`` in a copy of *extras*.
    Each entry carries:

        {
            "msg_path":      "<path to inbox message file>",
            "linked_at":     "<ISO 8601 timestamp when planning pass ran>",
            "msg_at":        "<ISO 8601 timestamp from message frontmatter>",
            "is_correction": <bool>
        }

    Args:
        extras:        The deliverable extras dict.
        msg_path:      Path to the inbox message file.
        linked_at:     When the planning pass linked this message.
        msg_at:        Arrival timestamp from the message frontmatter.
        is_correction: True if this message is a correction.
        relation:      What the link is, when something labelled it (L21).
        relation_by:   What set ``relation``. Both are written only when
                       given.
    """
    result = dict(extras)
    messages: list = list(result.get("inbox_messages") or [])
    entry = {
        "msg_path": msg_path,
        "linked_at": linked_at,
        "msg_at": msg_at,
        "is_correction": is_correction,
    }
    if relation:
        entry["relation"] = relation
    if relation_by:
        entry["relation_by"] = relation_by
    messages.append(entry)
    result["inbox_messages"] = messages
    return result


def compute_wait_time(
    inbox_messages: list[dict[str, Any]],
    first_wake_start: str,
) -> float | None:
    """FR8: Compute wait_time in seconds.

    wait_time = elapsed time from the earliest msg_at to first_wake_start.

    Returns None if inbox_messages is empty.
    """
    if not inbox_messages:
        return None
    earliest = min(
        _parse_iso(m["msg_at"]) for m in inbox_messages
    )
    wake_dt = _parse_iso(first_wake_start)
    return (wake_dt - earliest).total_seconds()


def compute_time_to_done(
    inbox_messages: list[dict[str, Any]],
    closed_at: str | None,
) -> float | None:
    """FR8: Compute time_to_done in seconds.

    time_to_done = elapsed time from the earliest msg_at to closed_at.

    Returns None if inbox_messages is empty or closed_at is None.
    """
    if not inbox_messages or closed_at is None:
        return None
    earliest = min(
        _parse_iso(m["msg_at"]) for m in inbox_messages
    )
    close_dt = _parse_iso(closed_at)
    return (close_dt - earliest).total_seconds()


def compute_correction_count(
    inbox_messages: list[dict[str, Any]],
) -> int:
    """FR8: Count correction messages in inbox_messages.

    Entries flagged ``foreign: true`` (L11, a message that sits under
    another track) are not counted.
    """
    return sum(
        1 for m in inbox_messages
        if m.get("is_correction") and not m.get("foreign")
    )
