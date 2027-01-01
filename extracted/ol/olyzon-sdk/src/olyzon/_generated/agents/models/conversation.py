from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.conversation_access import ConversationAccess
from ..models.conversation_status import ConversationStatus
from ..models.mode import Mode
from ..types import UNSET, Unset

T = TypeVar("T", bound="Conversation")


@_attrs_define
class Conversation:
    """A conversation of the session's org. Live (`@live`): each change of its
    fields, its status included, is published to its creator and members
    (`watchConversations`, `watchConversation` in the TypeScript SDK), never
    each entry of its record, which `streamConversation` follows.

        Attributes:
            id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
            org (str): The workspace (Clerk org) it belongs to.
            title (str): A title shown in lists: at least one non-blank character, stored trimmed.
            mode (Mode): What a conversation's agent is composed from: `general`, the base agent,
                the only one. The same list as `@olyzon/agents-models`' `Mode`.
            status (ConversationStatus): What a conversation's agent is doing: `running` a turn; `idle` once it
                ended; `waiting` on its person's answer or decision; `failed` when its last
                turn failed or was lost, until the next one starts. The same list as
                `@olyzon/agents-models`' `Status`.
            created_by (str): Who created it: the session's subject, a person (`user_…`) or an org's
                API key. With `agents:write`, its creator changes and deletes it.
            created_at (datetime.datetime):
            updated_at (datetime.datetime): Its last change; its creation until then.
            version (int): 1 at its creation, one more at each change: its `ETag`.
            access (ConversationAccess): What a session may read of a conversation: see `Conversation.access`.
            description (str | Unset): What the conversation is about, for people.
    """

    id: str
    org: str
    title: str
    mode: Mode
    status: ConversationStatus
    created_by: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    version: int
    access: ConversationAccess
    description: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        org = self.org

        title = self.title

        mode = self.mode.value

        status = self.status.value

        created_by = self.created_by

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        version = self.version

        access = self.access.value

        description = self.description

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org": org,
                "title": title,
                "mode": mode,
                "status": status,
                "createdBy": created_by,
                "createdAt": created_at,
                "updatedAt": updated_at,
                "version": version,
                "access": access,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        org = d.pop("org")

        title = d.pop("title")

        mode = Mode(d.pop("mode"))

        status = ConversationStatus(d.pop("status"))

        created_by = d.pop("createdBy")

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))

        version = d.pop("version")

        access = ConversationAccess(d.pop("access"))

        description = d.pop("description", UNSET)

        conversation = cls(
            id=id,
            org=org,
            title=title,
            mode=mode,
            status=status,
            created_by=created_by,
            created_at=created_at,
            updated_at=updated_at,
            version=version,
            access=access,
            description=description,
        )

        conversation.additional_properties = d
        return conversation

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
