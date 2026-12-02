from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminMrrBreakdownDomainsByCurrencyItem")


@_attrs_define
class AdminMrrBreakdownDomainsByCurrencyItem:
    """
    Attributes:
        currency (str):
        monthly_minor (int):
    """

    currency: str
    monthly_minor: int

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        monthly_minor = self.monthly_minor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "currency": currency,
                "monthly_minor": monthly_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        monthly_minor = d.pop("monthly_minor")

        admin_mrr_breakdown_domains_by_currency_item = cls(
            currency=currency,
            monthly_minor=monthly_minor,
        )

        return admin_mrr_breakdown_domains_by_currency_item
