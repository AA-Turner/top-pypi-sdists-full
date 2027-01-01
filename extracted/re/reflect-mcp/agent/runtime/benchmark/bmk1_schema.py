# @scry.bind impl~c9ca2154b spec.benchmark-record-schemas~0462dd01#FR1
# @scry.bind impl~c9ca2154c spec.benchmark-record-schemas~0462dd01#FR2
# @scry.bind impl~c9ca2154d spec.benchmark-record-schemas~0462dd01#FR3
# @scry.bind impl~c9ca2154e spec.benchmark-record-schemas~0462dd01#FR4
# @scry.bind impl~c9ca2154f spec.benchmark-record-schemas~0462dd01#FR5
# @scry.bind impl~c9ca2154g spec.benchmark-record-schemas~0462dd01#FR6
# @scry.bind impl~bmk3cat01  spec.benchmark-category-taxonomy~e49798e3#FR1
# @scry.bind impl~bmk3cat02  spec.benchmark-category-taxonomy~e49798e3#FR3
# @scry.bind impl~bmk3cat03  spec.benchmark-category-taxonomy~e49798e3#FR4
# @scry.bind impl~bmk3cat04  spec.benchmark-category-taxonomy~e49798e3#FR5
"""S-BMK1 schema validation utilities.

Implements spec.benchmark-record-schemas~0462dd01, all functional
requirements. Called by conformance tests and by any track that
creates or validates deliverable/task records in scry.

Schema overview
---------------
A deliverable record is a @scry.entry with kind=deliverable.
A task record is a @scry.entry with kind=task.
Both carry an ``extras`` block; this module validates that block.

active-task.yaml
----------------
Each track may write a file at:

    agent/runtime/tracks/<track>/state/active-task.yaml

Schema (comment block):

    # active-task.yaml — identifies the current active S-BMK1 task.
    # Written by a wake when it begins work on a named task.
    # Read by the wake-end hook to attribute the wake's cost to
    # the task's deliverable.
    # Remove or leave absent when no task is active.
    task_id: <scry ID>  # e.g. task.foo~abc12345

The file is per-track state. It is NOT committed to git.
If absent, the wake's cost goes to the ambient bucket.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


# ------------------------------------------------------------------
# S-BMK3 — Category enum (closed; FR1 / INV-BMK3-ENUM-CLOSED)
# Adding a category requires a spec amendment to S-BMK3 and
# originator review (FR5 / stability policy).
# ------------------------------------------------------------------

VALID_CATEGORIES: frozenset[str] = frozenset({
    "spec-writing",   # authoring a normative spec (FR-style)
    "code-shipping",  # writing and deploying code
    "design",         # design doc or architect decomposition
    "investigation",  # research, debugging, root-cause analysis
    "review",         # reviewing, auditing, verifying
    "ops",            # configure, migrate, infrastructure change
    "ambient",        # routine trivia; ambient bucket only
    "benchmark",      # a benchmark-set deliverable run (S-BMK6)
})


# ------------------------------------------------------------------
# active-task.yaml schema reference
# ------------------------------------------------------------------

ACTIVE_TASK_SCHEMA = """\
# active-task.yaml — identifies the current active S-BMK1 task.
# Written by a wake when it begins work on a named task.
# Read by the wake-end hook to attribute the wake's cost to
# the task's deliverable.
# Remove or leave absent when no task is active.
# This file is per-track state; do NOT commit it to git.
#
# Schema:
task_id: <scry ID>  # e.g. task.foo~abc12345
"""


# ------------------------------------------------------------------
# Errors
# ------------------------------------------------------------------


class ConformanceError(ValueError):
    """Raised when an extras block violates S-BMK1 schema."""


# ------------------------------------------------------------------
# FR1 — deliverable extras required fields
# ------------------------------------------------------------------

# Fields required at declaration (never modified after).
_DELIVERABLE_ESTIMATE_FIELDS: tuple[str, ...] = (
    "estimate_cost_usd",
    "estimate_turns",
    "estimate_wall_clock_min",
    "estimate_declared_at",
    "estimate_expected_start",
    "estimate_eta",
    "estimate_model",
    "estimate_reflect_version",
)

# Fields always required on a deliverable.
_DELIVERABLE_REQUIRED: tuple[str, ...] = (
    *_DELIVERABLE_ESTIMATE_FIELDS,
    "planning_cost_usd",
    "category",
    "owning_track",
    "verified_done",
    "reopen_count",
    "rework_count",
)

# Fields required at close (closed_at present and non-null).
_DELIVERABLE_CLOSE_FIELDS: tuple[str, ...] = (
    "actual_cost_usd",
    "actual_turns",
    "actual_wall_clock_min",
    "actual_wakes",
    "mixed_versions",
)


def validate_deliverable_extras(extras: dict[str, Any]) -> None:
    """Enforce FR1 on a deliverable extras block.

    Raises ConformanceError on the first violation found.
    Does not enforce immutability (FR4) — that requires comparing
    old and new extras at write time; callers that need FR4 must
    compare themselves.
    """
    if not isinstance(extras, dict):
        raise ConformanceError(
            "FR1: deliverable extras must be a mapping"
        )

    # Always-required fields.
    for field in _DELIVERABLE_REQUIRED:
        if field not in extras:
            raise ConformanceError(
                f"FR1: deliverable extras missing required field {field!r}"
            )

    # INV-BMK1-BENCHMARK-EXTRAS: benchmark_id and benchmark_run_id
    # must both be non-null or both be null.
    b_id = extras.get("benchmark_id")
    r_id = extras.get("benchmark_run_id")
    has_b = b_id is not None
    has_r = r_id is not None
    if has_b != has_r:
        raise ConformanceError(
            "INV-BMK1-BENCHMARK-EXTRAS: benchmark_id and benchmark_run_id "
            "must both be non-null or both be null; "
            f"got benchmark_id={b_id!r} benchmark_run_id={r_id!r}"
        )

    # S-BMK3 / INV-BMK3-ENUM-CLOSED: category must be a valid enum value.
    _cat = extras.get("category")
    if _cat not in VALID_CATEGORIES:
        raise ConformanceError(
            f"INV-BMK3-ENUM-CLOSED: category {_cat!r} is not a valid "
            f"S-BMK3 value; must be one of: "
            f"{', '.join(sorted(VALID_CATEGORIES))}"
        )

    # S-BMK3 / INV-BMK3-BENCHMARK-RESTRICTED: "benchmark" requires
    # a non-null benchmark_id on the deliverable record.
    if _cat == "benchmark" and b_id is None:
        raise ConformanceError(
            "INV-BMK3-BENCHMARK-RESTRICTED: category='benchmark' requires "
            "a non-null benchmark_id; got benchmark_id=None"
        )

    # FR5: planning_cost_usd must not equal actual_cost_usd when both
    # are non-zero (a simple inequality check; the real constraint is
    # that planning is never folded in, which is structural).
    planning = extras.get("planning_cost_usd")
    actual = extras.get("actual_cost_usd")
    if (
        planning is not None
        and actual is not None
        and planning != 0.0
        and planning == actual
        and actual != 0.0
    ):
        raise ConformanceError(
            "FR5/INV-BMK1-PLANNING-SEPARATE: planning_cost_usd "
            f"({planning}) equals actual_cost_usd ({actual}); "
            "planning overhead must not be folded into actual."
        )

    # At-close validation when closed_at is set.
    closed_at = extras.get("closed_at")
    if closed_at is not None:
        for field in _DELIVERABLE_CLOSE_FIELDS:
            if field not in extras:
                raise ConformanceError(
                    f"FR1: closed deliverable extras missing field "
                    f"{field!r}"
                )


# ------------------------------------------------------------------
# FR2 / FR3 — task extras required fields
# ------------------------------------------------------------------

# FR2 estimate fields (identical structure to deliverable FR1).
_TASK_ESTIMATE_FIELDS: tuple[str, ...] = _DELIVERABLE_ESTIMATE_FIELDS

# Fields always required on a non-ambient task.
_TASK_REQUIRED: tuple[str, ...] = (
    "deliverable_id",
    "category",
    "verified_done",
)

# Fields required on declared (non-ambient) tasks.
_TASK_DECLARED_REQUIRED: tuple[str, ...] = _TASK_ESTIMATE_FIELDS


def validate_task_extras(extras: dict[str, Any]) -> None:
    """Enforce FR2 and FR3 on a task extras block.

    For ambient tasks (deliverable_id == 'ambient'), estimate fields
    are forbidden (FR3 / INV-BMK1-AMBIENT-NO-ESTIMATE).
    For declared tasks, estimate fields are required.
    """
    if not isinstance(extras, dict):
        raise ConformanceError(
            "FR2: task extras must be a mapping"
        )

    # Always-required base fields.
    for field in _TASK_REQUIRED:
        if field not in extras:
            raise ConformanceError(
                f"FR2: task extras missing required field {field!r}"
            )

    # S-BMK3 / INV-BMK3-ENUM-CLOSED: validate enum before
    # ambient/declared branching so callers get the right error.
    _task_cat = extras["category"]
    if _task_cat not in VALID_CATEGORIES:
        raise ConformanceError(
            f"INV-BMK3-ENUM-CLOSED: category {_task_cat!r} is not a "
            f"valid S-BMK3 value; must be one of: "
            f"{', '.join(sorted(VALID_CATEGORIES))}"
        )

    deliverable_id = extras["deliverable_id"]
    is_ambient = deliverable_id == "ambient"

    if is_ambient:
        # FR3: ambient tasks MUST set category: "ambient" and MUST NOT
        # carry estimate_* fields.
        if extras.get("category") != "ambient":
            raise ConformanceError(
                "FR3/INV-BMK1-AMBIENT-NO-ESTIMATE: ambient task must "
                f"set category='ambient', got {extras.get('category')!r}"
            )
        for field in _TASK_ESTIMATE_FIELDS:
            if field in extras:
                raise ConformanceError(
                    f"FR3/INV-BMK1-AMBIENT-NO-ESTIMATE: ambient task "
                    f"must not carry estimate field {field!r}"
                )
    else:
        # FR2: declared tasks must carry all estimate fields.
        for field in _TASK_DECLARED_REQUIRED:
            if field not in extras:
                raise ConformanceError(
                    f"FR2: declared task extras missing estimate "
                    f"field {field!r}"
                )

    # FR6: wake_ids must be a list (append-only; structural check only).
    wake_ids = extras.get("wake_ids")
    if wake_ids is not None and not isinstance(wake_ids, list):
        raise ConformanceError(
            f"FR6: wake_ids must be a list, got {type(wake_ids).__name__}"
        )

    # S-BMK3 / INV-BMK3-AMBIENT-RESTRICTED: declared (non-ambient)
    # tasks MUST NOT use category "ambient".
    if not is_ambient and _task_cat == "ambient":
        raise ConformanceError(
            "INV-BMK3-AMBIENT-RESTRICTED: category='ambient' is only "
            "valid on ambient bucket records (deliverable_id='ambient'); "
            f"got deliverable_id={deliverable_id!r}"
        )

    # S-BMK3 / INV-BMK3-BENCHMARK-RESTRICTED: "benchmark" requires
    # a non-null benchmark_id.
    if _task_cat == "benchmark" and extras.get("benchmark_id") is None:
        raise ConformanceError(
            "INV-BMK3-BENCHMARK-RESTRICTED: category='benchmark' "
            "requires a non-null benchmark_id; got benchmark_id=None"
        )


# ------------------------------------------------------------------
# active-task.yaml reader
# ------------------------------------------------------------------


def read_active_task(state_dir: Path) -> str | None:
    """Read task_id from <state_dir>/active-task.yaml.

    Returns the task_id string, or None if the file is absent or
    empty. Raises ConformanceError on malformed YAML.

    The active-task.yaml schema is:

        # active-task.yaml — identifies the current active S-BMK1 task.
        task_id: <scry ID>  # e.g. task.foo~abc12345

    The file is per-track state; it is NOT committed to git.
    If absent, the wake's cost goes to the ambient bucket.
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
    if "task_id" not in data:
        raise ConformanceError(
            "active-task.yaml: missing required key 'task_id'"
        )

    task_id = data["task_id"]
    if not isinstance(task_id, str) or not task_id.strip():
        raise ConformanceError(
            f"active-task.yaml: task_id must be a non-empty string, "
            f"got {task_id!r}"
        )

    return task_id.strip()
