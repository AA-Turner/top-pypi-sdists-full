from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.mention import Mention
    from ..models.message_file import MessageFile


T = TypeVar("T", bound="QueuedMessage")


@_attrs_define
class QueuedMessage:
    """A message waiting in the queue.

    Attributes:
        id (str): A message's ID: `msg_` and a UUIDv7.
        created_at (datetime.datetime):
        text (str | Unset): What a person says: at least one non-blank character.
        files (list[MessageFile] | Unset):
        mentions (list[Mention] | Unset): What its text mentions, opened once the agent reads it; absent when nothing,
            or when they were skipped.
    """

    id: str
    created_at: datetime.datetime
    text: str | Unset = UNSET
    files: list[MessageFile] | Unset = UNSET
    mentions: list[Mention] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.mention import Mention  # noqa: PLC0415
        from ..models.message_file import MessageFile  # noqa: PLC0415

        id = self.id

        created_at = self.created_at.isoformat()

        text = self.text

        files: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.files, Unset):
            files = []
            for files_item_data in self.files:
                files_item = files_item_data.to_dict()
                files.append(files_item)

        mentions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.mentions, Unset):
            mentions = []
            for mentions_item_data in self.mentions:
                mentions_item = mentions_item_data.to_dict()
                mentions.append(mentions_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "createdAt": created_at,
            }
        )
        if text is not UNSET:
            field_dict["text"] = text
        if files is not UNSET:
            field_dict["files"] = files
        if mentions is not UNSET:
            field_dict["mentions"] = mentions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mention import Mention  # noqa: PLC0415
        from ..models.message_file import MessageFile  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        text = d.pop("text", UNSET)

        _files = d.pop("files", UNSET)
        files: list[MessageFile] | Unset = UNSET
        if _files is not UNSET:
            files = []
            for files_item_data in _files:
                files_item = MessageFile.from_dict(files_item_data)

                files.append(files_item)

        _mentions = d.pop("mentions", UNSET)
        mentions: list[Mention] | Unset = UNSET
        if _mentions is not UNSET:
            mentions = []
            for mentions_item_data in _mentions:
                mentions_item = Mention.from_dict(mentions_item_data)

                mentions.append(mentions_item)

        queued_message = cls(
            id=id,
            created_at=created_at,
            text=text,
            files=files,
            mentions=mentions,
        )

        queued_message.additional_properties = d
        return queued_message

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
