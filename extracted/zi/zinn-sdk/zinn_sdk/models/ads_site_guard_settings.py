from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_site_guard_settings_bounds import AdsSiteGuardSettingsBounds
    from ..models.ads_site_guard_settings_recommended import AdsSiteGuardSettingsRecommended


T = TypeVar("T", bound="AdsSiteGuardSettings")


@_attrs_define
class AdsSiteGuardSettings:
    """za-207 (docs/1006 §64a): hosting-aware ads for one account. Every number is the customer's own; `recommended` holds
    our defaults (for "Reset to recommended") and `bounds` the accepted range. The guard reads the stored values.

        Attributes:
            auto (bool): Pause the ads of a site we host while it is down or slow (default on).
            down_minutes (int): Minutes down (or slow) before the ads pause.
            slow_ms (int): A response slower than this counts as slow; 0 = never pause for slowness.
            recovery_minutes (int): Minutes healthy before the ads resume.
            recommended (AdsSiteGuardSettingsRecommended):
            bounds (AdsSiteGuardSettingsBounds):
    """

    auto: bool
    down_minutes: int
    slow_ms: int
    recovery_minutes: int
    recommended: AdsSiteGuardSettingsRecommended
    bounds: AdsSiteGuardSettingsBounds
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        auto = self.auto

        down_minutes = self.down_minutes

        slow_ms = self.slow_ms

        recovery_minutes = self.recovery_minutes

        recommended = self.recommended.to_dict()

        bounds = self.bounds.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "auto": auto,
                "down_minutes": down_minutes,
                "slow_ms": slow_ms,
                "recovery_minutes": recovery_minutes,
                "recommended": recommended,
                "bounds": bounds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_site_guard_settings_bounds import AdsSiteGuardSettingsBounds  # noqa: PLC0415
        from ..models.ads_site_guard_settings_recommended import AdsSiteGuardSettingsRecommended  # noqa: PLC0415

        d = dict(src_dict)
        auto = d.pop("auto")

        down_minutes = d.pop("down_minutes")

        slow_ms = d.pop("slow_ms")

        recovery_minutes = d.pop("recovery_minutes")

        recommended = AdsSiteGuardSettingsRecommended.from_dict(d.pop("recommended"))

        bounds = AdsSiteGuardSettingsBounds.from_dict(d.pop("bounds"))

        ads_site_guard_settings = cls(
            auto=auto,
            down_minutes=down_minutes,
            slow_ms=slow_ms,
            recovery_minutes=recovery_minutes,
            recommended=recommended,
            bounds=bounds,
        )

        ads_site_guard_settings.additional_properties = d
        return ads_site_guard_settings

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
