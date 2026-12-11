from asyncio import Queue, Task
from dataclasses import dataclass
from typing import Literal, assert_never

from uncountable.types import queued_job_t

ListenQueue = Queue[queued_job_t.QueuedJob]
ResultQueue = Queue[queued_job_t.QueuedJobResult]
ResultTask = Task[queued_job_t.QueuedJobResult]

RESTART_EXIT_CODE = 147

QUEUE_RUNNER_SHUTDOWN_TIMEOUT_SECS = 30
JOB_PROCESS_SHUTDOWN_MARGIN_SECS = 5
JOB_PROCESS_SHUTDOWN_TIMEOUT_SECS = (
    QUEUE_RUNNER_SHUTDOWN_TIMEOUT_SECS - JOB_PROCESS_SHUTDOWN_MARGIN_SECS
)


@dataclass(frozen=True, kw_only=True)
class IncludedJobRefNameSelection:
    job_ref_names: frozenset[str]
    kind: Literal["included"] = "included"


@dataclass(frozen=True, kw_only=True)
class ExcludedJobRefNameSelection:
    job_ref_names: frozenset[str]
    kind: Literal["excluded"] = "excluded"


JobRefNameSelection = IncludedJobRefNameSelection | ExcludedJobRefNameSelection


def is_job_ref_name_selected(
    *, job_ref_name_selection: JobRefNameSelection, job_ref_name: str
) -> bool:
    match job_ref_name_selection.kind:
        case "included":
            return job_ref_name in job_ref_name_selection.job_ref_names
        case "excluded":
            return job_ref_name not in job_ref_name_selection.job_ref_names
        case _:
            assert_never(job_ref_name_selection.kind)
