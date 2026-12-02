from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AuditEntryMetadata")


@_attrs_define
class AuditEntryMetadata:
    """Action-specific context. Never contains secrets. An organisation's own reader receives only the keys published for
    that row's `action`: an action with no published keys answers `{}`, and staff-entered free text (a reason, a note)
    is never included. `action`, `target`, `actor` and `ts` are always returned. (Changed 2026-10-11: this object used
    to be returned unfiltered, which exposed internal staff notes; see the API changelog in docs/09.)

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        audit_entry_metadata = cls()

        audit_entry_metadata.additional_properties = d
        return audit_entry_metadata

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
