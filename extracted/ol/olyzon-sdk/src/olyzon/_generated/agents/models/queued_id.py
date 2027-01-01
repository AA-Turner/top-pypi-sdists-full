from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="QueuedId")


@_attrs_define
class QueuedId:
    """A message as queued: its ID, which it keeps in the inbox and the record.

    Attributes:
        id (str): A message's ID: `msg_` and a UUIDv7.
        mentions_skipped (bool | Unset): `true` when the metagraph did not answer: the message is sent with its
            text as it is, and what it mentions is not opened. Absent otherwise.
    """

    id: str
    mentions_skipped: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        mentions_skipped = self.mentions_skipped

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
            }
        )
        if mentions_skipped is not UNSET:
            field_dict["mentionsSkipped"] = mentions_skipped

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        mentions_skipped = d.pop("mentionsSkipped", UNSET)

        queued_id = cls(
            id=id,
            mentions_skipped=mentions_skipped,
        )

        queued_id.additional_properties = d
        return queued_id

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
