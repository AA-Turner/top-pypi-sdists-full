from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_stock_pause_settings import AdsStockPauseSettings
    from ..models.ads_stock_store import AdsStockStore


T = TypeVar("T", bound="GetAdsStockPauseResponse200Data")


@_attrs_define
class GetAdsStockPauseResponse200Data:
    """
    Attributes:
        settings (AdsStockPauseSettings): za-N2 out-of-stock pause settings of one connection. Each value is the
            customer's own; `recommended` holds our Recommended defaults and `bounds` the accepted range (minutes).
        stores (list[AdsStockStore]):
    """

    settings: AdsStockPauseSettings
    stores: list[AdsStockStore]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        settings = self.settings.to_dict()

        stores = []
        for stores_item_data in self.stores:
            stores_item = stores_item_data.to_dict()
            stores.append(stores_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "settings": settings,
                "stores": stores,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_stock_pause_settings import AdsStockPauseSettings  # noqa: PLC0415
        from ..models.ads_stock_store import AdsStockStore  # noqa: PLC0415

        d = dict(src_dict)
        settings = AdsStockPauseSettings.from_dict(d.pop("settings"))

        stores = []
        _stores = d.pop("stores")
        for stores_item_data in _stores:
            stores_item = AdsStockStore.from_dict(stores_item_data)

            stores.append(stores_item)

        get_ads_stock_pause_response_200_data = cls(
            settings=settings,
            stores=stores,
        )

        get_ads_stock_pause_response_200_data.additional_properties = d
        return get_ads_stock_pause_response_200_data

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
