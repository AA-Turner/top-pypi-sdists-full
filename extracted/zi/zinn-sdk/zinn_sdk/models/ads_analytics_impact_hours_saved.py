from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_analytics_impact_hours_saved_minutes_per_change import (
        AdsAnalyticsImpactHoursSavedMinutesPerChange,
    )


T = TypeVar("T", bound="AdsAnalyticsImpactHoursSaved")


@_attrs_define
class AdsAnalyticsImpactHoursSaved:
    """
    Attributes:
        minutes (int):
        modelled (bool): Always true - an estimate from the stated minutes per change, never a measurement.
        minutes_per_change (AdsAnalyticsImpactHoursSavedMinutesPerChange):
        default_minutes (int):
    """

    minutes: int
    modelled: bool
    minutes_per_change: AdsAnalyticsImpactHoursSavedMinutesPerChange
    default_minutes: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        minutes = self.minutes

        modelled = self.modelled

        minutes_per_change = self.minutes_per_change.to_dict()

        default_minutes = self.default_minutes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "minutes": minutes,
                "modelled": modelled,
                "minutes_per_change": minutes_per_change,
                "default_minutes": default_minutes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_impact_hours_saved_minutes_per_change import (
            AdsAnalyticsImpactHoursSavedMinutesPerChange,  # noqa: PLC0415
        )

        d = dict(src_dict)
        minutes = d.pop("minutes")

        modelled = d.pop("modelled")

        minutes_per_change = AdsAnalyticsImpactHoursSavedMinutesPerChange.from_dict(d.pop("minutes_per_change"))

        default_minutes = d.pop("default_minutes")

        ads_analytics_impact_hours_saved = cls(
            minutes=minutes,
            modelled=modelled,
            minutes_per_change=minutes_per_change,
            default_minutes=default_minutes,
        )

        ads_analytics_impact_hours_saved.additional_properties = d
        return ads_analytics_impact_hours_saved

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
