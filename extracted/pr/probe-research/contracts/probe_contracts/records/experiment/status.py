"""An experiment's status, worked out from its runs: the one status they share, else mixed; idle with none.

Standard library only."""

from __future__ import annotations

from collections.abc import Mapping

from ...compat import StrEnum
from ..run.status import (
    RUN_STATUS_GROUP_WORDS,
    RunStatus,
    RunStatusGroup,
    count_run_groups,
    get_run_status_group,
    get_run_status_word,
)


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

#: `quiet_counts` as an answer's field, wherever an experiment's or a stage's runs are counted.
QUIET_COUNTS_DESCRIPTION = (
    "Of its runs that are stored as `failed` or `crashed`, those that went quiet instead of failing, per `silence_reason`. "
    "Any count of failed runs beside it holds them too."
)

#: The run status that stands for a group more than one stored status can be in.
_SHARED_STATUSES: Mapping[str, RunStatus] = {
    RunStatusGroup.FAILED: RunStatus.FAILED,
    RunStatusGroup.NO_DATA: RunStatus.CRASHED,
    RunStatusGroup.STOPPED: RunStatus.CANCELED,
}


def get_experiment_status(status_counts: Mapping[str, int], quiet_counts: Mapping[str, int] | None = None) -> str:
    """The status of an experiment whose runs count `status_counts` (stored status -> runs) and, of those, `quiet_counts`
    (silence reason -> runs): a run status, `mixed` or `idle`. A failed and a crashed run are one group, so the two read
    `failed`; runs that all read "No data" are `crashed`."""
    return get_status_from_groups(status_counts, count_run_groups(status_counts, quiet_counts))


def get_status_from_groups(status_counts: Mapping[str, int], groups: Mapping[str, int]) -> str:
    """Use the groups already counted for a breakdown, keeping the original status when all runs agree."""
    if not groups:
        return ExperimentStatus.IDLE.value
    if len(groups) > 1:
        return ExperimentStatus.MIXED.value
    [group] = groups
    statuses = [status for status, count in status_counts.items() if count > 0]
    if len(statuses) == 1 and group == (get_run_status_group(statuses[0]) or statuses[0]):
        return str(statuses[0])
    return _SHARED_STATUSES[group].value


def get_experiment_status_word(status: str, quiet_counts: Mapping[str, int] | None = None) -> str:
    """The word people read for `get_experiment_status`, given the same `quiet_counts`."""
    if status == ExperimentStatus.CRASHED and any((quiet_counts or {}).values()):
        return RUN_STATUS_GROUP_WORDS[RunStatusGroup.NO_DATA]
    try:
        return EXPERIMENT_STATUS_WORDS[ExperimentStatus(status)]
    except (KeyError, ValueError):
        return get_run_status_word(status)
