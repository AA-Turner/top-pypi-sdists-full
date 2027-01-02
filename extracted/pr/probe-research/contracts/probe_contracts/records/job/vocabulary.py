"""Where a queued job is and how a machine job ended."""

from __future__ import annotations

from collections.abc import Mapping

from ...compat import StrEnum


class JobPhase(StrEnum):
    """Where a queued job is, in the one vocabulary every scheduler maps onto."""

    #: In the queue, not started: its run reads `pending`.
    WAITING = "waiting"
    #: Got its resources; its run turns `running` at the job's first attach, not here.
    STARTED = "started"
    #: Cancelled by a person or the scheduler: a run that has not attached ends `canceled`.
    CANCELED = "canceled"
    #: Failed on the scheduler's side (a setup that failed, a job that can never fit): a run that has not
    #: attached ends `failed` (A17). After the attach the SDK owns the run's end.
    FAILED = "failed"
    #: Finished well on the scheduler's side (SUCCEEDED, COMPLETED): a run that has not attached ends `completed`
    #: (T20: its code never called Probe). After the attach the SDK owns the run's end.
    ENDED = "ended"
    #: A word this variant does not know, or an end that may come back (a preempted Slurm job is requeued under
    #: the same id): recorded, never acted on; the reaper judges a run that never attached.
    UNKNOWN = "unknown"


class JobEndKind(StrEnum):
    """How a job on a machine ended. One the machine took with it has `SilenceReason`'s word for what ended the machine."""

    FINISHED = "finished"
    FAILED = "failed"
    OUT_OF_RAM = "out_of_ram"
    #: A signal, for no reason anyone gave.
    KILLED = "killed"
    EVICTED = "evicted"
    TIME_LIMIT = "time_limit"
    PREEMPTED = "preempted"
    #: This attempt is over; the job starts again as another.
    REQUEUED = "requeued"
    CANCELED = "canceled"
    MACHINE_FAILED = "machine_failed"
    #: Its cloud took the machine back.
    TAKEN_BACK = "taken_back"
    MACHINE_SHUT_DOWN = "machine_shut_down"
    MACHINE_RESTARTED = "machine_restarted"
    #: The scheduler's own word, shown as typed.
    OTHER = "other"
    UNKNOWN = "unknown"


JOB_END_WORDS: Mapping[JobEndKind, str] = {
    JobEndKind.FINISHED: "Completed",
    JobEndKind.FAILED: "Failed",
    JobEndKind.OUT_OF_RAM: "Out of memory",
    JobEndKind.KILLED: "Killed",
    JobEndKind.EVICTED: "Evicted",
    JobEndKind.TIME_LIMIT: "Time limit",
    JobEndKind.PREEMPTED: "Preempted",
    JobEndKind.REQUEUED: "Requeued",
    JobEndKind.CANCELED: "Canceled",
    JobEndKind.MACHINE_FAILED: "Machine failed",
    JobEndKind.TAKEN_BACK: "Preempted",  # as a run's (`SILENCE_REASON_WORDS`)
    JobEndKind.MACHINE_SHUT_DOWN: "Shut down",
    JobEndKind.MACHINE_RESTARTED: "Restarted",
    JobEndKind.OTHER: "Stopped",
    JobEndKind.UNKNOWN: "Unknown",
}


class JobScope(StrEnum):
    """What one job is on this machine."""

    CONTAINER = "container"
    POD = "pod"
    SLURM = "slurm"
    PROCESS_TREE = "process_tree"


class JobEndSource(StrEnum):
    """Who saw the job end (D28)."""

    KUBERNETES = "kubernetes"
    SLURM = "slurm"
    KERNEL = "kernel"
    #: Pod mode: probe-node is the job's parent.
    WRAPPER = "wrapper"
