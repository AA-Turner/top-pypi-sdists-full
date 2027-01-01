from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.memory import Memory
    from ..models.memory_search_node import MemorySearchNode


T = TypeVar("T", bound="MemorySearchHit")


@_attrs_define
class MemorySearchHit:
    """A memory found, its node, and its cosine distance to the query (0 the same meaning, 2 the opposite).

    Attributes:
        memory (Memory): A memory of a node. Live (`@live`): each change is published to the org's members.
        node (MemorySearchNode): The node a found memory is about.
        distance (float):
    """

    memory: Memory
    node: MemorySearchNode
    distance: float
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.memory import Memory  # noqa: PLC0415
        from ..models.memory_search_node import MemorySearchNode  # noqa: PLC0415

        memory = self.memory.to_dict()

        node = self.node.to_dict()

        distance = self.distance

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "memory": memory,
                "node": node,
                "distance": distance,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.memory import Memory  # noqa: PLC0415
        from ..models.memory_search_node import MemorySearchNode  # noqa: PLC0415

        d = dict(src_dict)
        memory = Memory.from_dict(d.pop("memory"))

        node = MemorySearchNode.from_dict(d.pop("node"))

        distance = d.pop("distance")

        memory_search_hit = cls(
            memory=memory,
            node=node,
            distance=distance,
        )

        memory_search_hit.additional_properties = d
        return memory_search_hit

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
