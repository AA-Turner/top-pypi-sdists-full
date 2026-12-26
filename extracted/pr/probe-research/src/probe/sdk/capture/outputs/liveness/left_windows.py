"""The windows whose close is over while what they queued is not sent yet. On this machine that is the outbox's to finish:
nobody was killed, and nothing is left for a recovery. Another machine, with another outbox, takes over such a window
(DESIGN.md, "Queued is not sent")."""

from __future__ import annotations

import contextlib
import os
from pathlib import Path

from ...logs.handover import ENDED_SUFFIX
from ..host_registry import _get_outbox_root, is_outbox_elsewhere, load_record
from ..plan import get_plan_path
from .liveness import get_life_lock_path, is_locked


def is_left_to_outbox(record: dict) -> bool:
    return bool(record.get("is_swept") and record.get("is_close_over") and record.get("journal_dir")
                and not is_outbox_elsewhere(record))


def list_window_files(entry: Path, record: dict) -> list[Path]:
    """All that this machine keeps of a window, the record first: without it the rest means nothing."""
    baseline = Path(str(record["baseline"])) if record.get("baseline") else None
    return [
        entry, Path(str(entry) + ENDED_SUFFIX), get_life_lock_path(entry), *entry.parent.glob(f"{entry.name}.writer-*"),
        *([baseline, get_plan_path(baseline)] if baseline is not None else []),
        *([Path(record["helper_lock"])] if record.get("helper_lock") else []),
    ]  # fmt: skip


def drop_left_window(entry: Path) -> bool:
    """All it queued is sent. Not one that another machine has taken over."""
    record = load_record(entry)
    if not is_left_to_outbox(record):
        return True
    is_helper_here = is_locked(record.get("helper_lock"))  # it went on to the next run, and drops its lock itself
    for path in list_window_files(entry, record):
        if not (is_helper_here and str(path) == record["helper_lock"]):
            with contextlib.suppress(OSError):
                path.unlink(missing_ok=True)
    return True


def drop_sent_windows(records: dict[Path, dict]) -> None:
    """For a sender of an older package, which does not do it. ``records``: windows left to an outbox here."""
    from ....delivery.outbox.left_records import LeftRecords

    outboxes = {entry: LeftRecords(_get_outbox_root(record["journal_dir"])) for entry, record in records.items()}
    # Not each offline run's own queue: `probe sync` sends that one, and there may be hundreds.
    for left in {left.root: left for entry, left in outboxes.items() if records[entry].get("outbox_id")}.values():
        left.drop_sent(drop_left_window)
    for entry, left in outboxes.items():
        if not left.has(entry):
            drop_left_window(entry)  # sent before the close had written that it is over
