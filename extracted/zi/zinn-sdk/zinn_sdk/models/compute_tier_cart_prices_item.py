from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.compute_tier_cart_prices_item_interval import ComputeTierCartPricesItemInterval

T = TypeVar("T", bound="ComputeTierCartPricesItem")


@_attrs_define
class ComputeTierCartPricesItem:
    """
    Attributes:
        interval (ComputeTierCartPricesItemInterval):
        amount_minor (int): The price, minor units.
        currency (str): ISO 4217 code of `amount_minor`.
    """

    interval: ComputeTierCartPricesItemInterval
    amount_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        interval = self.interval.value

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "interval": interval,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        interval = ComputeTierCartPricesItemInterval(d.pop("interval"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        compute_tier_cart_prices_item = cls(
            interval=interval,
            amount_minor=amount_minor,
            currency=currency,
        )

        return compute_tier_cart_prices_item
