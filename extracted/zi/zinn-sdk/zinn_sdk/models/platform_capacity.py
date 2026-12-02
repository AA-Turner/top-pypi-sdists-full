from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.node_memory import NodeMemory
    from ..models.volume_usage import VolumeUsage
    from ..models.workload_memory import WorkloadMemory


T = TypeVar("T", bound="PlatformCapacity")


@_attrs_define
class PlatformCapacity:
    """Disk and memory headroom across the cluster, plus whether the reading can be trusted at all. `available: false`
    means the numbers are unknown - never that there is room.

        Attributes:
            available (bool): False when Prometheus could not be read, or answered with no series at all. The lists are
                empty in that case and mean nothing.
            unavailable_reason (str): Plain English for why the reading is unknown. Empty when available.
            volume_warn_fraction (float): The used fraction at which `ZinnVolumeFillingUp` pages (0.80). Returned so the
                console never re-types a threshold that lives in a PrometheusRule.
            memory_warn_fraction (float): The fraction at which `ZinnWorkloadMemoryHeadroomLow` warns (0.85).
            memory_critical_fraction (float): The fraction at which `ZinnWorkloadMemoryCritical` pages (0.95).
            node_memory_warn_fraction (float): The share of a node's schedulable memory at which it is called full (0.90).
                Ours rather than a mirror of a PrometheusRule - the chart's `KubeMemoryOvercommit` asks whether the cluster
                survives losing a node, which is a different question from whether anything can still be scheduled here.
            volumes (list[VolumeUsage]): Every PersistentVolumeClaim, fullest first.
            workloads (list[WorkloadMemory]): Every pod with a memory limit, closest to its limit first.
            nodes (list[NodeMemory]): Every node's promised memory, most committed first.
    """

    available: bool
    unavailable_reason: str
    volume_warn_fraction: float
    memory_warn_fraction: float
    memory_critical_fraction: float
    node_memory_warn_fraction: float
    volumes: list[VolumeUsage]
    workloads: list[WorkloadMemory]
    nodes: list[NodeMemory]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        unavailable_reason = self.unavailable_reason

        volume_warn_fraction = self.volume_warn_fraction

        memory_warn_fraction = self.memory_warn_fraction

        memory_critical_fraction = self.memory_critical_fraction

        node_memory_warn_fraction = self.node_memory_warn_fraction

        volumes = []
        for volumes_item_data in self.volumes:
            volumes_item = volumes_item_data.to_dict()
            volumes.append(volumes_item)

        workloads = []
        for workloads_item_data in self.workloads:
            workloads_item = workloads_item_data.to_dict()
            workloads.append(workloads_item)

        nodes = []
        for nodes_item_data in self.nodes:
            nodes_item = nodes_item_data.to_dict()
            nodes.append(nodes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "unavailable_reason": unavailable_reason,
                "volume_warn_fraction": volume_warn_fraction,
                "memory_warn_fraction": memory_warn_fraction,
                "memory_critical_fraction": memory_critical_fraction,
                "node_memory_warn_fraction": node_memory_warn_fraction,
                "volumes": volumes,
                "workloads": workloads,
                "nodes": nodes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.node_memory import NodeMemory  # noqa: PLC0415
        from ..models.volume_usage import VolumeUsage  # noqa: PLC0415
        from ..models.workload_memory import WorkloadMemory  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        unavailable_reason = d.pop("unavailable_reason")

        volume_warn_fraction = d.pop("volume_warn_fraction")

        memory_warn_fraction = d.pop("memory_warn_fraction")

        memory_critical_fraction = d.pop("memory_critical_fraction")

        node_memory_warn_fraction = d.pop("node_memory_warn_fraction")

        volumes = []
        _volumes = d.pop("volumes")
        for volumes_item_data in _volumes:
            volumes_item = VolumeUsage.from_dict(volumes_item_data)

            volumes.append(volumes_item)

        workloads = []
        _workloads = d.pop("workloads")
        for workloads_item_data in _workloads:
            workloads_item = WorkloadMemory.from_dict(workloads_item_data)

            workloads.append(workloads_item)

        nodes = []
        _nodes = d.pop("nodes")
        for nodes_item_data in _nodes:
            nodes_item = NodeMemory.from_dict(nodes_item_data)

            nodes.append(nodes_item)

        platform_capacity = cls(
            available=available,
            unavailable_reason=unavailable_reason,
            volume_warn_fraction=volume_warn_fraction,
            memory_warn_fraction=memory_warn_fraction,
            memory_critical_fraction=memory_critical_fraction,
            node_memory_warn_fraction=node_memory_warn_fraction,
            volumes=volumes,
            workloads=workloads,
            nodes=nodes,
        )

        platform_capacity.additional_properties = d
        return platform_capacity

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
