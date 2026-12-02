from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MailboxRename")


@_attrs_define
class MailboxRename:
    """The new local part for `renameMailbox`. Deliberately a body of its own rather than a field on `MailboxUpdate` — a
    rename moves where mail is delivered and a resize does not, and one body for both would make them indistinguishable
    in the audit log.

        Attributes:
            local (str): The new part before the `@`. Lower-cased and trimmed by the engine.
    """

    local: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        local = self.local

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "local": local,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        local = d.pop("local")

        mailbox_rename = cls(
            local=local,
        )

        mailbox_rename.additional_properties = d
        return mailbox_rename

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
