from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_geo_holdout_settings_mode import AdsGeoHoldoutSettingsMode

if TYPE_CHECKING:
    from ..models.ads_geo_holdout_settings_bounds import AdsGeoHoldoutSettingsBounds
    from ..models.ads_geo_holdout_settings_recommended import AdsGeoHoldoutSettingsRecommended


T = TypeVar("T", bound="AdsGeoHoldoutSettings")


@_attrs_define
class AdsGeoHoldoutSettings:
    """The customer's geo hold-out thresholds (za-202); Recommended where never set.

    Attributes:
        mode (AdsGeoHoldoutSettingsMode):
        raise_pct (int): A budget raise of at least this many percent gets a test first.
        days (int): Days one country is held out.
        min_sales (int): First-party sales needed in the baseline.
        recommended (AdsGeoHoldoutSettingsRecommended):
        bounds (AdsGeoHoldoutSettingsBounds):
    """

    mode: AdsGeoHoldoutSettingsMode
    raise_pct: int
    days: int
    min_sales: int
    recommended: AdsGeoHoldoutSettingsRecommended
    bounds: AdsGeoHoldoutSettingsBounds
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        raise_pct = self.raise_pct

        days = self.days

        min_sales = self.min_sales

        recommended = self.recommended.to_dict()

        bounds = self.bounds.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
                "raise_pct": raise_pct,
                "days": days,
                "min_sales": min_sales,
                "recommended": recommended,
                "bounds": bounds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_geo_holdout_settings_bounds import AdsGeoHoldoutSettingsBounds  # noqa: PLC0415
        from ..models.ads_geo_holdout_settings_recommended import AdsGeoHoldoutSettingsRecommended  # noqa: PLC0415

        d = dict(src_dict)
        mode = AdsGeoHoldoutSettingsMode(d.pop("mode"))

        raise_pct = d.pop("raise_pct")

        days = d.pop("days")

        min_sales = d.pop("min_sales")

        recommended = AdsGeoHoldoutSettingsRecommended.from_dict(d.pop("recommended"))

        bounds = AdsGeoHoldoutSettingsBounds.from_dict(d.pop("bounds"))

        ads_geo_holdout_settings = cls(
            mode=mode,
            raise_pct=raise_pct,
            days=days,
            min_sales=min_sales,
            recommended=recommended,
            bounds=bounds,
        )

        ads_geo_holdout_settings.additional_properties = d
        return ads_geo_holdout_settings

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
