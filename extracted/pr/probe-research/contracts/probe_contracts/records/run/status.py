"""A run's status: the stored word, the word people read, its group, and the sets every rule about runs uses.

Standard library only. A new status is added here and nowhere else."""

from __future__ import annotations

from collections.abc import Mapping

from ...compat import StrEnum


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
    """The seven statuses people see. A crashed run reads "Failed": the reason says it lost contact."""

    QUEUED = "queued"
    PENDING = "pending"
    LIVE = "live"
    COMPLETED = "completed"
    FAILED = "failed"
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
    RunStatusGroup.STOPPED: "Stopped",
    RunStatusGroup.PAUSED: "Paused",
}

#: The run is over: nothing will beat, and its page says how it ended.
ENDED_RUN_STATUSES = frozenset({RunStatus.COMPLETED, RunStatus.FAILED, RunStatus.CRASHED, RunStatus.CANCELED, RunStatus.UNTRACKED})
#: The run ended badly. A crash is a failure whose process never said goodbye.
FAILED_RUN_STATUSES = frozenset({RunStatus.FAILED, RunStatus.CRASHED})
#: The statuses of a run whose process is there: it beats, takes commands, and is ended by the same doors (D23).
OPEN_RUN_STATUSES = frozenset({RunStatus.LIVE, RunStatus.PAUSED})
#: The statuses a run may read "waiting again" in (`runs.waiting_again_since`, 0625): its job, put back on the queue
#: by a release, left it open (SkyPilot) or closed on SIGTERM (`failed`) or by the reaper (`crashed`). Any other end
#: (a person's close, the queue's) outranks the flag.
WAITING_AGAIN_STATUSES = frozenset({*OPEN_RUN_STATUSES, RunStatus.FAILED, RunStatus.CRASHED})
#: What such a run reads instead of its status.
WAITING_AGAIN_WORD = "Waiting again"


def get_run_status_word(status: str, *, is_waiting_again: bool = False) -> str:
    """The word people read for a stored status. A newer server's status this copy does not know reads as stored.
    `is_waiting_again`: the run's `waiting_again_since` is set; a status that outranks it keeps its own word."""
    if is_waiting_again and status in WAITING_AGAIN_STATUSES:
        return WAITING_AGAIN_WORD
    try:
        return RUN_STATUS_GROUP_WORDS[RUN_STATUS_GROUPS[RunStatus(status)]]
    except ValueError:
        return status.strip() or "Unknown"
