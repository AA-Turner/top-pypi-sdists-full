from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_compute_tier_price_interval import PublicComputeTierPriceInterval

T = TypeVar("T", bound="PublicComputeTierPrice")


@_attrs_define
class PublicComputeTierPrice:
    """One cadence a machine size is sold at. Integer minor units + an ISO currency code (CLAUDE.md §2.8).

    Attributes:
        interval (PublicComputeTierPriceInterval):
        amount_minor (int):
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
    """

    interval: PublicComputeTierPriceInterval
    amount_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        interval = self.interval.value

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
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
        interval = PublicComputeTierPriceInterval(d.pop("interval"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        public_compute_tier_price = cls(
            interval=interval,
            amount_minor=amount_minor,
            currency=currency,
        )

        public_compute_tier_price.additional_properties = d
        return public_compute_tier_price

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
