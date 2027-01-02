"""When a run lacks its total steps: one rule for `probe run check` (the agent's copy, `probe.generated.run_totals`) and
the server's reproduce read. Stdlib only."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

#: Its name in `advisories`. Never a failed check: a loop with no fixed end has no total.
NO_TOTAL_STEPS = "total_steps"
#: `runs.source` of a run read from a folder's files (CLI `backfill_structure.RUN_SOURCE`).
BACKFILL_RUN_SOURCE = "backfill"


def is_total_missing(run: Mapping[str, Any]) -> bool:
    """Whether ``run``, as the API serves it, is past step 0 with no total and no import made it. False when an older
    server sends no `current_step` or no `total_steps`: it cannot say."""
    step = run.get("current_step")
    return isinstance(step, int) and step > 0 and "total_steps" in run and run["total_steps"] is None and not _is_imported(run)


def _is_imported(run: Mapping[str, Any]) -> bool:
    """Twin: `IMPORTED_RUN_SQL` (app/runs/schemas.py)."""
    metadata = run.get("metadata") or {}
    is_copy = run.get("source") == BACKFILL_RUN_SOURCE or metadata.get("imported_from") is not None
    return is_copy and metadata.get("reopened_by_session") is None
