# Python internals
from enum import StrEnum


class TJobObjectInputEntityTypeType0(StrEnum):
    DATASET = "dataset"
    JOB = "job"
    JOB_RUN = "job-run"
    JOB_RUNS = "job-runs"
    PIPELINE = "pipeline"
    WORKSPACE = "workspace"

    def __str__(self) -> str:
        return str(self.value)
