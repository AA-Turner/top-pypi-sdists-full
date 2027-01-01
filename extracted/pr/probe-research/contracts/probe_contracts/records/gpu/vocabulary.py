"""Gpu names shared across Probe."""

from __future__ import annotations

from ...compat import StrEnum


class OccupantKind(StrEnum):
    """A process seen on the GPU, or a GPU the kubelet assigned to a pod (from P1)."""

    PROCESS = "process"
    ALLOCATION = "allocation"


class WorkloadKind(StrEnum):
    TRAINING = "training"
    INFERENCE = "inference"
    NOTEBOOK = "notebook"
    EVAL = "eval"
    UNTRACKED = "untracked"
    UNKNOWN = "unknown"


class MatchRule(StrEnum):
    """Which join rule tied an occupant to a run, strongest first (spec: Detecting jobs)."""

    ENVIRON = "environ"
    REGISTRY = "registry"
    GPU_UUID = "gpu_uuid"
    POD = "pod"
    CONTAINER = "container"
    SLURM = "slurm"
    #: The process's RAY_JOB_ID is the hex job id of a Ray job a queue reader listed, and that job names the run.
    RAY = "ray"
    NONE = "none"


class StintEndReason(StrEnum):
    EXITED = "exited"
    MACHINE_GONE = "machine_gone"
    MACHINE_RELEASED = "machine_released"
    #: The GPU fell off the bus (Xid 79): the daemon named it in `health.lost_gpus` (conformance F-18).
    GPU_LOST = "gpu_lost"
    #: No longer written: older stints whose run ended while their machine was quiet (0557).
    RUN_ENDED = "run_ended"
