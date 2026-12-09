from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.offer_price_from_type_0_interval import OfferPriceFromType0Interval

T = TypeVar("T", bound="OfferPriceFromType0")


@_attrs_define
class OfferPriceFromType0:
    """The live cheapest monthly price of the product line (or CDN Enterprise rung) a product-line offer sells, read from
    the catalogue at request time, in the reader's billing currency when the catalogue prices it there, else USD.
    Integer minor units (never a float). Null on every other offer. A line that is off sale earns no offer at all, so a
    card never shows a price for something not sold.

        Attributes:
            amount_minor (int):  Example: 999.
            currency (str):  Example: USD.
            interval (OfferPriceFromType0Interval):
    """

    amount_minor: int
    currency: str
    interval: OfferPriceFromType0Interval
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        amount_minor = self.amount_minor

        currency = self.currency

        interval = self.interval.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "amount_minor": amount_minor,
                "currency": currency,
                "interval": interval,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        interval = OfferPriceFromType0Interval(d.pop("interval"))

        offer_price_from_type_0 = cls(
            amount_minor=amount_minor,
            currency=currency,
            interval=interval,
        )

        offer_price_from_type_0.additional_properties = d
        return offer_price_from_type_0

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
