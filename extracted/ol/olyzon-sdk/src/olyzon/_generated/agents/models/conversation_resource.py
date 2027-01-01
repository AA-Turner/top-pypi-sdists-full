from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.conversation_resource_access import ConversationResourceAccess
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.conversation_resource_node import ConversationResourceNode


T = TypeVar("T", bound="ConversationResource")


@_attrs_define
class ConversationResource:
    """An instance open in a conversation.

    Attributes:
        conversation_id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        node_id (str): A metagraph instance's ID: its entity's prefix and a UUIDv7.
        access (ConversationResourceAccess): How the conversation holds an instance, as the sandbox mounts its folder:
            `read`, or `write` too, which needs `write` or `manage` access to it.
        created_at (datetime.datetime):
        node (ConversationResourceNode): The instance as the metagraph answered it for the caller (its `GetNode`).
        folder (str | Unset): Its folder, as the metagraph answers it (its entity's folder and its
            ID): where its files are, absent when its entity has none.
    """

    conversation_id: str
    node_id: str
    access: ConversationResourceAccess
    created_at: datetime.datetime
    node: ConversationResourceNode
    folder: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.conversation_resource_node import ConversationResourceNode  # noqa: PLC0415

        conversation_id = self.conversation_id

        node_id = self.node_id

        access = self.access.value

        created_at = self.created_at.isoformat()

        node = self.node.to_dict()

        folder = self.folder

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "conversationId": conversation_id,
                "nodeId": node_id,
                "access": access,
                "createdAt": created_at,
                "node": node,
            }
        )
        if folder is not UNSET:
            field_dict["folder"] = folder

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.conversation_resource_node import ConversationResourceNode  # noqa: PLC0415

        d = dict(src_dict)
        conversation_id = d.pop("conversationId")

        node_id = d.pop("nodeId")

        access = ConversationResourceAccess(d.pop("access"))

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        node = ConversationResourceNode.from_dict(d.pop("node"))

        folder = d.pop("folder", UNSET)

        conversation_resource = cls(
            conversation_id=conversation_id,
            node_id=node_id,
            access=access,
            created_at=created_at,
            node=node,
            folder=folder,
        )

        conversation_resource.additional_properties = d
        return conversation_resource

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
