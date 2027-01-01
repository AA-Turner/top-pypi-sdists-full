from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.conversation_member_level import ConversationMemberLevel
from ..types import UNSET, Unset

T = TypeVar("T", bound="ConversationMember")


@_attrs_define
class ConversationMember:
    """A person's membership of a conversation. Live (`@live`): each change is
    published to the conversation's creator and members, the person added or
    removed included.

        Attributes:
            id (str): `<conversationId>:<userId>`: its live events' ID.
            org (str): The workspace (Clerk org) it belongs to.
            conversation_id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
            user_id (str): A person's ID: their Clerk user's, `user_…`.
            level (ConversationMemberLevel): What a member may do in a conversation: `read`, the only level today.
            created_by (str): Who added them: the conversation's creator.
            created_at (datetime.datetime):
            updated_at (datetime.datetime): Its last change of level; its creation until then.
            version (int): 1 at its creation, one more at each change: its `ETag`.
    """

    id: str
    org: str
    conversation_id: str
    user_id: str
    level: ConversationMemberLevel
    created_by: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    version: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        org = self.org

        conversation_id = self.conversation_id

        user_id = self.user_id

        level = self.level.value

        created_by = self.created_by

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org": org,
                "conversationId": conversation_id,
                "userId": user_id,
                "level": level,
                "createdBy": created_by,
                "createdAt": created_at,
                "updatedAt": updated_at,
                "version": version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        org = d.pop("org")

        conversation_id = d.pop("conversationId")

        user_id = d.pop("userId")

        level = ConversationMemberLevel(d.pop("level"))

        created_by = d.pop("createdBy")

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))

        version = d.pop("version")

        conversation_member = cls(
            id=id,
            org=org,
            conversation_id=conversation_id,
            user_id=user_id,
            level=level,
            created_by=created_by,
            created_at=created_at,
            updated_at=updated_at,
            version=version,
        )

        conversation_member.additional_properties = d
        return conversation_member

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
