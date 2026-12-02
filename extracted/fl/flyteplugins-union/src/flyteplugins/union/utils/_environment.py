"""Display names of an environment's enum states, shared by ``remote.Environment`` and the CLI.

Nothing here imports ``flyteplugins.union.remote``.
"""

from __future__ import annotations

from flyteplugins.union.internal.environment.payload_pb2 import (
    EnvironmentActionAssignmentState,
    EnvironmentClusterState,
    EnvironmentState,
    WorkerState,
)


def _enum_short_name(enum_type, value: int, prefix: str) -> str:
    """``ENVIRONMENT_STATE_READY`` -> ``READY``; unknown values (newer server) print as their number."""
    try:
        return enum_type.Name(value).removeprefix(prefix)
    except ValueError:
        return str(value)


def environment_state_name(value: int) -> str:
    return _enum_short_name(EnvironmentState, value, "ENVIRONMENT_STATE_")


def cluster_state_name(value: int) -> str:
    return _enum_short_name(EnvironmentClusterState, value, "ENVIRONMENT_CLUSTER_STATE_")


def worker_state_name(value: int) -> str:
    return _enum_short_name(WorkerState, value, "WORKER_STATE_")


def assignment_state_name(value: int) -> str:
    return _enum_short_name(EnvironmentActionAssignmentState, value, "ENVIRONMENT_ACTION_ASSIGNMENT_STATE_")
