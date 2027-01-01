from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AttachmentContent")


@_attrs_define
class AttachmentContent:
    """An attachment with its bytes, as they were sent.

    Attributes:
        id (str): A file's ID: `fil_` and a UUIDv7, its folder in the conversation's sandbox,
            `/mnt/attachments/<id>/<name>`, which the agent can only read.
        name (str): A file's name as the person gave it: a base name, never a path (no `/`,
            nor `.` or `..` alone).
        media_type (str):
        size (int): Its size in bytes.
        message_id (str): Its message's, as the record's `person.message` entry names it.
        created_at (datetime.datetime): When its message entered the conversation.
        data (str): Its bytes, base64 in JSON.
    """

    id: str
    name: str
    media_type: str
    size: int
    message_id: str
    created_at: datetime.datetime
    data: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        media_type = self.media_type

        size = self.size

        message_id = self.message_id

        created_at = self.created_at.isoformat()

        data = self.data

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "mediaType": media_type,
                "size": size,
                "messageId": message_id,
                "createdAt": created_at,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        media_type = d.pop("mediaType")

        size = d.pop("size")

        message_id = d.pop("messageId")

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        data = d.pop("data")

        attachment_content = cls(
            id=id,
            name=name,
            media_type=media_type,
            size=size,
            message_id=message_id,
            created_at=created_at,
            data=data,
        )

        attachment_content.additional_properties = d
        return attachment_content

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
