"""A run's status: the stored word, the word people read, its group, and the sets every rule about runs uses.

Standard library only. A new status is added here and nowhere else."""

from __future__ import annotations

from collections.abc import Mapping

from ...compat import StrEnum
from .silence import SilenceReason


class WriterObserver(StrEnum):
    """The process still present to report a writer leaving."""

    MACHINE_AGENT = "machine_agent"
    OUTPUT_HELPER = "output_helper"


class RunStatus(StrEnum):
    CREATED = "created"
    #: D23: its job waits in a cluster queue (Slurm, Kubernetes, SkyPilot) that a node daemon reads; set only by
    #: that read (app/compute/queues), left at the job's first attach. Old clients get 'created' (presentation.py).
    PENDING = "pending"
    #: Started and open. The v1 protocol and database keep their original spelling.
    LIVE = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CRASHED = "crashed"
    CANCELED = "canceled"
    # 0519 (D23): held at a step boundary by a `pause` command, process and GPUs kept, beating; `resume` goes on.
    # A paused process still reports. Old clients read its previous 'running' value (presentation.py).
    PAUSED = "paused"
    # 0106: never owned (no heartbeat ever), so nothing is known to have failed. Terminal like 'crashed';
    # old clients get 'crashed' (app/runs/service.py presentable_run_status). contracts/DESIGN.md.
    UNTRACKED = "untracked"


class RunStatusGroup(StrEnum):
    """The eight statuses people see. A crashed run reads "Failed", unless Probe closed it because it went quiet
    (`SILENCE_REASON_GROUPS`)."""

    QUEUED = "queued"
    PENDING = "pending"
    LIVE = "live"
    COMPLETED = "completed"
    FAILED = "failed"
    #: It went quiet and nothing proves that it ended.
    NO_DATA = "no_data"
    STOPPED = "stopped"
    PAUSED = "paused"


RUN_STATUS_GROUPS: Mapping[RunStatus, RunStatusGroup] = {
    # Registered, not yet on a cluster.
    RunStatus.CREATED: RunStatusGroup.QUEUED,
    RunStatus.PENDING: RunStatusGroup.PENDING,
    RunStatus.LIVE: RunStatusGroup.LIVE,
    RunStatus.COMPLETED: RunStatusGroup.COMPLETED,
    RunStatus.FAILED: RunStatusGroup.FAILED,
    RunStatus.CRASHED: RunStatusGroup.FAILED,
    RunStatus.CANCELED: RunStatusGroup.STOPPED,
    # Never checked in: nothing failed, it stopped being tracked.
    RunStatus.UNTRACKED: RunStatusGroup.STOPPED,
    RunStatus.PAUSED: RunStatusGroup.PAUSED,
}

RUN_STATUS_GROUP_WORDS: Mapping[RunStatusGroup, str] = {
    RunStatusGroup.QUEUED: "Queued",
    RunStatusGroup.PENDING: "Pending",
    RunStatusGroup.LIVE: "Live",
    RunStatusGroup.COMPLETED: "Completed",
    RunStatusGroup.FAILED: "Failed",
    RunStatusGroup.NO_DATA: "No data",
    RunStatusGroup.STOPPED: "Stopped",
    RunStatusGroup.PAUSED: "Paused",
}

#: The run is over: nothing will beat, and its page says how it ended.
ENDED_RUN_STATUSES = frozenset({RunStatus.COMPLETED, RunStatus.FAILED, RunStatus.CRASHED, RunStatus.CANCELED, RunStatus.UNTRACKED})
#: The run ended badly. A crash is a failure whose process never said goodbye.
FAILED_RUN_STATUSES = frozenset({RunStatus.FAILED, RunStatus.CRASHED})
#: The group of a run that ended badly by going quiet (`runs.silence_reason`), instead of "Failed".
SILENCE_REASON_GROUPS: Mapping[SilenceReason, RunStatusGroup] = {
    SilenceReason.MACHINE_RELEASED: RunStatusGroup.STOPPED,
    SilenceReason.TAKEN_BACK: RunStatusGroup.STOPPED,
    SilenceReason.MACHINE_SHUT_DOWN: RunStatusGroup.STOPPED,
    SilenceReason.MACHINE_RESTARTED: RunStatusGroup.STOPPED,
    SilenceReason.PROCESS_EXITED: RunStatusGroup.STOPPED,
    SilenceReason.STILL_RUNNING: RunStatusGroup.NO_DATA,
    SilenceReason.MACHINE_QUIET_TOO: RunStatusGroup.NO_DATA,
    SilenceReason.LEFT_GPU: RunStatusGroup.NO_DATA,
    SilenceReason.POD_UNSEEN: RunStatusGroup.NO_DATA,
    SilenceReason.UNKNOWN: RunStatusGroup.NO_DATA,
}
#: The reasons with a word of their own; any other reads its group's.
SILENCE_REASON_WORDS: Mapping[SilenceReason, str] = {SilenceReason.TAKEN_BACK: "Preempted"}
#: The statuses of a run whose process is there: it beats, takes commands, and is ended by the same doors (D23).
OPEN_RUN_STATUSES = frozenset({RunStatus.LIVE, RunStatus.PAUSED})
#: The statuses a run may read "waiting again" in (`runs.waiting_again_since`, 0625): its job, put back on the queue
#: by a release, left it open (SkyPilot) or closed on SIGTERM (`failed`) or by the reaper (`crashed`). Any other end
#: (a person's close, the queue's) outranks the flag.
WAITING_AGAIN_STATUSES = frozenset({*OPEN_RUN_STATUSES, RunStatus.FAILED, RunStatus.CRASHED})
#: What such a run reads instead of its status.
WAITING_AGAIN_WORD = "Waiting again"


def get_shown_silence_reason(status: str, silence_reason: str | None) -> SilenceReason | None:
    """Why the run went quiet, for a run that ended badly; None for any other, whatever is stored. A reason this copy
    does not know reads as `unknown`."""
    if silence_reason is None or status not in FAILED_RUN_STATUSES:
        return None
    try:
        return SilenceReason(silence_reason)
    except ValueError:
        return SilenceReason.UNKNOWN


def get_run_status_group(status: str, *, silence_reason: str | None = None) -> RunStatusGroup | None:
    """The group filters, sorting and counts use; None for a status this copy does not know."""
    if (reason := get_shown_silence_reason(status, silence_reason)) is not None:
        return SILENCE_REASON_GROUPS[reason]
    try:
        return RUN_STATUS_GROUPS[RunStatus(status)]
    except ValueError:
        return None


def get_run_status_word(status: str, *, is_waiting_again: bool = False, silence_reason: str | None = None) -> str:
    """The word people read for a stored status. A newer server's status this copy does not know reads as stored.
    `is_waiting_again`: the run's `waiting_again_since` is set; a status that outranks it keeps its own word.
    `silence_reason`: the run's, as stored."""
    if is_waiting_again and status in WAITING_AGAIN_STATUSES:
        return WAITING_AGAIN_WORD
    reason = get_shown_silence_reason(status, silence_reason)
    if reason is not None and reason in SILENCE_REASON_WORDS:
        return SILENCE_REASON_WORDS[reason]
    group = get_run_status_group(status, silence_reason=silence_reason)
    return RUN_STATUS_GROUP_WORDS[group] if group else status.strip() or "Unknown"


def count_run_groups(status_counts: Mapping[str, int], quiet_counts: Mapping[str, int] | None = None) -> dict[str, int]:
    """Runs per group, only groups that have one. `status_counts`: runs per stored status, the quiet ones too.
    `quiet_counts`: the quiet ones again, per silence reason. A status this copy does not know is a group of its own."""
    counts: dict[str, int] = {}
    for status, count in status_counts.items():
        group: str = get_run_status_group(status) or status
        counts[group] = counts.get(group, 0) + count
    for reason, count in (quiet_counts or {}).items():
        # Read apart from the totals: a run closed between the two reads must not take a count below zero.
        moved = min(count, counts.get(RunStatusGroup.FAILED, 0))
        group = get_run_status_group(RunStatus.CRASHED, silence_reason=reason) or RunStatusGroup.NO_DATA
        counts[RunStatusGroup.FAILED] = counts.get(RunStatusGroup.FAILED, 0) - moved
        counts[group] = counts.get(group, 0) + moved
    return {str(group): count for group, count in counts.items() if count > 0}
