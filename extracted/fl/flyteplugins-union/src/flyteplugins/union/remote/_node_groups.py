from __future__ import annotations

from dataclasses import dataclass, field

from flyte._initialize import ensure_client, get_client, get_init_config
from flyte.remote._common import ToJSONMixin
from flyte.syncify import syncify

from flyteplugins.union.internal.cluster.managed_definition_pb2 import NodeGroup as NodeGroupPb2
from flyteplugins.union.internal.cluster.managed_payload_pb2 import (
    GetNodeGroupsRequest,
    GetNodeGroupsResponse,
    SetNodeGroupsRequest,
)
from flyteplugins.union.internal.cluster.managed_service_connect import ManagedClusterServiceClient
from flyteplugins.union.internal.cluster.shared_definition_pb2 import CapacityType, NodeArchitecture, TaintEffect
from flyteplugins.union.internal.common.identifier_pb2 import ManagedClusterIdentifier, OrgIdentifier
from flyteplugins.union.internal.flyteidl.core.tasks_pb2 import Resources


def _enum_name(enum, value: int) -> str:
    """An enum value's name, or UNKNOWN_<n> for a value added after these protos were copied.

    Proto3 enums are open, so a newer server can send a value this client has no name for.
    """
    try:
        return enum.Name(value)
    except ValueError:
        return f"UNKNOWN_{value}"


@dataclass
class NodeGroup(ToJSONMixin):
    """One declared node group of a cluster: a pool of nodes and the shape each node has."""

    pb2: NodeGroupPb2

    @property
    def name(self) -> str:
        return self.pb2.name

    @property
    def instance_types(self) -> list[str]:
        return list(self.pb2.node_instance_types)

    @property
    def nodes(self) -> str:
        """min-max node count. A max of 0 means no node-count bound: the group is capped by `limits`, if anything."""
        if not self.pb2.max_nodes:
            return f"{self.pb2.min_nodes}+ (no node limit)"
        return f"{self.pb2.min_nodes}-{self.pb2.max_nodes}"

    @property
    def limits(self) -> dict[str, str]:
        """Totals the group may not exceed across all its nodes (Karpenter NodePool spec.limits),
        Kubernetes resource name to quantity, sorted by name. Empty means none were declared."""
        return dict(sorted(self.pb2.limits.items()))

    @property
    def allocatable(self) -> dict[str, str]:
        """Allocatable resources of one node, keyed by lowercased resource name."""
        return {_enum_name(Resources.ResourceName, e.name).lower(): e.value for e in self.pb2.allocatable_resources}

    @property
    def accelerators(self) -> str:
        return ", ".join(
            f"{a.count}x {a.device}" + (f" ({a.partition_size})" if a.partition_size else "")
            for a in self.pb2.accelerators
        )

    @property
    def capacity_types(self) -> list[str]:
        """What the group may launch nodes as (on-demand, spot, reserved). Empty means not established."""
        return [
            _enum_name(CapacityType, c).removeprefix("CAPACITY_TYPE_").lower().replace("_", "-")
            for c in self.pb2.capacity_types
        ]

    @property
    def weight(self) -> int | None:
        """Karpenter NodePool weight, or None when the group has none."""
        return self.pb2.weight if self.pb2.HasField("weight") else None

    @property
    def taints(self) -> list[str]:
        """Taints as `key=value:Effect`, the kubectl form."""
        out = []
        for t in self.pb2.taints:
            effect = "".join(w.capitalize() for w in _enum_name(TaintEffect, t.effect).split("_"))
            out.append(f"{t.key}={t.value}:{effect}" if t.value else f"{t.key}:{effect}")
        return out

    @property
    def labels(self) -> list[str]:
        return [f"{k}={v}" for k, v in sorted(self.pb2.labels.items())]

    @property
    def architecture(self) -> str:
        arch = _enum_name(NodeArchitecture, self.pb2.architecture).removeprefix("NODE_ARCHITECTURE_").lower()
        return "" if arch == "unspecified" else arch

    def __rich_repr__(self):
        res = self.allocatable
        yield "name", self.name
        yield "instance types", ", ".join(self.instance_types) or "—"
        yield "nodes", self.nodes
        yield "limits", ", ".join(f"{k}={v}" for k, v in self.limits.items()) or "—"
        yield "cpu", res.get("cpu", "—")
        yield "memory", res.get("memory", "—")
        yield "accelerators", self.accelerators or "—"
        yield "arch", self.architecture or "—"
        yield "capacity", ", ".join(self.capacity_types) or "—"
        yield "weight", "—" if self.weight is None else str(self.weight)
        yield "spot", "yes" if self.pb2.spot_instances else "no"
        yield "labels", "\n".join(self.labels) or "—"
        yield "taints", "\n".join(self.taints) or "—"


@dataclass
class NodeGroups(ToJSONMixin):
    """A cluster's declared node groups, as stored, with the generation they were read at."""

    pb2: GetNodeGroupsResponse
    cluster_name: str = field(default="")
    org: str = field(default="")

    @property
    def groups(self) -> list[NodeGroup]:
        return [NodeGroup(pb2=g) for g in self.pb2.node_groups]

    @property
    def generation(self) -> int:
        """Change counter the groups were read at. 0 means the server does not track one."""
        return self.pb2.generation

    @syncify
    @classmethod
    async def get(cls, cluster_name: str) -> NodeGroups:
        """Read a cluster's declared node groups, with no display filtering.

        Args:
            cluster_name: Cluster name.
        """
        ensure_client()
        client = get_client()
        svc = ManagedClusterServiceClient(**client.session_config.connect_kwargs())
        cluster_id = _cluster_id(cluster_name)
        resp = await svc.get_node_groups(GetNodeGroupsRequest(id=cluster_id))
        return cls(pb2=resp, cluster_name=cluster_name, org=cluster_id.org.name)

    @syncify
    @classmethod
    async def set(
        cls,
        cluster_name: str,
        node_groups: list[NodeGroupPb2],
        *,
        expected_generation: int | None = None,
    ) -> int:
        """Replace a cluster's node groups and return the generation after the write.

        This is a replace, not a merge: the groups sent become the cluster's groups,
        and a group left out is deleted. Whether the caller may write this cluster's
        groups at all is decided by the server from the caller's identity and the
        cluster's type.

        Args:
            cluster_name: Cluster name.
            node_groups: The cluster's complete set of node groups.
            expected_generation: Generation the caller read. When set, the write is
                refused if the groups have changed since. 0 means "not tracked" and
                is not sent.
        """
        ensure_client()
        client = get_client()
        svc = ManagedClusterServiceClient(**client.session_config.connect_kwargs())
        request = SetNodeGroupsRequest(id=_cluster_id(cluster_name), node_groups=node_groups)
        if expected_generation:
            request.expected_generation = expected_generation
        resp = await svc.set_node_groups(request)
        return resp.generation


def _cluster_id(cluster_name: str) -> ManagedClusterIdentifier:
    return ManagedClusterIdentifier(name=cluster_name, org=OrgIdentifier(name=get_init_config().org))
