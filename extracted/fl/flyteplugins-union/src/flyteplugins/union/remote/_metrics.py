from __future__ import annotations

import weakref
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Sequence

from connectrpc.code import Code
from connectrpc.errors import ConnectError
from flyte._initialize import ensure_client, get_client
from flyte._logging import logger
from flyte.remote import Action, ActionDetails, App, Run
from flyte.remote._client.auth._session import create_session_config
from flyte.remote._common import ToJSONMixin
from flyte.syncify import syncify
from flyteidl2.cluster import payload_pb2 as cluster_payload_pb2
from flyteidl2.common import identifier_pb2
from google.protobuf.json_format import MessageToDict

from flyteplugins.union.internal.clouddataproxy import payload_pb2 as dataproxy_pb2
from flyteplugins.union.internal.clouddataproxy.clouddataproxy_connect import CloudDataProxyServiceClient
from flyteplugins.union.remote._cluster_aware_support import _host
from flyteplugins.union.utils._metrics import METRIC_NAMES, METRIC_PREFIX


def _to_execution_metrics(metrics: Sequence[str | int] | None) -> list[int]:
    """Resolve user-supplied metric names/values to ``ExecutionMetric`` enum values.

    An empty selection is meaningful: the server then answers with its default
    metric set for the queried object.
    """
    resolved: list[int] = []
    for metric in metrics or ():
        if isinstance(metric, int):
            if metric not in dataproxy_pb2.ExecutionMetric.values():
                raise ValueError(f"Unknown ExecutionMetric value: {metric}")
            resolved.append(metric)
            continue
        key = metric.strip().lower()
        if key.startswith(METRIC_PREFIX.lower()):
            key = key[len(METRIC_PREFIX) :]
        if key not in METRIC_NAMES:
            raise ValueError(f"Unknown metric '{metric}'. Available metrics: {', '.join(sorted(METRIC_NAMES))}")
        resolved.append(METRIC_NAMES[key])
    return resolved


class _ClusterAwareDataProxyService:
    """CloudDataProxyService client that routes each call to the owning cluster's dataplane.

    Metrics are served by the dataplane that ran the pod, so a call must land on the
    cluster that owns the queried object. ``ClusterService.SelectCluster`` resolves that
    cluster's dataplane-direct endpoint from the object's identifier (action attempt or
    app); when it resolves to the control plane — zero trust off, single cluster — the
    default client reaches the same dataplane over the control-plane tunnel.

    Mirrors ``flyteplugins.union.remote._cluster_aware_support.ClusterAwareSupportService``,
    but routes by resource identifier rather than by cluster name, as the UI does.
    """

    def __init__(self, cluster_service, session_config, default_client: CloudDataProxyServiceClient):
        self._cluster_service = cluster_service
        self._session_config = session_config
        self._default_client = default_client
        # endpoint host -> the client that serves it
        self._clients: dict[str, CloudDataProxyServiceClient] = {}
        self._host = _host(session_config.endpoint)

    async def resolve(self, select_request: cluster_payload_pb2.SelectClusterRequest) -> CloudDataProxyServiceClient:
        try:
            resp = await self._cluster_service.select_cluster(select_request)
        except ConnectError as e:
            # A control plane predating resource routing rejects the request at
            # validation or reports it unimplemented; fall back to control-plane
            # routing, which serves single-cluster (non zero-trust) deployments.
            if e.code in (Code.INVALID_ARGUMENT, Code.UNIMPLEMENTED):
                logger.debug(f"SelectCluster failed ({e.code}); using the control plane")
                return self._default_client
            raise
        except Exception as e:
            raise RuntimeError(f"SelectCluster failed: {e}") from e

        endpoint = resp.cluster_endpoint
        # Compare authorities rather than whole URLs: SelectCluster echoes the incoming
        # host for the non-zero-trust fallback, so the endpoint it returns carries no
        # path even when the configured endpoint does.
        if not endpoint or _host(endpoint) == self._host:
            return self._default_client

        cached = self._clients.get(_host(endpoint))
        if cached is not None:
            return cached

        # Forward the auth-related kwargs from the parent SessionConfig so the per-cluster
        # session keeps the configured auth_type; without this, create_session_config falls
        # back to Pkce and a Passthrough-only caller trips the browser flow.
        auth_kwargs = dict(self._session_config.auth_kwargs or {})
        try:
            new_cfg = await create_session_config(
                endpoint,
                self._session_config.api_key,
                insecure=self._session_config.insecure,
                insecure_skip_verify=self._session_config.insecure_skip_verify,
                auth_endpoint=self._session_config.endpoint,
                **auth_kwargs,
            )
        except Exception as e:
            raise RuntimeError(f"Failed to create session for cluster endpoint '{endpoint}': {e}") from e

        logger.debug(f"Created CloudDataProxyService client for cluster endpoint: {endpoint}")
        dataproxy_client = CloudDataProxyServiceClient(**new_cfg.connect_kwargs())
        self._clients[_host(endpoint)] = dataproxy_client
        return dataproxy_client


# One routing service per client, so its per-cluster clients (and their connections)
# are reused across calls and are collected when the client is.
_by_client: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def _dataproxy_service_for(client) -> _ClusterAwareDataProxyService:
    svc = _by_client.get(client)
    if svc is None:
        svc = _ClusterAwareDataProxyService(
            cluster_service=client.cluster_service,
            session_config=client.session_config,
            default_client=CloudDataProxyServiceClient(**client.session_config.connect_kwargs()),
        )
        _by_client[client] = svc
    return svc


@dataclass
class MetricSeries:
    """One time series of a metric result, e.g. one container or one GPU device."""

    labels: dict[str, str]
    values: list[tuple[datetime, float]]

    @property
    def latest(self) -> float | None:
        return self.values[-1][1] if self.values else None


@dataclass
class MetricResult(ToJSONMixin):
    """The result of querying one metric.

    Wraps the prometheus range-query result the dataplane answers with. A result may
    carry multiple time series, differentiated by their metric labels (e.g. one per
    GPU device), or an error when this metric could not be queried — each metric in
    a request is queried independently, so one failing leaves the others intact.
    """

    pb2: dataproxy_pb2.ExecutionMetricResult

    @property
    def metric(self) -> int:
        """The ``ExecutionMetric`` enum value this result answers for."""
        return self.pb2.metric

    @property
    def name(self) -> str:
        """Short metric name, e.g. ``cpu_utilization``."""
        full = dataproxy_pb2.ExecutionMetric.Name(self.pb2.metric)
        return full[len(METRIC_PREFIX) :].lower() if full.startswith(METRIC_PREFIX) else full.lower()

    @property
    def error(self) -> str:
        """Why this metric could not be queried; empty on success."""
        return self.pb2.error

    @property
    def data(self) -> dict:
        """The raw prometheus range-query result, as a dict.

        See https://prometheus.io/docs/prometheus/latest/querying/api/#expression-query-result-formats
        """
        return MessageToDict(self.pb2.data)

    @property
    def series(self) -> list[MetricSeries]:
        """The result parsed into time series, one per label set."""
        parsed: list[MetricSeries] = []
        for item in self.data.get("result", []):
            raw = item.get("values")
            # An instant-query result carries a single "value" pair instead.
            if raw is None:
                raw = [item["value"]] if "value" in item else []
            values = [
                (datetime.fromtimestamp(float(ts), tz=timezone.utc), float(value))
                for ts, value in raw
                if value != "NaN"
            ]
            labels = {k: v for k, v in item.get("metric", {}).items() if k != "__name__"}
            parsed.append(MetricSeries(labels=labels, values=values))
        return parsed

    def __rich_repr__(self):
        yield "metric", self.name
        if self.error:
            yield "error", self.error
            return
        series = self.series
        yield "series", len(series)
        latest = [s.latest for s in series if s.latest is not None]
        if latest:
            yield "latest", ", ".join(f"{v:g}" for v in latest)


@dataclass
class Metrics(ToJSONMixin):
    """Pod metrics of a task's action attempt or of an app, as shown in the Union UI.

    Metrics are collected from the pods an execution ran on (CPU, memory, GPU
    utilization and health, and app request metrics) and answered by the cluster's
    dataplane as prometheus range-query results.

    Example:
        # Metrics of a run's root action (its task pod)
        metrics = Metrics.get_for_action(run_name="my-run")

        # Metrics of a specific action attempt, restricted to two metrics
        metrics = Metrics.get_for_action(
            run_name="my-run",
            action_name="a1",
            attempt=2,
            metrics=["cpu_utilization", "memory_utilization"],
        )

        # Metrics of an app's pods over the last day (the server default window)
        metrics = Metrics.get_for_app(name="my-app")

        for result in metrics.results:
            for series in result.series:
                print(result.name, series.labels, series.latest)
    """

    results: list[MetricResult]

    def __iter__(self):
        return iter(self.results)

    def __len__(self) -> int:
        return len(self.results)

    def to_dict(self) -> dict:
        return {"results": [r.to_dict() for r in self.results]}

    @syncify
    @classmethod
    async def get_for_action(
        cls,
        run_name: str,
        action_name: str | None = None,
        *,
        attempt: int | None = None,
        metrics: Sequence[str | int] | None = None,
    ) -> Metrics:
        """Get the pod metrics of a task's action attempt.

        Args:
            run_name: The name of the run.
            action_name: The name of the action within the run. Defaults to the
                run's root action.
            attempt: The attempt number to query. Defaults to the latest attempt.
            metrics: The metrics to query, by short name (see ``METRIC_NAMES``,
                e.g. ``cpu_utilization``) or ``ExecutionMetric`` value. Defaults
                to the server's default set for task pods.

        Returns:
            Metrics with one ``MetricResult`` per answered metric.
        """
        requested = _to_execution_metrics(metrics)
        ensure_client()
        client = get_client()

        if action_name:
            action = await Action.get.aio(run_name=run_name, name=action_name)
        else:
            action = (await Run.get.aio(name=run_name)).action
        if attempt is None:
            details: ActionDetails = await action.details()
            attempt = details.attempts

        # Use the server-returned identifier: it carries the org, which the local
        # init config may not, and SelectCluster validates it as non-empty.
        attempt_id = identifier_pb2.ActionAttemptIdentifier(action_id=action.action_id, attempt=attempt)

        select_request = cluster_payload_pb2.SelectClusterRequest(
            action_attempt_id=attempt_id,
            operation=cluster_payload_pb2.SelectClusterRequest.Operation.OPERATION_GET_ACTION_ATTEMPT_METRICS,
        )
        svc = await _dataproxy_service_for(client).resolve(select_request)

        response = await svc.get_action_attempt_metrics(
            dataproxy_pb2.GetActionAttemptMetricsRequest(id=attempt_id, metrics=requested)
        )
        return cls(results=[MetricResult(pb2=result) for result in response.results])

    @syncify
    @classmethod
    async def get_for_app(
        cls,
        name: str,
        *,
        project: str | None = None,
        domain: str | None = None,
        metrics: Sequence[str | int] | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> Metrics:
        """Get the pod metrics of an app over a time window.

        Args:
            name: The name of the app.
            project: The project of the app. Defaults to the configured project.
            domain: The domain of the app. Defaults to the configured domain.
            metrics: The metrics to query, by short name (see ``METRIC_NAMES``,
                e.g. ``app_requests``) or ``ExecutionMetric`` value. Defaults to
                the server's default set for app pods.
            start_time: Start of the time window. Defaults to 24 hours ago; the
                earliest possible time is one year ago.
            end_time: End of the time window. Defaults to now.

        Returns:
            Metrics with one ``MetricResult`` per answered metric.
        """
        requested = _to_execution_metrics(metrics)
        ensure_client()
        client = get_client()

        # Use the server-returned identifier: it carries the org, which the local
        # init config may not, and SelectCluster validates it as non-empty.
        app = await App.get.aio(name=name, project=project, domain=domain)
        app_id = app.pb2.metadata.id

        # Apps have no dedicated SelectCluster operation; the UI routes app metrics
        # with QUERY_RANGE_METRICS, so do the same.
        select_request = cluster_payload_pb2.SelectClusterRequest(
            app_id=app_id,
            operation=cluster_payload_pb2.SelectClusterRequest.Operation.OPERATION_QUERY_RANGE_METRICS,
        )
        svc = await _dataproxy_service_for(client).resolve(select_request)

        request = dataproxy_pb2.GetAppMetricsRequest(id=app_id, metrics=requested)
        if start_time is not None:
            request.start_time.FromDatetime(start_time)
        if end_time is not None:
            request.end_time.FromDatetime(end_time)

        response = await svc.get_app_metrics(request)
        return cls(results=[MetricResult(pb2=result) for result in response.results])
