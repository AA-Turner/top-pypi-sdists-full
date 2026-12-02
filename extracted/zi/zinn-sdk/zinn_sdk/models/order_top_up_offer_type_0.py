from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OrderTopUpOfferType0")


@_attrs_define
class OrderTopUpOfferType0:
    """`getOrderPaymentOptions` only (DAY-0842). The credit a saved card would add so account credit pays this whole order
    (`topUpAndPayOrder`); `null` when not offered (settled, credit already covers it, a reseller's client, or the card
    rail cannot pay it).

        Attributes:
            amount_minor (int): The larger of the shortfall and the smallest card top-up.
            shortfall_minor (int): The order total less the spendable account credit.
            currency (str):
    """

    amount_minor: int
    shortfall_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        amount_minor = self.amount_minor

        shortfall_minor = self.shortfall_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "amount_minor": amount_minor,
                "shortfall_minor": shortfall_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        amount_minor = d.pop("amount_minor")

        shortfall_minor = d.pop("shortfall_minor")

        currency = d.pop("currency")

        order_top_up_offer_type_0 = cls(
            amount_minor=amount_minor,
            shortfall_minor=shortfall_minor,
            currency=currency,
        )

        order_top_up_offer_type_0.additional_properties = d
        return order_top_up_offer_type_0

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
