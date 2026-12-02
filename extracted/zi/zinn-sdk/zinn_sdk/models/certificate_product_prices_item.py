from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="CertificateProductPricesItem")


@_attrs_define
class CertificateProductPricesItem:
    """
    Attributes:
        period_years (int):
        amount_minor (int):
    """

    period_years: int
    amount_minor: int

    def to_dict(self) -> dict[str, Any]:
        period_years = self.period_years

        amount_minor = self.amount_minor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "period_years": period_years,
                "amount_minor": amount_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        period_years = d.pop("period_years")

        amount_minor = d.pop("amount_minor")

        certificate_product_prices_item = cls(
            period_years=period_years,
            amount_minor=amount_minor,
        )

        return certificate_product_prices_item
