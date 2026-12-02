from collections.abc import Sequence
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

type ResourceRange = Literal["15m", "1h", "6h", "24h"]
Timestamp = Annotated[int, Field(ge=0, le=9_007_199_254_740_991)]
FiniteValue = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class ResourceAggregate(BaseModel):
    model_config = ConfigDict(frozen=True)

    mean: FiniteValue
    min: FiniteValue
    max: FiniteValue
    covered_ms: FiniteValue
    samples: Annotated[int, Field(gt=0)]


Count = Annotated[int, Field(ge=0)]


class ResourceOom(BaseModel):
    """Out-of-memory counts over a window."""

    model_config = ConfigDict(frozen=True)

    oom_events: Count = Field(
        description="Times the workload hit its memory limit and reclaim failed. "
        "One incident counts several while a killed process exits."
    )
    oom_kills: Count = Field(
        description="Workload processes that an out-of-memory killer killed."
    )
    unkillable_exhaustion: Count = Field(
        description="Out-of-memory events in sample windows that killed no workload "
        "process: something no kill frees, such as tmpfs or shared memory, holds "
        "the memory. A sample window with a kill counts none."
    )
    system_oom_kills: Count = Field(
        description="Guest processes outside the workload, such as the volume "
        "daemon, that a VM-wide out-of-memory killer killed."
    )
    volume_daemon_restarts: Count = Field(
        description="Volume daemon restarts, out-of-memory kills included."
    )
    volume_daemon_oom_kills: Count = Field(
        description="Volume daemon restarts after an out-of-memory kill."
    )


class HostCpuUsage(BaseModel):
    """CPU time of one VM, counted on its host outside the VM: no workload, root
    included, can hide or change it."""

    model_config = ConfigDict(frozen=True)

    usage_us: Count = Field(
        description="CPU time the VM has used since the host started counting it."
    )
    epoch: str = Field(
        description="Restarts the count at zero: a resume, a restore, a memory change "
        "or a node agent restart starts a new epoch."
    )
    observed_at_ms: Timestamp


class ResourcePoint(BaseModel):
    model_config = ConfigDict(frozen=True)

    start_ms: Timestamp
    end_ms: Timestamp
    cpu_cores: ResourceAggregate | None
    memory_bytes: ResourceAggregate | None
    gap: bool = False
    oom: ResourceOom | None = Field(
        default=None, description="Null when the guest reports no OOM counters."
    )


class ResourcePage(BaseModel):
    """CPU and memory of one VM, in points at the range's resolution."""

    model_config = ConfigDict(frozen=True)

    status: Literal["available", "disabled"]
    cpu_limit_cores: FiniteValue | None
    memory_limit_bytes: Annotated[int | None, Field(ge=0)]
    gap: bool
    points: Sequence[ResourcePoint]
    host_cpu: Sequence[HostCpuUsage] = Field(
        default=(),
        description="The latest host reading of each epoch in the window, oldest "
        "first. Their sum is the CPU time used within the window's epochs; `gap` is "
        "set when older epochs were left out.",
    )
