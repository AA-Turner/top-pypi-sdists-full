from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UptimeAllowance")


@_attrs_define
class UptimeAllowance:
    """
    Attributes:
        limit (int): Monitors permitted: free_included + purchased.
        used (int): Monitors that exist, paused ones included.
        purchased (int): Capacity bought as monthly packs.
        free_included (int): Included with every account.
        pack_size (int): Monitors one purchased pack adds.
        check_interval_seconds (int | Unset): How often this organisation's monitors are checked — 60 with any pack, 300
            without. A property of the ORG, not of a monitor.
        fast_checks_available (bool | Unset): True while the organisation holds a live 50 or 200 monitor pack, so a
            monitor's `fast_checks` switch takes effect at no extra cost.
        fast_check_interval_seconds (int | Unset): The cadence a switched-on monitor gets on a 50 or 200 pack (30).
    """

    limit: int
    used: int
    purchased: int
    free_included: int
    pack_size: int
    check_interval_seconds: int | Unset = UNSET
    fast_checks_available: bool | Unset = UNSET
    fast_check_interval_seconds: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        limit = self.limit

        used = self.used

        purchased = self.purchased

        free_included = self.free_included

        pack_size = self.pack_size

        check_interval_seconds = self.check_interval_seconds

        fast_checks_available = self.fast_checks_available

        fast_check_interval_seconds = self.fast_check_interval_seconds

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "limit": limit,
                "used": used,
                "purchased": purchased,
                "free_included": free_included,
                "pack_size": pack_size,
            }
        )
        if check_interval_seconds is not UNSET:
            field_dict["check_interval_seconds"] = check_interval_seconds
        if fast_checks_available is not UNSET:
            field_dict["fast_checks_available"] = fast_checks_available
        if fast_check_interval_seconds is not UNSET:
            field_dict["fast_check_interval_seconds"] = fast_check_interval_seconds

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        limit = d.pop("limit")

        used = d.pop("used")

        purchased = d.pop("purchased")

        free_included = d.pop("free_included")

        pack_size = d.pop("pack_size")

        check_interval_seconds = d.pop("check_interval_seconds", UNSET)

        fast_checks_available = d.pop("fast_checks_available", UNSET)

        fast_check_interval_seconds = d.pop("fast_check_interval_seconds", UNSET)

        uptime_allowance = cls(
            limit=limit,
            used=used,
            purchased=purchased,
            free_included=free_included,
            pack_size=pack_size,
            check_interval_seconds=check_interval_seconds,
            fast_checks_available=fast_checks_available,
            fast_check_interval_seconds=fast_check_interval_seconds,
        )

        uptime_allowance.additional_properties = d
        return uptime_allowance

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
