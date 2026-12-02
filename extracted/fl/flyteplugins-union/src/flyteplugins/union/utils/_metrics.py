"""The execution metrics' short names, shared by ``remote.Metrics`` and ``flyte get metrics``.

``flyte get metrics`` offers these as choices when the command is defined, so
nothing here imports ``flyteplugins.union.remote``.
"""

from __future__ import annotations

from flyteplugins.union.internal.clouddataproxy import payload_pb2 as dataproxy_pb2

METRIC_PREFIX = "EXECUTION_METRIC_"

#: Short metric name (e.g. ``cpu_utilization``) -> ``ExecutionMetric`` enum value.
METRIC_NAMES: dict[str, int] = {
    name[len(METRIC_PREFIX) :].lower(): value
    for name, value in dataproxy_pb2.ExecutionMetric.items()
    if value != dataproxy_pb2.EXECUTION_METRIC_UNSPECIFIED
}
