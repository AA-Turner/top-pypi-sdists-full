from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.public_connected_server_price_prices_item import PublicConnectedServerPricePricesItem


T = TypeVar("T", bound="PublicConnectedServerPrice")


@_attrs_define
class PublicConnectedServerPrice:
    """What connecting your own server costs: the first is free when `first_free`, every further one is billed monthly at
    the live row in the customer's currency.

        Attributes:
            first_free (bool): An org's first connected server is free (the billing entitlement).
            prices (list[PublicConnectedServerPricePricesItem]): The live monthly price per currency with an active row;
                empty when none.
    """

    first_free: bool
    prices: list[PublicConnectedServerPricePricesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        first_free = self.first_free

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "first_free": first_free,
                "prices": prices,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_connected_server_price_prices_item import PublicConnectedServerPricePricesItem  # noqa: PLC0415

        d = dict(src_dict)
        first_free = d.pop("first_free")

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = PublicConnectedServerPricePricesItem.from_dict(prices_item_data)

            prices.append(prices_item)

        public_connected_server_price = cls(
            first_free=first_free,
            prices=prices,
        )

        public_connected_server_price.additional_properties = d
        return public_connected_server_price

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
