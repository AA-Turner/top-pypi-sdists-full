from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.new_file import NewFile


T = TypeVar("T", bound="NewMessage")


@_attrs_define
class NewMessage:
    """A message to send to the conversation's agent: its text, its files, or
    both (400 with neither). At most 10 files and 40 MB of them; the agent
    finds each in the conversation's sandbox, and the message lists where.
    Each instance its text mentions (`Mention`) must be one its sender sees
    (400 otherwise, and for an unknown kind), and is opened in the
    conversation, `read`, once the agent reads the message. Each file its text
    mentions must be one of `listAttachments` (400 otherwise); the message
    lists where it is as it does its own files, with which it counts in the
    limits above.

        Attributes:
            idempotency_key (str): A UUIDv7 the sender makes for each message, and sends again with every retry
                of it: a retried send answers the message already stored.
            text (str | Unset): What a person says: at least one non-blank character.
            files (list[NewFile] | Unset):
    """

    idempotency_key: str
    text: str | Unset = UNSET
    files: list[NewFile] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.new_file import NewFile  # noqa: PLC0415

        idempotency_key = self.idempotency_key

        text = self.text

        files: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.files, Unset):
            files = []
            for files_item_data in self.files:
                files_item = files_item_data.to_dict()
                files.append(files_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "idempotencyKey": idempotency_key,
            }
        )
        if text is not UNSET:
            field_dict["text"] = text
        if files is not UNSET:
            field_dict["files"] = files

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.new_file import NewFile  # noqa: PLC0415

        d = dict(src_dict)
        idempotency_key = d.pop("idempotencyKey")

        text = d.pop("text", UNSET)

        _files = d.pop("files", UNSET)
        files: list[NewFile] | Unset = UNSET
        if _files is not UNSET:
            files = []
            for files_item_data in _files:
                files_item = NewFile.from_dict(files_item_data)

                files.append(files_item)

        new_message = cls(
            idempotency_key=idempotency_key,
            text=text,
            files=files,
        )

        new_message.additional_properties = d
        return new_message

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
