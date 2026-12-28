"""Job readings: one GPU job on a machine (container, pod, Slurm job or process tree), its use and how it ended."""

from __future__ import annotations

from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from ..compat import StrEnum
from .text import NoNul

MAX_JOBS_PER_REPORT = 128
MAX_JOB_KEY_CHARS = 160
MAX_JOB_GPU_PIDS = 64
MAX_JOB_END_REASON_CHARS = 64
#: In `health.open_breakers`: a job missing from `jobs` may still run (a reader failed, the report was full, or a
#: GPU has not listed its processes since probe-node started).
JOBS_INCOMPLETE_BREAKER = "jobs_incomplete"
#: In `health.open_breakers`: a process missing from `gpus` may still run (a GPU has not listed its own since probe-node
#: started).
OCCUPANTS_INCOMPLETE_BREAKER = "occupants_incomplete"

#: A byte count that fits Postgres BIGINT.
Bytes = Annotated[int, Field(ge=0, le=2**63 - 1)]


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


class JobEnd(BaseModel):
    """How a job ended. No code and no signal means nobody saw it: unknown, never success."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    ended_at: AwareDatetime
    exit_code: int | None = Field(default=None, ge=0, le=255)
    exit_signal: Annotated[str, Field(min_length=1, max_length=16), NoNul] | None = None
    #: The scheduler's own word (`OOMKilled`, `TIMEOUT`).
    reason: Annotated[str, Field(min_length=1, max_length=MAX_JOB_END_REASON_CHARS), NoNul] | None = None
    source: JobEndSource


class JobReading(BaseModel):
    """One job now. A reading the machine cannot give is left out, never 0. An ended job is resent with its `end`
    until a report carrying it is accepted."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    #: `<scope>:<id>`, the same for the job's whole life; also its curves' `dims["job"]`.
    key: Annotated[str, Field(min_length=1, max_length=MAX_JOB_KEY_CHARS), NoNul]
    scope: JobScope
    container_id: Annotated[str, Field(max_length=128), NoNul] | None = None
    pod_uid: Annotated[str, Field(max_length=64), NoNul] | None = None
    slurm_job_id: Annotated[str, Field(max_length=64), NoNul] | None = None
    #: The process tree's root: pid + start ticks = process identity.
    root_pid: int | None = Field(default=None, ge=1, le=2**63 - 1)
    root_start_ticks: int | None = Field(default=None, ge=0, le=2**63 - 1)
    #: The job's processes on a GPU, as `OccupantEvidence.pid`.
    gpu_pids: list[Annotated[int, Field(ge=1)]] = Field(
        default_factory=list, max_length=MAX_JOB_GPU_PIDS
    )
    started_at: AwareDatetime | None = None
    memory_bytes: Bytes | None = None
    memory_peak_bytes: Bytes | None = None
    memory_limit_bytes: Bytes | None = None
    cpu_limit_cores: float | None = Field(default=None, ge=0)
    #: The job's GPU share was worked out from its GPU memory, not measured.
    is_gpu_share_estimated: bool = False
    end: JobEnd | None = None
