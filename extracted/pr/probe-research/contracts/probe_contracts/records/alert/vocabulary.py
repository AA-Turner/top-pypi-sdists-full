"""What an alert tells of, and what it is about."""

from __future__ import annotations

from ...compat import StrEnum


class AlertKind(StrEnum):
    """What happened. The one list: detectors, rules, emails, agents and subscriptions all name a kind from here."""

    # A run's end.
    RUN_FAILED = "run_failed"  # failed or crashed
    RUN_INTERRUPTED = "run_interrupted"  # a process of it died, the run may go on
    RUN_FINISHED = "run_finished"
    # What a detector found in a run: the kinds of `run_findings`.
    NAN_INF = "nan_inf"
    OUT_OF_RANGE = "out_of_range"
    LOSS_SPIKE = "loss_spike"
    LOSS_PLATEAU = "loss_plateau"
    TRAIN_EVAL_DIVERGENCE = "train_eval_divergence"
    LR_GLITCH = "lr_glitch"
    GRAD_NORM_EXPLOSION = "grad_norm_explosion"
    STEP_TIME_REGRESSION = "step_time_regression"
    SILENT_GAP = "silent_gap"
    GPU_THERMAL = "gpu_thermal"
    GPU_COLD = "gpu_cold"
    GPU_MEMORY_CREEP = "gpu_memory_creep"
    HOST_MEMORY_PRESSURE = "host_memory_pressure"
    GPU_IDLE = "gpu_idle"  # every GPU of one run; a machine's are NODE_IDLE and GPUS_IDLE
    MEMORY_LIMIT = "memory_limit"
    OOM_KILL = "oom_kill"
    DISK_FILLING = "disk_filling"
    KILLED_BY_SIGNAL = "killed_by_signal"
    PROGRESS_STALLED = "progress_stalled"
    WRITER_LOST = "writer_lost"
    # A run's uploads and what it left behind.
    UPLOADS_SIGNED_OUT = "uploads_signed_out"
    UPLOADS_ACCESS_ENDING = "uploads_access_ending"
    SAMPLES_HUNG = "samples_hung"
    UNLINKED_JOB = "unlinked_job"
    FILES_WITHHELD = "files_withheld"
    CODE_NOT_TRACKED = "code_not_tracked"
    # A machine.
    NODE_SILENT = "node_silent"
    NODE_RESTARTED = "node_restarted"
    NODE_STOPPED = "node_stopped"  # it said goodbye: only on record, told in a run's email
    NODE_GPU_LOST = "node_gpu_lost"
    NODE_DISK_LOW = "node_disk_low"
    NODE_OOM_KILL = "node_oom_kill"
    NODE_JOB_ENDED = "node_job_ended"  # its scheduler ended a job: evicted, preempted, out of time
    NODE_IDLE = "node_idle"
    GPUS_IDLE = "gpus_idle"
    BURST_NODE_IDLE = "burst_node_idle"
    GPUS_STALLED = "gpus_stalled"
    # A coding-agent session.
    SESSION_IDLE = "session_idle"
    SESSION_CRASHED = "session_crashed"
    # The team's plan.
    CREDITS_100 = "credits_100"
    EXTRA_LIMIT = "extra_limit"
    STORAGE_100 = "storage_100"
    PAYMENT_FAILED = "payment_failed"
    PLAN_ENDING = "plan_ending"
    STORAGE_LOCKED = "storage_locked"
    # A research thread.
    THREAD_UPDATED = "thread_updated"  # a comment, a status or who is assigned


class SubjectKind(StrEnum):
    """What an alert is about; it decides who may read it."""

    RUN = "run"
    NODE = "node"
    SESSION = "session"
    PROJECT = "project"
    TEAM = "team"
    THREAD = "thread"  # a project's research thread
