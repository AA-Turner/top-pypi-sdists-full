from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminPluginGuardPolicy")


@_attrs_define
class AdminPluginGuardPolicy:
    """
    Attributes:
        scan_enabled (bool):
        auto_quarantine_customers (bool):
        notify_customers (bool): Customer e-mails for finds (docs/72 D43000). Staff always see every find.
        integrity_enabled (bool):
        auto_repair_customers (bool):
        updated_by (str | Unset):
        updated_at (datetime.datetime | None | Unset):
    """

    scan_enabled: bool
    auto_quarantine_customers: bool
    notify_customers: bool
    integrity_enabled: bool
    auto_repair_customers: bool
    updated_by: str | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        scan_enabled = self.scan_enabled

        auto_quarantine_customers = self.auto_quarantine_customers

        notify_customers = self.notify_customers

        integrity_enabled = self.integrity_enabled

        auto_repair_customers = self.auto_repair_customers

        updated_by = self.updated_by

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "scan_enabled": scan_enabled,
                "auto_quarantine_customers": auto_quarantine_customers,
                "notify_customers": notify_customers,
                "integrity_enabled": integrity_enabled,
                "auto_repair_customers": auto_repair_customers,
            }
        )
        if updated_by is not UNSET:
            field_dict["updated_by"] = updated_by
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        scan_enabled = d.pop("scan_enabled")

        auto_quarantine_customers = d.pop("auto_quarantine_customers")

        notify_customers = d.pop("notify_customers")

        integrity_enabled = d.pop("integrity_enabled")

        auto_repair_customers = d.pop("auto_repair_customers")

        updated_by = d.pop("updated_by", UNSET)

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        admin_plugin_guard_policy = cls(
            scan_enabled=scan_enabled,
            auto_quarantine_customers=auto_quarantine_customers,
            notify_customers=notify_customers,
            integrity_enabled=integrity_enabled,
            auto_repair_customers=auto_repair_customers,
            updated_by=updated_by,
            updated_at=updated_at,
        )

        admin_plugin_guard_policy.additional_properties = d
        return admin_plugin_guard_policy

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
