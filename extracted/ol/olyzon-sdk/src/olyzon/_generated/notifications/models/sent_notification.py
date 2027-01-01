from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SentNotification")


@_attrs_define
class SentNotification:
    """What a send did.

    Attributes:
        id (str): A notification's ID: `ntf_` and a UUIDv7.
        recipients (int): How many people it reached: their inbox items, new or grouped.
        duplicate (bool): Whether an earlier send with the same type and `dedupKey` had it.
    """

    id: str
    recipients: int
    duplicate: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        recipients = self.recipients

        duplicate = self.duplicate

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "recipients": recipients,
                "duplicate": duplicate,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        recipients = d.pop("recipients")

        duplicate = d.pop("duplicate")

        sent_notification = cls(
            id=id,
            recipients=recipients,
            duplicate=duplicate,
        )

        sent_notification.additional_properties = d
        return sent_notification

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
