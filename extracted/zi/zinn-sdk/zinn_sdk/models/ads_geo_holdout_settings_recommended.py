from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_geo_holdout_settings_recommended_mode import AdsGeoHoldoutSettingsRecommendedMode

T = TypeVar("T", bound="AdsGeoHoldoutSettingsRecommended")


@_attrs_define
class AdsGeoHoldoutSettingsRecommended:
    """
    Attributes:
        mode (AdsGeoHoldoutSettingsRecommendedMode):
        raise_pct (int):
        days (int):
        min_sales (int):
    """

    mode: AdsGeoHoldoutSettingsRecommendedMode
    raise_pct: int
    days: int
    min_sales: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        raise_pct = self.raise_pct

        days = self.days

        min_sales = self.min_sales

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
                "raise_pct": raise_pct,
                "days": days,
                "min_sales": min_sales,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mode = AdsGeoHoldoutSettingsRecommendedMode(d.pop("mode"))

        raise_pct = d.pop("raise_pct")

        days = d.pop("days")

        min_sales = d.pop("min_sales")

        ads_geo_holdout_settings_recommended = cls(
            mode=mode,
            raise_pct=raise_pct,
            days=days,
            min_sales=min_sales,
        )

        ads_geo_holdout_settings_recommended.additional_properties = d
        return ads_geo_holdout_settings_recommended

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
