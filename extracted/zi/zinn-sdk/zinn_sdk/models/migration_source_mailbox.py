from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MigrationSourceMailbox")


@_attrs_define
class MigrationSourceMailbox:
    """
    Attributes:
        address (str):
        size_bytes (int):
        messages (int): The panel's estimate. The IMAP sync counts for real; this is here so the customer can see what
            is about to move.
        has_password (bool): Whether a usable password was supplied for this mailbox. ⛔ `false` is a **blocking**
            condition surfaced on the form, not a warning logged hours later when the sync reaches this address.
    """

    address: str
    size_bytes: int
    messages: int
    has_password: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        address = self.address

        size_bytes = self.size_bytes

        messages = self.messages

        has_password = self.has_password

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "address": address,
                "size_bytes": size_bytes,
                "messages": messages,
                "has_password": has_password,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        address = d.pop("address")

        size_bytes = d.pop("size_bytes")

        messages = d.pop("messages")

        has_password = d.pop("has_password")

        migration_source_mailbox = cls(
            address=address,
            size_bytes=size_bytes,
            messages=messages,
            has_password=has_password,
        )

        migration_source_mailbox.additional_properties = d
        return migration_source_mailbox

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
