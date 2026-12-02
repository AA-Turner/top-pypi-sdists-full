from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PluginGuardPolicyUpdate")


@_attrs_define
class PluginGuardPolicyUpdate:
    """
    Attributes:
        scan_enabled (bool | Unset):
        auto_quarantine_customers (bool | Unset):
        notify_customers (bool | Unset):
        integrity_enabled (bool | Unset):
        auto_repair_customers (bool | Unset):
    """

    scan_enabled: bool | Unset = UNSET
    auto_quarantine_customers: bool | Unset = UNSET
    notify_customers: bool | Unset = UNSET
    integrity_enabled: bool | Unset = UNSET
    auto_repair_customers: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        scan_enabled = self.scan_enabled

        auto_quarantine_customers = self.auto_quarantine_customers

        notify_customers = self.notify_customers

        integrity_enabled = self.integrity_enabled

        auto_repair_customers = self.auto_repair_customers

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if scan_enabled is not UNSET:
            field_dict["scan_enabled"] = scan_enabled
        if auto_quarantine_customers is not UNSET:
            field_dict["auto_quarantine_customers"] = auto_quarantine_customers
        if notify_customers is not UNSET:
            field_dict["notify_customers"] = notify_customers
        if integrity_enabled is not UNSET:
            field_dict["integrity_enabled"] = integrity_enabled
        if auto_repair_customers is not UNSET:
            field_dict["auto_repair_customers"] = auto_repair_customers

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        scan_enabled = d.pop("scan_enabled", UNSET)

        auto_quarantine_customers = d.pop("auto_quarantine_customers", UNSET)

        notify_customers = d.pop("notify_customers", UNSET)

        integrity_enabled = d.pop("integrity_enabled", UNSET)

        auto_repair_customers = d.pop("auto_repair_customers", UNSET)

        plugin_guard_policy_update = cls(
            scan_enabled=scan_enabled,
            auto_quarantine_customers=auto_quarantine_customers,
            notify_customers=notify_customers,
            integrity_enabled=integrity_enabled,
            auto_repair_customers=auto_repair_customers,
        )

        plugin_guard_policy_update.additional_properties = d
        return plugin_guard_policy_update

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
