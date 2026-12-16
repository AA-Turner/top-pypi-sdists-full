# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Dict, Iterable, Optional
from typing_extensions import Literal, Required, TypedDict

__all__ = [
    "TrajectoryCreateParams",
    "Trajectory",
    "TrajectoryRolloutContext",
    "TrajectoryRolloutContextModelsRunRef",
    "TrajectoryRolloutContextTraceRef",
]


class TrajectoryCreateParams(TypedDict, total=False):
    namespace: str
    """Namespace that assigned the scope reference."""

    scope_id: str
    """For wandb, use the internal W&B project ID.

    Resolve an entity/project path with GET /v1/namespaces/wandb/projects/resolve.
    Percent-encode reserved characters so the reference occupies one URL path
    segment. Only printable ASCII is accepted.
    """

    trajectories: Required[Iterable[Trajectory]]


class TrajectoryRolloutContextModelsRunRef(TypedDict, total=False):
    """Canonical Models run identity and original training step.

    Omitted and null values are equivalent.
    """

    entity: Required[str]
    """Raw identifier segment.

    No leading or trailing whitespace, control characters, the names . and .., or
    any of / \\  ? # : @ %.
    """

    project: Required[str]
    """Raw identifier segment.

    No leading or trailing whitespace, control characters, the names . and .., or
    any of / \\  ? # : @ %.
    """

    run_id: Required[str]
    """Raw identifier segment.

    No leading or trailing whitespace, control characters, the names . and .., or
    any of / \\  ? # : @ %.
    """

    training_step: Optional[int]
    """Original nonnegative training step.

    Zero is a valid step. Absent when not supplied.
    """


class TrajectoryRolloutContextTraceRef(TypedDict, total=False):
    """An immutable reference to a completed trace.

    Omitted and null values are equivalent. CES does not fetch the trace.
    """

    call_id: Required[str]
    """Weave call ID. Trace access still requires authorization in Weave."""

    entity: Required[str]
    """Raw identifier segment.

    No leading or trailing whitespace, control characters, the names . and .., or
    any of / \\  ? # : @ %.
    """

    kind: Required[Literal["weave_call"]]

    project: Required[str]
    """Raw identifier segment.

    No leading or trailing whitespace, control characters, the names . and .., or
    any of / \\  ? # : @ %.
    """


class TrajectoryRolloutContext(TypedDict, total=False):
    """Immutable agent workflow role and provenance.

    Omit or send null for an unclassified legacy trajectory.
    """

    client_record_key: Required[str]
    """Caller correlation key. CES does not enforce uniqueness."""

    role: Required[Literal["evaluated_rollout", "child_agent", "judge"]]

    evaluated_trajectory_id: Optional[str]
    """Required only for a judge.

    A published evaluated rollout in this Dataset with the same root Case.
    """

    models_run_ref: TrajectoryRolloutContextModelsRunRef
    """Canonical Models run identity and original training step.

    Omitted and null values are equivalent.
    """

    trace_ref: TrajectoryRolloutContextTraceRef
    """An immutable reference to a completed trace.

    Omitted and null values are equivalent. CES does not fetch the trace.
    """


class Trajectory(TypedDict, total=False):
    name: Required[str]
    """Display name. It need not be unique."""

    root_case_id: Required[str]
    """Case the trajectory starts from.

    It must be a published case of the same dataset. Several trajectories can share
    a root.
    """

    attributes: Dict[str, object]
    """Immutable attempt metadata object of at most 16384 canonical JSON bytes."""

    parent_trajectory_id: Optional[str]
    """Published trajectory of the same dataset to nest this trajectory under.

    Omit or send null for a top-level trajectory.
    """

    rollout_context: TrajectoryRolloutContext
    """Immutable agent workflow role and provenance.

    Omit or send null for an unclassified legacy trajectory.
    """

    variant: Optional[str]
    """Immutable attempt variant, independent of the root case variant.

    Must not have leading or trailing whitespace.
    """
