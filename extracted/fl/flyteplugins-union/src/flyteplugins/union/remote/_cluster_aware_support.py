from __future__ import annotations

import weakref
from typing import AsyncIterator
from urllib.parse import urlparse

from connectrpc.code import Code
from connectrpc.errors import ConnectError
from flyte._logging import logger
from flyte.remote._client.auth._session import SessionConfig, create_session_config
from flyte.remote._client.controlplane import ClusterService
from flyteidl2.cluster import payload_pb2 as cluster_payload_pb2
from flyteidl2.common import identifier_pb2

from flyteplugins.union.internal.support.payload_pb2 import (
    GetClusterConfigRequest,
    GetClusterConfigResponse,
    TailSystemLogsRequest,
    TailSystemLogsResponse,
)
from flyteplugins.union.internal.support.service_connect import SupportServiceClient


def _host(endpoint: str) -> str:
    """The authority (host[:port]) of an endpoint, with any scheme and path stripped.

    ``urlparse`` only fills ``netloc`` for a ``scheme://authority`` URL. A bare
    ``host:port`` parses as an opaque scheme and ``dns:///host:port`` puts the
    authority in the path, both leaving ``netloc`` empty — so fall back to trimming
    the string by hand.
    """
    parsed = urlparse(endpoint)
    if parsed.netloc:
        return parsed.netloc
    stripped = endpoint.split("://", 1)[-1].lstrip("/")
    return stripped.split("/", 1)[0]


def _org(host: str) -> str:
    """The org, taken as the first DNS label of the control-plane host."""
    return host.split(":", 1)[0].split(".", 1)[0]


class ClusterAwareSupportService:
    """SupportService client that routes each call to the named cluster's dataplane.

    Every RPC on this service is cluster-scoped: a dataplane only ever answers for
    itself, so a call must land on the cluster the caller named and no other. Each
    call asks ``ClusterService.SelectCluster`` for that cluster's dataplane-direct
    endpoint (by ``cluster_id``) and dispatches to a client pointing at it, caching
    per-cluster clients. When SelectCluster resolves the control plane — zero trust
    off, or the named cluster is the CP — it falls back to the default client, which
    reaches the same dataplane over the control-plane tunnel.

    Mirrors ``flyte.remote._client.controlplane.ClusterAwareSecretService`` and the
    Go client's ``clusterAwareSupportService`` in unionai/cloud ``api/v1``.
    """

    def __init__(
        self,
        cluster_service: ClusterService,
        session_config: SessionConfig,
        default_client: SupportServiceClient,
    ):
        self._cluster_service = cluster_service
        self._session_config = session_config
        self._default_client = default_client
        # cluster name -> the client that serves it
        self._clients: dict[str, SupportServiceClient] = {}
        self._host = _host(session_config.endpoint)
        # SelectCluster takes the authoritative org from the auth context, but
        # buf-validates that the identifier in the payload carries a non-empty
        # organization. Derive it from the endpoint to satisfy validation.
        self._org = _org(self._host)

    async def get_cluster_config(self, request: GetClusterConfigRequest) -> GetClusterConfigResponse:
        client = await self._resolve(
            int(cluster_payload_pb2.SelectClusterRequest.Operation.OPERATION_GET_CLUSTER_CONFIG),
            request.cluster_name,
        )
        return await client.get_cluster_config(request)

    def tail_system_logs(self, request: TailSystemLogsRequest) -> AsyncIterator[TailSystemLogsResponse]:
        # Split in two so callers get the iterator itself, not a coroutine to await:
        # `_resolve` must be awaited, but an `async def` with `yield` isn't awaitable.
        return self._tail_system_logs(request)

    async def _tail_system_logs(self, request: TailSystemLogsRequest) -> AsyncIterator[TailSystemLogsResponse]:
        client = await self._resolve(
            int(cluster_payload_pb2.SelectClusterRequest.Operation.OPERATION_TAIL_LOGS),
            request.cluster_name,
        )
        async for resp in client.tail_system_logs(request):
            yield resp

    async def _resolve(self, operation: int, cluster_name: str) -> SupportServiceClient:
        """SelectCluster lookup for a cluster, routed by ClusterIdentifier.

        Only successful resolutions are cached, so a transient failure won't poison the
        entry. Two concurrent first calls for the same cluster may each build a client;
        both are usable and the later one wins, which is cheaper than holding a lock
        across the SelectCluster round trip.
        """
        if not cluster_name:
            # Nothing to route on. Let the control plane reject it, so the caller sees
            # the service's own validation error rather than a routing one.
            return self._default_client

        cached = self._clients.get(cluster_name)
        if cached is not None:
            return cached

        req = cluster_payload_pb2.SelectClusterRequest(operation=operation)
        req.cluster_id.CopyFrom(identifier_pb2.ClusterIdentifier(organization=self._org, name=cluster_name))

        try:
            resp = await self._cluster_service.select_cluster(req)
        except ConnectError as e:
            # A control plane predating cluster_id rejects the request at validation or
            # reports it unimplemented; fall back to control-plane routing, as this client
            # did before dataplane-direct. Anything else is real — routing to a different
            # cluster would return that cluster's config as if it were the right one.
            if e.code in (Code.INVALID_ARGUMENT, Code.UNIMPLEMENTED):
                logger.debug(f"SelectCluster does not support cluster_id ({e.code}); using the control plane")
                self._clients[cluster_name] = self._default_client
                return self._default_client
            raise
        except Exception as e:
            raise RuntimeError(f"SelectCluster failed for cluster '{cluster_name}': {e}") from e

        endpoint = resp.cluster_endpoint
        # Compare authorities rather than whole URLs: SelectCluster echoes the incoming
        # host for the non-zero-trust fallback, so the endpoint it returns carries no
        # path even when the configured endpoint does.
        if not endpoint or _host(endpoint) == self._host:
            self._clients[cluster_name] = self._default_client
            return self._default_client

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

        logger.debug(f"Created SupportService client for cluster endpoint: {endpoint}")
        client = SupportServiceClient(**new_cfg.connect_kwargs())
        self._clients[cluster_name] = client
        return client


# One routing service per client, so its per-cluster clients (and their connections)
# are reused across calls and are collected when the client is.
_by_client: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def support_service_for(client) -> ClusterAwareSupportService:
    """The cluster-aware SupportService client for a ``flyte`` ClientSet."""
    svc = _by_client.get(client)
    if svc is None:
        svc = ClusterAwareSupportService(
            cluster_service=client.cluster_service,
            session_config=client.session_config,
            default_client=SupportServiceClient(**client.session_config.connect_kwargs()),
        )
        _by_client[client] = svc
    return svc
