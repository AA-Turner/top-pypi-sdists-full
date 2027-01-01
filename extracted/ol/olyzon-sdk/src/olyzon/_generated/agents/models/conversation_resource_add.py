from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.conversation_resource_access import ConversationResourceAccess
from ..types import UNSET, Unset

T = TypeVar("T", bound="ConversationResourceAdd")


@_attrs_define
class ConversationResourceAdd:
    """An instance to open in a conversation, or to open again with another access.

    Attributes:
        node_id (str): A metagraph instance's ID: its entity's prefix and a UUIDv7.
        access (ConversationResourceAccess): How the conversation holds an instance, as the sandbox mounts its folder:
            `read`, or `write` too, which needs `write` or `manage` access to it.
    """

    node_id: str
    access: ConversationResourceAccess
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        node_id = self.node_id

        access = self.access.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "nodeId": node_id,
                "access": access,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        node_id = d.pop("nodeId")

        access = ConversationResourceAccess(d.pop("access"))

        conversation_resource_add = cls(
            node_id=node_id,
            access=access,
        )

        conversation_resource_add.additional_properties = d
        return conversation_resource_add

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
