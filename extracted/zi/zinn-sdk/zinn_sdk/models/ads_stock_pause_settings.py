from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_stock_pause_settings_bounds import AdsStockPauseSettingsBounds
    from ..models.ads_stock_pause_settings_recommended import AdsStockPauseSettingsRecommended


T = TypeVar("T", bound="AdsStockPauseSettings")


@_attrs_define
class AdsStockPauseSettings:
    """za-N2 out-of-stock pause settings of one connection. Each value is the customer's own; `recommended` holds our
    Recommended defaults and `bounds` the accepted range (minutes).

        Attributes:
            stock_pause_auto (bool):
            stock_pause_hold_minutes (int):
            stock_resume_hold_minutes (int):
            recommended (AdsStockPauseSettingsRecommended):
            bounds (AdsStockPauseSettingsBounds):
    """

    stock_pause_auto: bool
    stock_pause_hold_minutes: int
    stock_resume_hold_minutes: int
    recommended: AdsStockPauseSettingsRecommended
    bounds: AdsStockPauseSettingsBounds
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        stock_pause_auto = self.stock_pause_auto

        stock_pause_hold_minutes = self.stock_pause_hold_minutes

        stock_resume_hold_minutes = self.stock_resume_hold_minutes

        recommended = self.recommended.to_dict()

        bounds = self.bounds.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "stock_pause_auto": stock_pause_auto,
                "stock_pause_hold_minutes": stock_pause_hold_minutes,
                "stock_resume_hold_minutes": stock_resume_hold_minutes,
                "recommended": recommended,
                "bounds": bounds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_stock_pause_settings_bounds import AdsStockPauseSettingsBounds  # noqa: PLC0415
        from ..models.ads_stock_pause_settings_recommended import AdsStockPauseSettingsRecommended  # noqa: PLC0415

        d = dict(src_dict)
        stock_pause_auto = d.pop("stock_pause_auto")

        stock_pause_hold_minutes = d.pop("stock_pause_hold_minutes")

        stock_resume_hold_minutes = d.pop("stock_resume_hold_minutes")

        recommended = AdsStockPauseSettingsRecommended.from_dict(d.pop("recommended"))

        bounds = AdsStockPauseSettingsBounds.from_dict(d.pop("bounds"))

        ads_stock_pause_settings = cls(
            stock_pause_auto=stock_pause_auto,
            stock_pause_hold_minutes=stock_pause_hold_minutes,
            stock_resume_hold_minutes=stock_resume_hold_minutes,
            recommended=recommended,
            bounds=bounds,
        )

        ads_stock_pause_settings.additional_properties = d
        return ads_stock_pause_settings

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
