from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_guard_entry_create_match_type import PluginGuardEntryCreateMatchType
from ..types import UNSET, Unset

T = TypeVar("T", bound="PluginGuardEntryCreate")


@_attrs_define
class PluginGuardEntryCreate:
    """
    Attributes:
        match_type (PluginGuardEntryCreateMatchType):
        value (str):
        reason (str | Unset):
        remove_existing (bool | Unset):  Default: True.
        enabled (bool | Unset):  Default: True.
    """

    match_type: PluginGuardEntryCreateMatchType
    value: str
    reason: str | Unset = UNSET
    remove_existing: bool | Unset = True
    enabled: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        match_type = self.match_type.value

        value = self.value

        reason = self.reason

        remove_existing = self.remove_existing

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "match_type": match_type,
                "value": value,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if remove_existing is not UNSET:
            field_dict["remove_existing"] = remove_existing
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        match_type = PluginGuardEntryCreateMatchType(d.pop("match_type"))

        value = d.pop("value")

        reason = d.pop("reason", UNSET)

        remove_existing = d.pop("remove_existing", UNSET)

        enabled = d.pop("enabled", UNSET)

        plugin_guard_entry_create = cls(
            match_type=match_type,
            value=value,
            reason=reason,
            remove_existing=remove_existing,
            enabled=enabled,
        )

        plugin_guard_entry_create.additional_properties = d
        return plugin_guard_entry_create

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
