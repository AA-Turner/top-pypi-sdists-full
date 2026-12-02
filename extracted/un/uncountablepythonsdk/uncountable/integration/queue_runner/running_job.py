from dataclasses import dataclass
from enum import StrEnum

from uncountable.integration.queue_runner.job_process import JobProcess


class RunningJobState(StrEnum):
    RUNNING = "running"
    EXITED = "exited"
    CANCELLED = "cancelled"


@dataclass(kw_only=True)
class RunningJob:
    job_process: JobProcess
    state: RunningJobState
