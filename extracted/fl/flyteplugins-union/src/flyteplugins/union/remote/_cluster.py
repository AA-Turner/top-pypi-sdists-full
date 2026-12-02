from __future__ import annotations

from dataclasses import dataclass
from typing import AsyncIterator

from flyte._initialize import ensure_client, get_client, get_init_config
from flyte.remote._common import ToJSONMixin
from flyte.syncify import syncify

from flyteplugins.union.internal.cluster.cluster_connect import ClusterServiceClient
from flyteplugins.union.internal.cluster.definition_pb2 import Cluster as ClusterPb2
from flyteplugins.union.internal.cluster.definition_pb2 import (
    ClusterDrainStatus,
    ClusterState,
    State,
    Status,
    TunnelStatus,
)
from flyteplugins.union.internal.cluster.payload_pb2 import (
    CreateClusterRequest,
    DeleteRequest,
    GetRequest,
    ListRequest,
    UndeleteRequest,
    UpdateClusterRequest,
    UpdateClusterStateRequest,
)
from flyteplugins.union.internal.common import list_pb2
from flyteplugins.union.internal.common.identifier_pb2 import ClusterIdentifier
from flyteplugins.union.remote._authorship import AuthorshipMixin


@dataclass
class Cluster(AuthorshipMixin, ToJSONMixin):
    """Represents a Union cluster."""

    pb2: ClusterPb2

    @property
    def name(self) -> str:
        return self.pb2.spec.id.name

    @property
    def organization(self) -> str:
        return self.pb2.spec.id.organization

    @property
    def state(self) -> str:
        return State.Name(self.pb2.spec.state).removeprefix("STATE_").lower()

    @property
    def drain_status(self) -> ClusterDrainStatus:
        """Control-plane-owned drain status reported for this cluster.

        Protobuf message fields return their default instance when unset, so
        callers can safely inspect this value for clusters created before the
        drain lifecycle was introduced.
        """
        return self.pb2.drain_status

    @property
    def drain_state(self) -> str:
        """Control-plane lifecycle: ``active``, ``draining``, ``drained``,
        ``deleting`` or ``deleted``.

        Distinct from ``state``, which the cluster's dataplane reports about
        itself: this one is owned and written by the control plane through
        ``Cluster.drain`` / ``Cluster.activate`` / ``Cluster.delete``. A cluster
        whose state never changed reads as ``active``.
        """
        state = self.drain_status.overall_state
        if state == ClusterState.CLUSTER_STATE_UNSPECIFIED:
            return "active"
        return ClusterState.Name(state).removeprefix("CLUSTER_STATE_").lower()

    @property
    def drain_display(self) -> str:
        """Detailed drain state shown by the single-cluster view."""
        return self.drain_state

    @property
    def drain_short(self) -> str:
        """Compact drain state used by the cluster list view."""
        return self.drain_state

    @property
    def dataplane_ingress_enabled(self) -> bool:
        return self.pb2.spec.dataplane_ingress_enabled

    @property
    def pool(self) -> str:
        """Name of the cluster pool this cluster belongs to, if any."""
        return self.pb2.pool.name

    @property
    def queues(self) -> list[dict]:
        return [
            {"organization": q.organization, "domain": q.domain, "project": q.project, "name": q.name}
            for q in self.pb2.queues
        ]

    @property
    def deleted_at(self) -> str:
        """When the cluster was soft-deleted, or "" if it is live."""
        ts = self.pb2.deleted_at
        if not ts.seconds and not ts.nanos:
            return ""
        return ts.ToDatetime().isoformat()

    @property
    def is_deleted(self) -> bool:
        return self.pb2.HasField("deleted_at")

    # -- Cloud / storage (from operator_cluster_data) --------------------

    @property
    def cloud_host_name(self) -> str:
        return self.pb2.status.operator_cluster_data.cloud_host_name

    @property
    def storage_type(self) -> str:
        return self.pb2.status.operator_cluster_data.storage_type

    @property
    def bucket_name(self) -> str:
        return self.pb2.status.operator_cluster_data.bucket_name

    @property
    def bucket_region(self) -> str:
        return self.pb2.status.operator_cluster_data.bucket_region

    @property
    def metadata_bucket_prefix(self) -> str:
        return self.pb2.status.operator_cluster_data.metadata_bucket_prefix

    @property
    def gcp_project_id(self) -> str:
        return self.pb2.status.operator_cluster_data.gcp_project_id

    @property
    def user_role(self) -> str:
        return self.pb2.status.operator_cluster_data.user_role

    @property
    def operator_app_id(self) -> str:
        return self.pb2.status.operator_cluster_data.app_id

    # -- Config sync state -----------------------------------------------

    @property
    def assigned_config_id(self) -> str:
        return self.pb2.spec.assigned_config_id

    @property
    def synced_config_id(self) -> str:
        return self.pb2.status.synced_config.config_id

    @property
    def synced_at(self) -> str:
        ts = self.pb2.status.synced_config.synced_at
        if not ts.seconds and not ts.nanos:
            return ""
        return ts.ToDatetime().isoformat()

    @property
    def config_drift(self) -> bool:
        """True when the cluster has not yet synced to the assigned config."""
        return bool(self.assigned_config_id) and self.assigned_config_id != self.synced_config_id

    # -- Deployment (helm chart / build) ---------------------------------

    @property
    def helm_chart_version(self) -> str:
        return self.pb2.status.deployment_info.helm_chart_version

    @property
    def helm_app_version(self) -> str:
        return self.pb2.status.deployment_info.helm_app_version

    @property
    def build_version(self) -> str:
        return self.pb2.status.deployment_info.build_info.version

    @property
    def git_branch(self) -> str:
        return self.pb2.status.deployment_info.build_info.git_branch

    @property
    def build_time(self) -> str:
        ts = self.pb2.status.deployment_info.build_info.build_time
        if not ts.seconds and not ts.nanos:
            return ""
        return ts.ToDatetime().isoformat()

    # -- Capacity --------------------------------------------------------

    @property
    def capacity(self) -> str:
        """Compact capacity for table view: ``'64c/512G/8g'`` (cpu/memory/gpu).

        Returns an empty string when the cluster reports no capacity (e.g. disabled
        or never-reported clusters) — table renderers should display that as ``—``.
        Memory is rounded to GiB when ≥ 1 GiB, otherwise reported in MiB. The GPU
        segment is omitted when the cluster has no GPUs.
        """
        res = self.pb2.status.capabilities.resources.capacity
        if not (res.cpu_unscaled or res.memory_mega or res.gpu_unscaled):
            return ""
        parts = [f"{res.cpu_unscaled}c"]
        if res.memory_mega >= 1024:
            parts.append(f"{res.memory_mega // 1024}G")
        elif res.memory_mega:
            parts.append(f"{res.memory_mega}M")
        if res.gpu_unscaled:
            parts.append(f"{res.gpu_unscaled}g")
        return "/".join(parts)

    @property
    def health(self) -> str:
        return Status.Health.Name(self.pb2.status.health).lower()

    @property
    def unhealthy_reasons(self) -> list[str]:
        return list(self.pb2.status.unhealthy_reasons)

    @property
    def monitoring_info(self) -> list[dict]:
        return [
            {
                "name": m.name,
                "health": Status.Health.Name(m.health),
                "unhealthy_reason": m.unhealthy_reason,
                "consecutive_failures": m.consecutive_failures,
            }
            for m in self.pb2.status.monitoring_info
        ]

    @property
    def tunnel_status(self) -> str:
        return TunnelStatus.Name(self.pb2.status.secure_tunnel.status).removeprefix("TUNNEL_STATUS_").lower()

    @property
    def tunnel_url(self) -> str:
        return self.pb2.status.secure_tunnel.public_url

    @property
    def health_display(self) -> str:
        h = self.health
        if h == "healthy":
            return "🟢 healthy"
        return "🔴 " + h

    @property
    def tunnel_status_display(self) -> str:
        s = self.tunnel_status
        if s == "online":
            return "🟢 online"
        if s == "created":
            return "⚪ created"
        return s

    def __rich_repr__(self):
        # Keep this list tight — wider tables truncate everything to "…".
        # Per-cluster details (org, tunnel url, unhealthy reasons, full ingress
        # info) belong in the rich Panel rendered by ``flyte get cluster <name>``.
        yield "name", self.name
        yield "pool", self.pool or "—"
        # ``state`` (enabled/disabled) is deprecated in favor of ``drain``.
        yield "drain", self.drain_short
        yield "health", self.health_display
        yield "capacity", self.capacity or "—"
        tunnel = self.tunnel_status
        yield "tunnel", tunnel if tunnel and tunnel != "unspecified" else "—"
        yield "queues", len(self.queues)
        yield "dp ingress", "✓" if self.dataplane_ingress_enabled else "—"
        if self.is_deleted:
            yield "deleted_at", self.deleted_at

    @syncify
    @classmethod
    async def create(cls, name: str, *, cluster_pool_name: str = "") -> None:
        """Register a new cluster in the organization.

        Creating a cluster also creates its *implicit* queue: a queue with the
        same name, in the same pool, routing to this cluster and nothing else.
        That queue's routing and pool are managed by the cluster from then on and
        cannot be changed through ``Queue.update``.

        A cluster therefore owns its name in the queue namespace: creating a
        cluster whose name is already taken by a queue is rejected, and so is
        ``Queue.create`` for a name a cluster owns. The name ``default`` is
        reserved (it collides with the organization's default queue) and cannot
        be used for a cluster at all.

        Args:
            name: Cluster name.
            cluster_pool_name: Optional cluster pool to associate the cluster with.
                Defaults to the reserved pool named ``default``; any other pool
                must already exist and be live. When the default pool has been
                deleted, this is required — name a pool or undelete the default
                pool.
        """
        ensure_client()
        client = get_client()
        org = get_init_config().org
        svc = ClusterServiceClient(**client.session_config.connect_kwargs())

        request = CreateClusterRequest(
            cluster_id=ClusterIdentifier(name=name, organization=org),
            cluster_pool_name=cluster_pool_name,
        )
        await svc.create_cluster(request)

    @syncify
    @classmethod
    async def update(cls, name: str, *, cluster_pool_name: str = "") -> None:
        """Move a cluster to a different cluster pool.

        That is the only thing this call changes: everything else about a cluster
        is either fixed at creation or reported by its dataplane.

        The cluster must exist and not be soft-deleted, and ``cluster_pool_name``
        must name a *different* pool — re-assigning a cluster to the pool it is
        already in is rejected as already existing. The target pool must already
        exist and be live; a move never creates a pool, the reserved ``default``
        one included.

        The cluster's co-named implicit queue moves with it, so the move carries
        the same precondition repointing a queue at another pool does: that queue
        must be ``drained`` first (see ``Queue.drain``). Any other live queue that
        explicitly pins the cluster blocks the move and must be unpinned first; a
        soft-deleted one does not block it and has the cluster dropped from its
        routing instead. The cluster and its queue change pool in one
        transaction — either both move or neither does.

        Args:
            name: Cluster name.
            cluster_pool_name: Cluster pool to move the cluster to.
        """
        ensure_client()
        client = get_client()
        org = get_init_config().org
        svc = ClusterServiceClient(**client.session_config.connect_kwargs())

        request = UpdateClusterRequest(
            cluster_id=ClusterIdentifier(name=name, organization=org),
            cluster_pool_name=cluster_pool_name,
        )
        await svc.update_cluster(request)

    @syncify
    @classmethod
    async def drain(cls, name: str) -> Cluster:
        """Begin draining a cluster — it stops receiving new work.

        Work already on the cluster keeps running, and the drain can be
        reverted with ``Cluster.activate`` at any time. To take a cluster out
        of service without waiting for its work, delete it instead
        (``Cluster.delete``).

        A drain cannot start while apps are assigned to the cluster, and the
        cluster's co-named implicit queue is set to draining with it (a queue
        already deleted on its own is left as it is). Any other live queue
        explicitly pinning this cluster blocks the drain and must be unpinned
        first. A ``deleting`` or ``deleted`` cluster cannot be drained.

        The drain completes asynchronously: watch ``Cluster.get(name).drain_state``
        until it reaches ``drained``. A drained cluster can be moved to another
        pool, deleted, or activated again.

        Returns the cluster as the request left it.
        """
        ensure_client()
        client = get_client()
        org = get_init_config().org
        svc = ClusterServiceClient(**client.session_config.connect_kwargs())

        # include_deleted so a deleted cluster reaches UpdateClusterState and gets
        # its state-machine rejection instead of NotFound from the read.
        current = await svc.get_cluster(
            GetRequest(cluster_id=ClusterIdentifier(name=name, organization=org), include_deleted=True)
        )
        request = UpdateClusterStateRequest(
            cluster_id=ClusterIdentifier(name=name, organization=org),
            state=ClusterState.CLUSTER_STATE_DRAINING,
            expected_generation=current.cluster.drain_status.generation,
        )
        response = await svc.update_cluster_state(request)
        return cls(pb2=response.cluster)

    @syncify
    @classmethod
    async def activate(cls, name: str) -> Cluster:
        """Re-activate a draining or drained cluster.

        Activation resets the recorded drain progress; the cluster starts
        receiving new work again, and its co-named queue is activated with it —
        even when that queue had been drained on its own. A queue that was
        *deleted* on its own is not brought back by the cluster: undelete it
        separately (``Queue.undelete``). A ``deleting`` or ``deleted`` cluster
        cannot be activated.

        Returns the cluster as the request left it.
        """
        ensure_client()
        client = get_client()
        org = get_init_config().org
        svc = ClusterServiceClient(**client.session_config.connect_kwargs())

        # include_deleted so a deleted cluster reaches UpdateClusterState and gets
        # its state-machine rejection instead of NotFound from the read.
        current = await svc.get_cluster(
            GetRequest(cluster_id=ClusterIdentifier(name=name, organization=org), include_deleted=True)
        )
        request = UpdateClusterStateRequest(
            cluster_id=ClusterIdentifier(name=name, organization=org),
            state=ClusterState.CLUSTER_STATE_ACTIVE,
            expected_generation=current.cluster.drain_status.generation,
        )
        response = await svc.update_cluster_state(request)
        return cls(pb2=response.cluster)

    @syncify
    @classmethod
    async def delete(cls, name: str) -> Cluster:
        """Delete a cluster. What it does depends on the cluster's state:

        - ``drained``: the system has already confirmed the cluster holds no
          work, so it is soft-deleted right away and comes back ``deleted``;
        - ``active`` or ``draining``: it comes back ``deleting`` — the system
          disconnects its workers, reschedules its runs on other clusters, and
          moves it to ``deleted`` once that cleanup is done. Deletion does not
          wait for running work and cannot be cancelled; pods left on the
          dataplane are the caller's responsibility. Apps assigned to the
          cluster are ignored: deletion neither evicts nor reassigns them, so
          any app pods still on the dataplane are the caller's to clean up like
          the rest of its pods.

        ``deleted`` is a soft delete: the record is kept, the cluster disappears
        from ``Cluster.get`` / ``Cluster.listall``, is no longer routed to, and
        stops accepting heartbeats and status updates — but it keeps its name
        reserved: ``Cluster.create`` with the same name is rejected until the
        cluster is undeleted. Use ``Cluster.listall(deleted=True)`` to find
        deleted clusters and ``Cluster.undelete`` to restore one. Deleting a
        ``deleting`` or ``deleted`` cluster is rejected.

        The cluster's co-named implicit queue is deleted with it, by the same
        rule applied to the queue's own state: a drained queue goes straight to
        deleted, any other live state goes to deleting; one already deleted on
        its own is left as it is. Any other live queue that explicitly pins the
        cluster blocks the delete and has to be unpinned first; a queue that is
        already soft-deleted does not block it and keeps its reference, so it
        can only be undeleted once the cluster is.

        The cluster's nodepool inventory is dropped when the cluster reaches
        ``deleted`` and is *not* restored by ``Cluster.undelete``.

        Returns the cluster as the request left it (``deleted`` or ``deleting``).
        """
        ensure_client()
        client = get_client()
        org = get_init_config().org
        svc = ClusterServiceClient(**client.session_config.connect_kwargs())

        # include_deleted so an already-deleted cluster reaches DeleteCluster and
        # gets its "already deleted" rejection instead of NotFound from the read.
        current = await svc.get_cluster(
            GetRequest(cluster_id=ClusterIdentifier(name=name, organization=org), include_deleted=True)
        )
        request = DeleteRequest(
            cluster_id=ClusterIdentifier(name=name, organization=org),
            expected_generation=current.cluster.drain_status.generation,
        )
        response = await svc.delete_cluster(request)
        return cls(pb2=response.cluster)

    @syncify
    @classmethod
    async def undelete(cls, name: str) -> Cluster:
        """Restore a soft-deleted cluster.

        The cluster comes back with the spec, status and pool assignment it had
        when it was deleted, always in the ``drained`` state — whatever state
        its deletion started from — and must be activated with
        ``Cluster.activate`` before it takes work again. A ``deleting`` cluster
        cannot be undeleted: its deletion has to finish first.

        Its co-named implicit queue, if deleted, is restored with it, also
        ``drained`` — including when that queue had been deleted on its own
        before the cluster was. Undeleting the cluster is in fact the *only*
        way to bring that queue back: while the cluster is deleted
        ``Queue.undelete`` refuses it, since the queue would have no cluster to
        route to. A co-named queue still ``deleting`` (its own teardown not yet
        confirmed) is not touched — it finishes deleting on its own.

        The cluster's pool must not itself be soft-deleted; undelete the pool
        first (see ``ClusterPool.undelete``). Undeleting a cluster that is not
        deleted is rejected by the server.
        """
        ensure_client()
        client = get_client()
        org = get_init_config().org
        svc = ClusterServiceClient(**client.session_config.connect_kwargs())

        request = UndeleteRequest(
            cluster_id=ClusterIdentifier(name=name, organization=org),
        )
        response = await svc.undelete_cluster(request)
        return cls(pb2=response.cluster)

    @syncify
    @classmethod
    async def get(cls, name: str) -> Cluster:
        """Get a cluster by name.

        Soft-deleted clusters are returned too, carrying ``deleted_at``, so a
        deleted cluster's record stays inspectable after deletion.
        """
        ensure_client()
        client = get_client()
        org = get_init_config().org
        svc = ClusterServiceClient(**client.session_config.connect_kwargs())

        request = GetRequest(
            cluster_id=ClusterIdentifier(name=name, organization=org),
            include_deleted=True,
        )
        response = await svc.get_cluster(request)
        return cls(pb2=response.cluster)

    @syncify
    @classmethod
    async def listall(cls, *, limit: int = 100, deleted: bool = False) -> AsyncIterator[Cluster]:
        """List all clusters in the organization.

        Args:
            limit: Maximum number of clusters to return.
            deleted: When True the server returns *only* soft-deleted clusters (it
                filters on the ``deleted_at`` marker, which live clusters never
                carry) — that is how a deleted cluster is discovered before
                ``Cluster.undelete``.
        """
        ensure_client()
        client = get_client()
        org = get_init_config().org
        svc = ClusterServiceClient(**client.session_config.connect_kwargs())

        # Live clusters carry no deleted_at, so EXISTS selects exactly the deleted
        # ones; omitting the filter entirely is the server's live-only default.
        filters = [list_pb2.Filter(function=list_pb2.Filter.EXISTS, field="deleted_at")] if deleted else None

        token = None
        i = 0
        while True:
            request = ListRequest(
                organization=org,
                request=list_pb2.ListRequest(
                    limit=min(100, limit),
                    token=token,
                    filters=filters,
                ),
            )
            response = await svc.list_clusters(request)
            token = response.token

            for cluster in response.clusters:
                i += 1
                if i > limit:
                    return
                yield cls(pb2=cluster)

            if not token:
                break
