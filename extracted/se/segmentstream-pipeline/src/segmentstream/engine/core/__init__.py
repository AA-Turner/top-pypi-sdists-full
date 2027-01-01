"""Pure orchestration core: no I/O, no wall clock, time enters only as values.

- :mod:`._retry`: :class:`RetryPolicy` (exponential backoff with full jitter) and the
  deterministic :func:`retry_jitter`.
- :mod:`._calendar`: :class:`DailyCalendar`, the daily partition calendar of an asset.
- :mod:`._graph`: :class:`Graph`, the engine's view of a deployment's assets, checks and jobs,
  built from a pipeline manifest by :func:`graph_from_manifest`.
- :mod:`._plan`: :func:`plan`, which turns a graph and a selection into a step DAG
  (:class:`Plan`), chunked per asset by its backfill policy; :func:`split` divides a selection
  that would exceed a run's step budget.
- :mod:`._run`: :class:`Run`, the event-sourced state machine of one run, and its snapshot;
  :class:`CheckResult`, the bounded answer a check step's success carries.
"""

from segmentstream.engine.core._calendar import DailyCalendar
from segmentstream.engine.core._graph import (
    Asset,
    Backfill,
    Check,
    Graph,
    GraphError,
    Job,
    graph_from_manifest,
)
from segmentstream.engine.core._ids import AttemptId
from segmentstream.engine.core._plan import (
    MAX_STEPS_PER_RUN,
    DictIndex,
    Edge,
    MaterializationIndex,
    Plan,
    PlanError,
    PlanStep,
    Selection,
    plan,
    split,
    upstream_reads,
)
from segmentstream.engine.core._retry import RetryPolicy, retry_jitter
from segmentstream.engine.core._run import (
    CHECK_SEVERITIES,
    MAX_CHECK_DESCRIPTION_CHARS,
    MAX_CHECK_METADATA_BYTES,
    MAX_ERROR_CHARS,
    CancelRequested,
    CheckResult,
    Command,
    Emit,
    Event,
    Notify,
    Output,
    Reject,
    Rejection,
    ReplayError,
    Run,
    RunAbandoned,
    RunCreated,
    RunFinished,
    RunState,
    StepCancelled,
    StepFailed,
    StepGaveUp,
    StepReady,
    StepRetryScheduled,
    StepStarted,
    StepState,
    StepStatus,
    StepSucceeded,
    event_from_dict,
    event_to_dict,
    snapshot_seq,
)

__all__ = [
    "CHECK_SEVERITIES",
    "MAX_CHECK_DESCRIPTION_CHARS",
    "MAX_CHECK_METADATA_BYTES",
    "MAX_ERROR_CHARS",
    "MAX_STEPS_PER_RUN",
    "Asset",
    "AttemptId",
    "Backfill",
    "CancelRequested",
    "Check",
    "CheckResult",
    "Command",
    "DailyCalendar",
    "DictIndex",
    "Edge",
    "Emit",
    "Event",
    "Graph",
    "GraphError",
    "Job",
    "MaterializationIndex",
    "Notify",
    "Output",
    "Plan",
    "PlanError",
    "PlanStep",
    "Reject",
    "Rejection",
    "ReplayError",
    "RetryPolicy",
    "Run",
    "RunAbandoned",
    "RunCreated",
    "RunFinished",
    "RunState",
    "Selection",
    "StepCancelled",
    "StepFailed",
    "StepGaveUp",
    "StepReady",
    "StepRetryScheduled",
    "StepStarted",
    "StepState",
    "StepStatus",
    "StepSucceeded",
    "event_from_dict",
    "event_to_dict",
    "graph_from_manifest",
    "plan",
    "retry_jitter",
    "snapshot_seq",
    "split",
    "upstream_reads",
]
