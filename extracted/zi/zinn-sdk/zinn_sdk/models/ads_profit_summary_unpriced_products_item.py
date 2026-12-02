from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsProfitSummaryUnpricedProductsItem")


@_attrs_define
class AdsProfitSummaryUnpricedProductsItem:
    """
    Attributes:
        product_ref (str):
        sales (int):
    """

    product_ref: str
    sales: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product_ref = self.product_ref

        sales = self.sales

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product_ref": product_ref,
                "sales": sales,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_ref = d.pop("product_ref")

        sales = d.pop("sales")

        ads_profit_summary_unpriced_products_item = cls(
            product_ref=product_ref,
            sales=sales,
        )

        ads_profit_summary_unpriced_products_item.additional_properties = d
        return ads_profit_summary_unpriced_products_item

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
