from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="PublicOwnCloudOverage")


@_attrs_define
class PublicOwnCloudOverage:
    """The price of one TB of traffic beyond the included amount, in one city.

    Attributes:
        location (str): Our own city slug (`falkenstein`, `singapore`), never a supplier zone token.
        amount_minor (int): Integer minor units per TB (§2.8).
        currency (str):
    """

    location: str
    amount_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        location = self.location

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "location": location,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        location = d.pop("location")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        public_own_cloud_overage = cls(
            location=location,
            amount_minor=amount_minor,
            currency=currency,
        )

        return public_own_cloud_overage
