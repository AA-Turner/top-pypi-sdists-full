from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_own_vps_web_servers_item_code import SiteOwnVpsWebServersItemCode

if TYPE_CHECKING:
    from ..models.site_own_vps_web_servers_item_prices_item import SiteOwnVpsWebServersItemPricesItem


T = TypeVar("T", bound="SiteOwnVpsWebServersItem")


@_attrs_define
class SiteOwnVpsWebServersItem:
    """
    Attributes:
        code (SiteOwnVpsWebServersItemCode):
        prices (list[SiteOwnVpsWebServersItemPricesItem]):
    """

    code: SiteOwnVpsWebServersItemCode
    prices: list[SiteOwnVpsWebServersItemPricesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "prices": prices,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_own_vps_web_servers_item_prices_item import SiteOwnVpsWebServersItemPricesItem  # noqa: PLC0415

        d = dict(src_dict)
        code = SiteOwnVpsWebServersItemCode(d.pop("code"))

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = SiteOwnVpsWebServersItemPricesItem.from_dict(prices_item_data)

            prices.append(prices_item)

        site_own_vps_web_servers_item = cls(
            code=code,
            prices=prices,
        )

        site_own_vps_web_servers_item.additional_properties = d
        return site_own_vps_web_servers_item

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
