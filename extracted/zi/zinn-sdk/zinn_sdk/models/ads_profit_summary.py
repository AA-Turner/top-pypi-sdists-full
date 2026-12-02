from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_profit_summary_by_currency_item import AdsProfitSummaryByCurrencyItem
    from ..models.ads_profit_summary_unpriced_products_item import AdsProfitSummaryUnpricedProductsItem


T = TypeVar("T", bound="AdsProfitSummary")


@_attrs_define
class AdsProfitSummary:
    """
    Attributes:
        days (int):
        by_currency (list[AdsProfitSummaryByCurrencyItem]):
        revenue_basis_sales (int): Sales that arrived on the revenue basis (before profit bidding was on).
        no_product_sales (int): Profit-basis sales whose provider named no product (they took default_cost_bp).
        unpriced_products (list[AdsProfitSummaryUnpricedProductsItem]):
    """

    days: int
    by_currency: list[AdsProfitSummaryByCurrencyItem]
    revenue_basis_sales: int
    no_product_sales: int
    unpriced_products: list[AdsProfitSummaryUnpricedProductsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        days = self.days

        by_currency = []
        for by_currency_item_data in self.by_currency:
            by_currency_item = by_currency_item_data.to_dict()
            by_currency.append(by_currency_item)

        revenue_basis_sales = self.revenue_basis_sales

        no_product_sales = self.no_product_sales

        unpriced_products = []
        for unpriced_products_item_data in self.unpriced_products:
            unpriced_products_item = unpriced_products_item_data.to_dict()
            unpriced_products.append(unpriced_products_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "days": days,
                "by_currency": by_currency,
                "revenue_basis_sales": revenue_basis_sales,
                "no_product_sales": no_product_sales,
                "unpriced_products": unpriced_products,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_profit_summary_by_currency_item import AdsProfitSummaryByCurrencyItem  # noqa: PLC0415
        from ..models.ads_profit_summary_unpriced_products_item import AdsProfitSummaryUnpricedProductsItem  # noqa: PLC0415

        d = dict(src_dict)
        days = d.pop("days")

        by_currency = []
        _by_currency = d.pop("by_currency")
        for by_currency_item_data in _by_currency:
            by_currency_item = AdsProfitSummaryByCurrencyItem.from_dict(by_currency_item_data)

            by_currency.append(by_currency_item)

        revenue_basis_sales = d.pop("revenue_basis_sales")

        no_product_sales = d.pop("no_product_sales")

        unpriced_products = []
        _unpriced_products = d.pop("unpriced_products")
        for unpriced_products_item_data in _unpriced_products:
            unpriced_products_item = AdsProfitSummaryUnpricedProductsItem.from_dict(unpriced_products_item_data)

            unpriced_products.append(unpriced_products_item)

        ads_profit_summary = cls(
            days=days,
            by_currency=by_currency,
            revenue_basis_sales=revenue_basis_sales,
            no_product_sales=no_product_sales,
            unpriced_products=unpriced_products,
        )

        ads_profit_summary.additional_properties = d
        return ads_profit_summary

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
