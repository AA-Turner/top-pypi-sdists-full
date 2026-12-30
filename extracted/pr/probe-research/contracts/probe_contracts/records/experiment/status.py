"""An experiment's status, worked out from its runs: the one status they share, else mixed; idle with none.

Standard library only."""

from __future__ import annotations

from collections.abc import Mapping

from ...compat import StrEnum
from ..run.status import RUN_STATUS_GROUPS, RunStatus, RunStatusGroup, get_run_status_word


class ExperimentStatus(StrEnum):
    """Every status an experiment can have: a run status when its runs share one, else `mixed` or `idle`."""

    CREATED = RunStatus.CREATED.value
    PENDING = RunStatus.PENDING.value
    LIVE = RunStatus.LIVE.value
    COMPLETED = RunStatus.COMPLETED.value
    FAILED = RunStatus.FAILED.value
    CRASHED = RunStatus.CRASHED.value
    CANCELED = RunStatus.CANCELED.value
    PAUSED = RunStatus.PAUSED.value
    UNTRACKED = RunStatus.UNTRACKED.value
    #: Its runs are in more than one status group.
    MIXED = "mixed"
    #: It has no run.
    IDLE = "idle"


#: The words a run status has none for; the rest are a run's (`get_run_status_word`).
EXPERIMENT_STATUS_WORDS: Mapping[ExperimentStatus, str] = {ExperimentStatus.MIXED: "Mixed", ExperimentStatus.IDLE: "Idle"}

#: `status` as an answer's field, wherever an experiment is served.
EXPERIMENT_STATUS_DESCRIPTION = (
    "The one status its runs share (a run status; `failed` when some failed and some crashed), `mixed` when they differ, "
    "`idle` when it has none."
)

#: The run status that stands for a group two stored statuses share.
_SHARED_STATUSES: Mapping[RunStatusGroup, RunStatus] = {
    RunStatusGroup.FAILED: RunStatus.FAILED,
    RunStatusGroup.STOPPED: RunStatus.CANCELED,
}


def _get_group(status: str) -> str:
    """A status this copy does not know is a group of its own."""
    try:
        return RUN_STATUS_GROUPS[RunStatus(status)]
    except ValueError:
        return status


def get_experiment_status(status_counts: Mapping[str, int]) -> str:
    """The status of an experiment whose runs count `status_counts` (stored status -> runs): a run status, `mixed` or
    `idle`. A failed and a crashed run are one group, so the two read `failed`."""
    statuses = [status for status, count in status_counts.items() if count > 0]
    groups = {_get_group(status) for status in statuses}
    if not groups:
        return ExperimentStatus.IDLE.value
    if len(groups) > 1:
        return ExperimentStatus.MIXED.value
    if len(statuses) == 1:
        return str(statuses[0])
    return _SHARED_STATUSES[RunStatusGroup(groups.pop())].value


def get_experiment_status_word(status: str) -> str:
    """The word people read for `get_experiment_status`."""
    try:
        return EXPERIMENT_STATUS_WORDS[ExperimentStatus(status)]
    except (KeyError, ValueError):
        return get_run_status_word(status)
