from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_stock_pause_settings import AdsStockPauseSettings


T = TypeVar("T", bound="UpdateAdsStockPauseResponse200Data")


@_attrs_define
class UpdateAdsStockPauseResponse200Data:
    """
    Attributes:
        settings (AdsStockPauseSettings): za-N2 out-of-stock pause settings of one connection. Each value is the
            customer's own; `recommended` holds our Recommended defaults and `bounds` the accepted range (minutes).
    """

    settings: AdsStockPauseSettings
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        settings = self.settings.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "settings": settings,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_stock_pause_settings import AdsStockPauseSettings  # noqa: PLC0415

        d = dict(src_dict)
        settings = AdsStockPauseSettings.from_dict(d.pop("settings"))

        update_ads_stock_pause_response_200_data = cls(
            settings=settings,
        )

        update_ads_stock_pause_response_200_data.additional_properties = d
        return update_ads_stock_pause_response_200_data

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
