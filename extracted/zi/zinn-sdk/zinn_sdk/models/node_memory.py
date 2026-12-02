from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="NodeMemory")


@_attrs_define
class NodeMemory:
    """One node's SCHEDULABLE memory. Requests against allocatable, deliberately not working set - a node can look half
    idle and still refuse every new pod, because the scheduler reasons about what was promised rather than what is in
    use.

        Attributes:
            node (str):
            committed_fraction (float): Memory requests over allocatable, counting **running** pods only. Terminal pods keep
                their metric series long after releasing their memory, and counting them reads as over-commitment on a node that
                has room.
            at_risk (bool): At or past `node_memory_warn_fraction`.
    """

    node: str
    committed_fraction: float
    at_risk: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        node = self.node

        committed_fraction = self.committed_fraction

        at_risk = self.at_risk

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "node": node,
                "committed_fraction": committed_fraction,
                "at_risk": at_risk,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        node = d.pop("node")

        committed_fraction = d.pop("committed_fraction")

        at_risk = d.pop("at_risk")

        node_memory = cls(
            node=node,
            committed_fraction=committed_fraction,
            at_risk=at_risk,
        )

        node_memory.additional_properties = d
        return node_memory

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
