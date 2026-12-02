from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PublicConnectedServerPricePricesItem")


@_attrs_define
class PublicConnectedServerPricePricesItem:
    """
    Attributes:
        currency (str): ISO 4217 code.
        amount_minor (int): Monthly price in integer minor units (never a float).
        version (int): The price row's version.
    """

    currency: str
    amount_minor: int
    version: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        amount_minor = self.amount_minor

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "amount_minor": amount_minor,
                "version": version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        amount_minor = d.pop("amount_minor")

        version = d.pop("version")

        public_connected_server_price_prices_item = cls(
            currency=currency,
            amount_minor=amount_minor,
            version=version,
        )

        public_connected_server_price_prices_item.additional_properties = d
        return public_connected_server_price_prices_item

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
