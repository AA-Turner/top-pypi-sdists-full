from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsStockPauseSettingsRecommended")


@_attrs_define
class AdsStockPauseSettingsRecommended:
    """
    Attributes:
        stock_pause_auto (bool):
        stock_pause_hold_minutes (int):
        stock_resume_hold_minutes (int):
    """

    stock_pause_auto: bool
    stock_pause_hold_minutes: int
    stock_resume_hold_minutes: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        stock_pause_auto = self.stock_pause_auto

        stock_pause_hold_minutes = self.stock_pause_hold_minutes

        stock_resume_hold_minutes = self.stock_resume_hold_minutes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "stock_pause_auto": stock_pause_auto,
                "stock_pause_hold_minutes": stock_pause_hold_minutes,
                "stock_resume_hold_minutes": stock_resume_hold_minutes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        stock_pause_auto = d.pop("stock_pause_auto")

        stock_pause_hold_minutes = d.pop("stock_pause_hold_minutes")

        stock_resume_hold_minutes = d.pop("stock_resume_hold_minutes")

        ads_stock_pause_settings_recommended = cls(
            stock_pause_auto=stock_pause_auto,
            stock_pause_hold_minutes=stock_pause_hold_minutes,
            stock_resume_hold_minutes=stock_resume_hold_minutes,
        )

        ads_stock_pause_settings_recommended.additional_properties = d
        return ads_stock_pause_settings_recommended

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
