from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SentMessage")


@_attrs_define
class SentMessage:
    """A message as stored: its ID, and its entry in the conversation's record.

    Attributes:
        id (str): A message's ID: `msg_` and a UUIDv7.
        seq (int): Its position in the conversation's record, from 1.
        mentions_skipped (bool | Unset): `true` when the metagraph did not answer: the message is sent with its
            text as it is, and what it mentions is not opened. Absent otherwise.
    """

    id: str
    seq: int
    mentions_skipped: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        seq = self.seq

        mentions_skipped = self.mentions_skipped

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "seq": seq,
            }
        )
        if mentions_skipped is not UNSET:
            field_dict["mentionsSkipped"] = mentions_skipped

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        seq = d.pop("seq")

        mentions_skipped = d.pop("mentionsSkipped", UNSET)

        sent_message = cls(
            id=id,
            seq=seq,
            mentions_skipped=mentions_skipped,
        )

        sent_message.additional_properties = d
        return sent_message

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
