# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from typing import Dict, List, Optional
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = [
    "TrajectorySearchResponse",
    "Trajectory",
    "TrajectoryRolloutContext",
    "TrajectoryRolloutContextModelsRunRef",
    "TrajectoryRolloutContextTraceRef",
]


class TrajectoryRolloutContextModelsRunRef(BaseModel):
    """Canonical Models run identity and original training step.

    Omitted and null values are equivalent.
    """

    entity: str
    """Raw identifier segment.

    No leading or trailing whitespace, control characters, the names . and .., or
    any of / \\  ? # : @ %.
    """

    project: str
    """Raw identifier segment.

    No leading or trailing whitespace, control characters, the names . and .., or
    any of / \\  ? # : @ %.
    """

    run_id: str
    """Raw identifier segment.

    No leading or trailing whitespace, control characters, the names . and .., or
    any of / \\  ? # : @ %.
    """

    training_step: Optional[int] = None
    """Original nonnegative training step.

    Zero is a valid step. Absent when not supplied.
    """


class TrajectoryRolloutContextTraceRef(BaseModel):
    """An immutable reference to a completed trace.

    Omitted and null values are equivalent. CES does not fetch the trace.
    """

    call_id: str
    """Weave call ID. Trace access still requires authorization in Weave."""

    entity: str
    """Raw identifier segment.

    No leading or trailing whitespace, control characters, the names . and .., or
    any of / \\  ? # : @ %.
    """

    kind: Literal["weave_call"]

    project: str
    """Raw identifier segment.

    No leading or trailing whitespace, control characters, the names . and .., or
    any of / \\  ? # : @ %.
    """


class TrajectoryRolloutContext(BaseModel):
    """Null for an unclassified legacy trajectory."""

    client_record_key: str
    """Caller correlation key. CES does not enforce uniqueness."""

    role: Literal["evaluated_rollout", "child_agent", "judge"]

    evaluated_trajectory_id: Optional[str] = None
    """Required only for a judge.

    A published evaluated rollout in this Dataset with the same root Case.
    """

    models_run_ref: Optional[TrajectoryRolloutContextModelsRunRef] = None
    """Canonical Models run identity and original training step.

    Omitted and null values are equivalent.
    """

    trace_ref: Optional[TrajectoryRolloutContextTraceRef] = None
    """An immutable reference to a completed trace.

    Omitted and null values are equivalent. CES does not fetch the trace.
    """


class Trajectory(BaseModel):
    attributes: Dict[str, object]

    commit_id: int

    dataset_id: str

    depth: int
    """0 for a top-level trajectory, otherwise one more than its parent's."""

    name: str

    parent_trajectory_id: Optional[str] = None
    """Null for a top-level trajectory."""

    rollout_context: Optional[TrajectoryRolloutContext] = None
    """Null for an unclassified legacy trajectory."""

    root_case_id: str

    trajectory_id: str

    variant: Optional[str] = None


class TrajectorySearchResponse(BaseModel):
    trajectories: List[Trajectory]

    next_cursor: Optional[str] = None
