from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="NewEntity")


@_attrs_define
class NewEntity:
    """A workspace's entity to create in the session's org.

    Attributes:
        key (str): A workspace's entity's key: `x_` and a snake_case word.
        prefix (str): A workspace's entity's instances' ID prefix: `x` and two lowercase letters.
        name (str): An entity's name, the label people see: stored trimmed.
        description (str | Unset): What an entity or a relation is, to people and to the agent.
        memories (bool | Unset): Whether its instances hold memories. Default: False.
    """

    key: str
    prefix: str
    name: str
    description: str | Unset = UNSET
    memories: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        prefix = self.prefix

        name = self.name

        description = self.description

        memories = self.memories

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "prefix": prefix,
                "name": name,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if memories is not UNSET:
            field_dict["memories"] = memories

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        prefix = d.pop("prefix")

        name = d.pop("name")

        description = d.pop("description", UNSET)

        memories = d.pop("memories", UNSET)

        new_entity = cls(
            key=key,
            prefix=prefix,
            name=name,
            description=description,
            memories=memories,
        )

        new_entity.additional_properties = d
        return new_entity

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
