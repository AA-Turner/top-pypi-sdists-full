from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminAbuseGuardUpdate")


@_attrs_define
class AdminAbuseGuardUpdate:
    """
    Attributes:
        enabled (bool | Unset):
        lock_existing (bool | Unset):
        note (str | Unset):
    """

    enabled: bool | Unset = UNSET
    lock_existing: bool | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        lock_existing = self.lock_existing

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if lock_existing is not UNSET:
            field_dict["lock_existing"] = lock_existing
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        lock_existing = d.pop("lock_existing", UNSET)

        note = d.pop("note", UNSET)

        admin_abuse_guard_update = cls(
            enabled=enabled,
            lock_existing=lock_existing,
            note=note,
        )

        admin_abuse_guard_update.additional_properties = d
        return admin_abuse_guard_update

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
