from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsProfitSummaryByCurrencyItem")


@_attrs_define
class AdsProfitSummaryByCurrencyItem:
    """
    Attributes:
        currency (str):
        sales (int):
        revenue_minor (int):
        margin_minor (int):
        cost_minor (int):
        fee_minor (int):
        tax_minor (int):
    """

    currency: str
    sales: int
    revenue_minor: int
    margin_minor: int
    cost_minor: int
    fee_minor: int
    tax_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        sales = self.sales

        revenue_minor = self.revenue_minor

        margin_minor = self.margin_minor

        cost_minor = self.cost_minor

        fee_minor = self.fee_minor

        tax_minor = self.tax_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "sales": sales,
                "revenue_minor": revenue_minor,
                "margin_minor": margin_minor,
                "cost_minor": cost_minor,
                "fee_minor": fee_minor,
                "tax_minor": tax_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        sales = d.pop("sales")

        revenue_minor = d.pop("revenue_minor")

        margin_minor = d.pop("margin_minor")

        cost_minor = d.pop("cost_minor")

        fee_minor = d.pop("fee_minor")

        tax_minor = d.pop("tax_minor")

        ads_profit_summary_by_currency_item = cls(
            currency=currency,
            sales=sales,
            revenue_minor=revenue_minor,
            margin_minor=margin_minor,
            cost_minor=cost_minor,
            fee_minor=fee_minor,
            tax_minor=tax_minor,
        )

        ads_profit_summary_by_currency_item.additional_properties = d
        return ads_profit_summary_by_currency_item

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
