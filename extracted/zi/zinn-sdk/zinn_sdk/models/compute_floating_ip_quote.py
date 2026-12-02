from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeFloatingIpQuote")


@_attrs_define
class ComputeFloatingIpQuote:
    """
    Attributes:
        family (str):
        monthly_price_minor (int):
        currency (str):
    """

    family: str
    monthly_price_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        family = self.family

        monthly_price_minor = self.monthly_price_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "family": family,
                "monthly_price_minor": monthly_price_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        family = d.pop("family")

        monthly_price_minor = d.pop("monthly_price_minor")

        currency = d.pop("currency")

        compute_floating_ip_quote = cls(
            family=family,
            monthly_price_minor=monthly_price_minor,
            currency=currency,
        )

        return compute_floating_ip_quote
