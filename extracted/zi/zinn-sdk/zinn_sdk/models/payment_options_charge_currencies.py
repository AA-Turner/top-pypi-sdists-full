from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PaymentOptionsChargeCurrencies")


@_attrs_define
class PaymentOptionsChargeCurrencies:
    """The ISO currency each offered rail CHARGES in, keyed by provider code. Equal to the purchase currency for a card
    rail; `USD` for a rail that cannot present it (PayPal outside its currencies) and always `USD` for crypto (owner
    ruling 2026-11-08). The price stays in the purchase currency; the screen shows the USD figure with the local amount
    as "≈".

        Example:
            {'stripe': 'UZS', 'paypal': 'USD', 'nowpayments': 'USD'}

    """

    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        payment_options_charge_currencies = cls()

        payment_options_charge_currencies.additional_properties = d
        return payment_options_charge_currencies

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> str:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: str) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
