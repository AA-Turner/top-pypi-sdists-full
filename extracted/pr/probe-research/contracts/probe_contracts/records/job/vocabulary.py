"""Where a queued job is."""

from __future__ import annotations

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
