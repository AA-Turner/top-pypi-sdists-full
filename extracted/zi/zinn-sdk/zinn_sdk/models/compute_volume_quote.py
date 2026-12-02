from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeVolumeQuote")


@_attrs_define
class ComputeVolumeQuote:
    """
    Attributes:
        size_gib (int):
        monthly_price_minor (int):
        currency (str):
    """

    size_gib: int
    monthly_price_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        size_gib = self.size_gib

        monthly_price_minor = self.monthly_price_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "size_gib": size_gib,
                "monthly_price_minor": monthly_price_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        size_gib = d.pop("size_gib")

        monthly_price_minor = d.pop("monthly_price_minor")

        currency = d.pop("currency")

        compute_volume_quote = cls(
            size_gib=size_gib,
            monthly_price_minor=monthly_price_minor,
            currency=currency,
        )

        return compute_volume_quote
