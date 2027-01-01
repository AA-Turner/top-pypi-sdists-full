# @scry.bind impl.bmk5-agg~00000000 spec.benchmark-cost-aggregator-v2~f4f658c4#FR2
# @scry.bind impl.bmk5-agg~00000001 spec.benchmark-cost-aggregator-v2~f4f658c4#FR3
# @scry.bind impl.bmk5-agg~00000002 spec.benchmark-cost-aggregator-v2~f4f658c4#FR4
# @scry.bind impl.bmk5-agg~00000003 spec.benchmark-cost-aggregator-v2~f4f658c4#FR5
# @scry.bind impl.bmk5-agg~00000004 spec.benchmark-cost-aggregator-v2~f4f658c4#FR6
# <!-- @scry.entry
# id: code.benchmark-cost-aggregator-v2~e4701d7c
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:cost-aggregator"
#   - "cost-aggregator"
#   - "S-BMK5"
# summary: >
#   S-BMK5 cost-aggregator v2 implementation. Pure-function layer for
#   task cost attribution (FR2), deliverable-level rollup (FR3),
#   planning_cost_usd isolation (FR4), daily-run constraint enforcement
#   (FR5), and NULL propagation for unknown models (FR6). The pure
#   functions are tested by test_bmk5_conformance.py without filesystem
#   or scry dependencies. Filesystem wrappers update scry extras in
#   marker files for real use by wake.py and external callers.
#   Also: S-BMK5, bmk5_aggregator, attribute_task_cost_to_extras,
#   rollup_deliverable_from_tasks, check_daily_constraint,
#   update_last_run_timestamp, actual_cost_usd, actual_turns,
#   actual_wakes, planning_cost_usd, NULL propagation, unknown model,
#   deliverable rollup, task attribution, two-level rollup.
# rationale: >
#   Implements the normative contracts from S-BMK5 for the
#   cost-attribution and rollup path. Without this module, task and
#   deliverable actual costs are untracked and the calibration corpus
#   cannot answer "how much did this deliverable cost?"
# applies: >
#   attributing wake cost to a task, rolling up deliverable cost from
#   tasks, enforcing daily aggregator run, propagating NULL for unknown
#   models, testing S-BMK5 conformance
# seeded_questions:
#   - "How is actual_cost_usd on a task updated at wake end?"
#   - "How is deliverable actual_cost_usd computed from tasks?"
#   - "S-BMK5 aggregator NULL propagation unknown model"
#   - "daily constraint check aggregator last run"
#   - "bmk5_aggregator implementation"
# @scry.entry.end -->
"""S-BMK5 cost-aggregator v2 — task attribution and deliverable rollup.

Implements spec.benchmark-cost-aggregator-v2~f4f658c4:
  FR2  — wake-end hook task cost attribution
  FR3  — deliverable-level rollup at task close
  FR4  — planning_cost_usd isolation
  FR5  — transcript-lifetime daily constraint
  FR6  — NULL propagation for unknown models

Public surface (pure dict-level, testable without filesystem/scry):
  attribute_task_cost_to_extras(task_extras, cost_usd, num_turns)
      -> dict   # FR2: update task extras with this wake's cost
  rollup_deliverable_from_tasks(deliverable_extras, task_extras_list)
      -> dict   # FR3+FR4: recompute deliverable actuals from tasks
  check_daily_constraint(last_run_path)
      -> bool   # FR5: True if ran within 24h; raises if stale
  update_last_run_timestamp(last_run_path)
      -> None   # FR5: write current UTC timestamp

Constants:
  AGGREGATOR_LAST_RUN_REL  — project-relative path to last-run stamp
  DAILY_CONSTRAINT_SECONDS — 86400 (24 hours)

Filesystem wrappers (use scry + marker file I/O):
  attribute_task_cost(task_id, cost_usd, num_turns, project_root)
  rollup_deliverable_cost(deliverable_id, project_root)
"""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any

from agent.lib.scry_path import resolve_project_db
from agent.runtime.benchmark.records import Records

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

AGGREGATOR_LAST_RUN_REL = "agent/runtime/benchmark/.aggregator-last-run"
DAILY_CONSTRAINT_SECONDS = 86_400  # 24 hours


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------


class DailyConstraintViolation(RuntimeError):
    """Raised when the aggregator has not run within the last 24 hours.

    INV-BMK5-DAILY-RUN.
    """


# ---------------------------------------------------------------------------
# FR2 — attribute_task_cost_to_extras (pure, dict-level)
# ---------------------------------------------------------------------------


def attribute_task_cost_to_extras(
    task_extras: dict[str, Any],
    cost_usd: "float | None",
    num_turns: int,
) -> dict[str, Any]:
    """FR2 / INV-BMK5-NULL-NOT-ZERO: update task extras with this wake's cost.

    Returns a *new* dict with the updated actuals; does not modify the
    input.

    Running-sum rules:
    - actual_wakes: always incremented by 1.
    - actual_turns: always incremented by num_turns.
    - actual_cost_usd:
        - cost_usd is None (unknown model, FR6) → set to None (NULL),
          regardless of any prior value. NULL propagates.
        - cost_usd is a float → add to running sum (treating a missing
          or None prior value as 0.0).

    FR4: planning_cost_usd is never touched here. The caller (wake-end
    hook) is responsible for not calling this function during a planning
    pass wake. Because planning passes do not set active_task_id, the
    wake-end hook naturally never calls this for planning pass wakes.
    """
    result = dict(task_extras)

    # actual_wakes: always increment
    result["actual_wakes"] = int(result.get("actual_wakes") or 0) + 1

    # actual_turns: always increment
    result["actual_turns"] = int(result.get("actual_turns") or 0) + num_turns

    # actual_cost_usd: NULL propagation or running sum
    if cost_usd is None:
        # INV-BMK5-NULL-NOT-ZERO: propagate NULL (unknown model)
        result["actual_cost_usd"] = None
    else:
        prior = result.get("actual_cost_usd")
        if prior is None:
            result["actual_cost_usd"] = cost_usd
        else:
            result["actual_cost_usd"] = float(prior) + cost_usd

    return result


# ---------------------------------------------------------------------------
# FR3 + FR4 — rollup_deliverable_from_tasks (pure, dict-level)
# ---------------------------------------------------------------------------


def rollup_deliverable_from_tasks(
    deliverable_extras: dict[str, Any],
    task_extras_list: list[dict[str, Any]],
) -> dict[str, Any]:
    """FR3+FR4: recompute deliverable actuals as the sum of closed tasks.

    Considers only tasks where verified_done=True (closed tasks).
    Returns a *new* deliverable extras dict with updated actuals.

    FR4 / INV-BMK5-NO-PLANNING-IN-ACTUAL: planning_cost_usd is never
    included in actual_cost_usd. It lives on the deliverable and is
    not part of the task sum.

    NULL handling (FR6): if any closed task has actual_cost_usd=None,
    the deliverable's actual_cost_usd is None (unknown total cost).
    """
    # Unit B (design.benchmark-lifecycle-loop~4ff27575 section 12): a
    # deliverable attributed from held followups carries extras.wakes and
    # its actual_* fields are sums over that list. A sum over tasks (which
    # are empty) would overwrite them, so such a deliverable is unchanged.
    if isinstance(deliverable_extras.get("wakes"), list):
        return dict(deliverable_extras)

    closed_tasks = [t for t in task_extras_list if t.get("verified_done")]

    total_cost: "float | None" = 0.0
    total_turns: int = 0
    total_wakes: int = 0

    for task in closed_tasks:
        task_cost = task.get("actual_cost_usd")
        if task_cost is None:
            # Any unknown-cost task makes the deliverable total unknown
            total_cost = None
        elif total_cost is not None:
            total_cost += float(task_cost)

        total_turns += int(task.get("actual_turns") or 0)
        total_wakes += int(task.get("actual_wakes") or 0)

    result = dict(deliverable_extras)
    result["actual_cost_usd"] = total_cost
    result["actual_turns"] = total_turns
    result["actual_wakes"] = total_wakes
    # FR4: planning_cost_usd is NOT modified here (it is set only by
    # the planning pass, S-BMK9 FR6).
    return result


# ---------------------------------------------------------------------------
# FR5 — daily constraint (filesystem-level)
# ---------------------------------------------------------------------------


def check_daily_constraint(last_run_path: Path) -> bool:
    """FR5 / INV-BMK5-DAILY-RUN: verify the aggregator ran within 24h.

    Returns True if the last-run timestamp file exists and is within
    DAILY_CONSTRAINT_SECONDS of now.

    Raises DailyConstraintViolation if the file is absent (never run)
    or the timestamp gap exceeds 24 hours.
    """
    if not last_run_path.exists():
        raise DailyConstraintViolation(
            "INV-BMK5-DAILY-RUN: aggregator has never run "
            f"(no last-run stamp at {last_run_path})"
        )

    try:
        last_run_ts = float(last_run_path.read_text(encoding="utf-8").strip())
    except (ValueError, OSError) as exc:
        raise DailyConstraintViolation(
            f"INV-BMK5-DAILY-RUN: could not read last-run stamp: {exc}"
        ) from exc

    gap = time.time() - last_run_ts
    if gap > DAILY_CONSTRAINT_SECONDS:
        hours = gap / 3600
        raise DailyConstraintViolation(
            f"INV-BMK5-DAILY-RUN: aggregator last ran {hours:.1f}h ago; "
            f"must run at least once every 24h"
        )

    return True


def update_last_run_timestamp(last_run_path: Path) -> None:
    """FR5: write the current Unix timestamp to last_run_path."""
    last_run_path.parent.mkdir(parents=True, exist_ok=True)
    last_run_path.write_text(str(time.time()), encoding="utf-8")


# ---------------------------------------------------------------------------
# Shared helper — update scry extras in a marker file
# ---------------------------------------------------------------------------


def _update_extras_field_in_file(
    file_path: Path,
    field: str,
    value: Any,
) -> None:
    """Write a single extras field into a @scry.entry marker file.

    Reads the file, finds the extras block (or inserts one), updates
    or inserts the named field, and writes back. The extras block lives
    inside the @scry.entry ... @scry.entry.end delimiters as indented
    YAML scalars.

    This is a best-effort in-file update; the scry watcher re-indexes
    the file after the write.
    """
    text = file_path.read_text(encoding="utf-8")

    # Serialise the value as a YAML scalar string.
    if value is None:
        yaml_val = "null"
    elif isinstance(value, float):
        yaml_val = f"{value:.6f}"
    elif isinstance(value, bool):
        yaml_val = "true" if value else "false"
    else:
        yaml_val = str(value)

    new_field_line = f"  {field}: {yaml_val}\n"

    # Try to replace an existing "  field: ..." line inside the marker.
    pattern = re.compile(
        rf"(?m)^[ \t]*{re.escape(field)}[ \t]*:[ \t]*.*\n"
    )
    if pattern.search(text):
        text = pattern.sub(new_field_line, text, count=1)
    else:
        # Insert before @scry.entry.end
        text = text.replace(
            "@scry.entry.end",
            f"{new_field_line}@scry.entry.end",
            1,
        )

    file_path.write_text(text, encoding="utf-8")


def _update_multiple_extras_in_file(
    file_path: Path,
    updates: dict[str, Any],
) -> None:
    """Write multiple extras fields into a @scry.entry marker file.

    Applies _update_extras_field_in_file for each field in updates,
    but reads and writes the file only once for efficiency.
    """
    text = file_path.read_text(encoding="utf-8")

    for field, value in updates.items():
        if value is None:
            yaml_val = "null"
        elif isinstance(value, float):
            yaml_val = f"{value:.6f}"
        elif isinstance(value, bool):
            yaml_val = "true" if value else "false"
        else:
            yaml_val = str(value)

        new_line = f"  {field}: {yaml_val}\n"
        pattern = re.compile(
            rf"(?m)^[ \t]*{re.escape(field)}[ \t]*:[ \t]*.*\n"
        )
        if pattern.search(text):
            text = pattern.sub(new_line, text, count=1)
        else:
            text = text.replace(
                "@scry.entry.end",
                f"{new_line}@scry.entry.end",
                1,
            )

    file_path.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------------------
# FR2 — attribute_task_cost (filesystem wrapper)
# ---------------------------------------------------------------------------


def attribute_task_cost(
    task_id: str,
    cost_usd: "float | None",
    num_turns: int,
    project_root: Path,
) -> None:
    """FR2: attribute this wake's cost to the task record in scry.

    Reads the task's current extras from scry, calls
    attribute_task_cost_to_extras, and writes the updated fields back
    to the task's marker file.

    Logs and swallows all exceptions (non-fatal, like the S-BMK4 hook).
    """
    db_path = resolve_project_db(project_root)
    if not db_path.exists():
        import sys
        print(
            f"⚠️  S-BMK5 FR2: scry DB not found at {db_path}; "
            "task cost not attributed",
            file=sys.stderr,
        )
        return

    row = Records.for_db(db_path).get(task_id)

    if row is None:
        import sys
        print(
            f"⚠️  S-BMK5 FR2: task {task_id!r} has no record; "
            "cost not attributed",
            file=sys.stderr,
        )
        return

    if not row["current_path"] or not (project_root / row["current_path"]).exists():
        import sys
        print(
            f"⚠️  S-BMK5 FR2: task {task_id!r} has no marker file "
            f"({row['current_path']}); cost not attributed",
            file=sys.stderr,
        )
        return

    task_path = project_root / row["current_path"]
    task_extras = row["extras"] or {}
    updated = attribute_task_cost_to_extras(task_extras, cost_usd, num_turns)

    _update_multiple_extras_in_file(task_path, {
        "actual_cost_usd": updated.get("actual_cost_usd"),
        "actual_turns": updated.get("actual_turns"),
        "actual_wakes": updated.get("actual_wakes"),
    })


# ---------------------------------------------------------------------------
# FR3 — rollup_deliverable_cost (filesystem wrapper)
# ---------------------------------------------------------------------------


def rollup_deliverable_cost(
    deliverable_id: str,
    project_root: Path,
) -> None:
    """FR3: recompute deliverable actuals from all closed tasks.

    Reads all task records of the deliverable from the
    ledgers, sums their actuals (closed tasks only), and writes back to
    the deliverable's marker file.

    Logs and swallows all exceptions (non-fatal).
    """
    db_path = resolve_project_db(project_root)
    if not db_path.exists():
        import sys
        print(
            f"⚠️  S-BMK5 FR3: scry DB not found; deliverable rollup skipped",
            file=sys.stderr,
        )
        return

    records = Records.for_db(db_path)
    row = records.get(deliverable_id)
    if row is None:
        import sys
        print(
            f"⚠️  S-BMK5 FR3: deliverable {deliverable_id!r} has no record; "
            "rollup skipped",
            file=sys.stderr,
        )
        return

    if not row["current_path"] or not (project_root / row["current_path"]).exists():
        import sys
        print(
            f"⚠️  S-BMK5 FR3: deliverable {deliverable_id!r} has no marker file "
            f"({row['current_path']}); rollup skipped",
            file=sys.stderr,
        )
        return

    d_path = project_root / row["current_path"]
    deliverable_extras = row["extras"] or {}
    task_extras_list = [t["extras"] or {} for t in records.tasks_of(deliverable_id)]

    updated = rollup_deliverable_from_tasks(deliverable_extras, task_extras_list)

    _update_multiple_extras_in_file(d_path, {
        "actual_cost_usd": updated.get("actual_cost_usd"),
        "actual_turns": updated.get("actual_turns"),
        "actual_wakes": updated.get("actual_wakes"),
    })
