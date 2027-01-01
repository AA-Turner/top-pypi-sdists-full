from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MemorySearchNode")


@_attrs_define
class MemorySearchNode:
    """The node a found memory is about.

    Attributes:
        id (str): A node's ID: its entity's prefix and a UUIDv7.
        entity (str): An entity's key: a snake_case word, its instances' entity, never changed; a workspace's starts
            with `x_`.
        name (str): A node's name: at least one non-blank character, stored trimmed.
    """

    id: str
    entity: str
    name: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        entity = self.entity

        name = self.name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "entity": entity,
                "name": name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        entity = d.pop("entity")

        name = d.pop("name")

        memory_search_node = cls(
            id=id,
            entity=entity,
            name=name,
        )

        memory_search_node.additional_properties = d
        return memory_search_node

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
