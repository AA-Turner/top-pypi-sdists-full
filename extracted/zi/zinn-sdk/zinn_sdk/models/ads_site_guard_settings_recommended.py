from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsSiteGuardSettingsRecommended")


@_attrs_define
class AdsSiteGuardSettingsRecommended:
    """
    Attributes:
        auto (bool):
        down_minutes (int):
        slow_ms (int):
        recovery_minutes (int):
    """

    auto: bool
    down_minutes: int
    slow_ms: int
    recovery_minutes: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        auto = self.auto

        down_minutes = self.down_minutes

        slow_ms = self.slow_ms

        recovery_minutes = self.recovery_minutes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "auto": auto,
                "down_minutes": down_minutes,
                "slow_ms": slow_ms,
                "recovery_minutes": recovery_minutes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        auto = d.pop("auto")

        down_minutes = d.pop("down_minutes")

        slow_ms = d.pop("slow_ms")

        recovery_minutes = d.pop("recovery_minutes")

        ads_site_guard_settings_recommended = cls(
            auto=auto,
            down_minutes=down_minutes,
            slow_ms=slow_ms,
            recovery_minutes=recovery_minutes,
        )

        ads_site_guard_settings_recommended.additional_properties = d
        return ads_site_guard_settings_recommended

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
