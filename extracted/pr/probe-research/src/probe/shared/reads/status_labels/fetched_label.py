"""The word for a run's status where an answer about it carries the stored status alone."""

from __future__ import annotations

from typing import Any

from ....generated.run_status import FAILED_RUN_STATUSES
from ....sdk import errors
from .status_labels import get_run_label


def fetch_run_or_nothing(client: Any, run: str) -> dict[str, Any]:
    """The run's record, for a word alone: a read that fails costs the word, never the answer that is there already."""
    try:
        return client.get_run(run)
    except errors.RosError:
        return {}


def fetch_status_label(client: Any, run: str, status: str) -> str:
    """Asks for the run only when it ended badly: its record says whether it went quiet."""
    record = fetch_run_or_nothing(client, run) if status in FAILED_RUN_STATUSES else {}
    return get_run_label({**record, "status": status})
