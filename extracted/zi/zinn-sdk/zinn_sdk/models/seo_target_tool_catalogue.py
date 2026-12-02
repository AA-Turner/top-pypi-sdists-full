from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_target_tool_catalogue_currency import SeoTargetToolCatalogueCurrency

if TYPE_CHECKING:
    from ..models.seo_target_tool_catalogue_products_item import SeoTargetToolCatalogueProductsItem


T = TypeVar("T", bound="SeoTargetToolCatalogue")


@_attrs_define
class SeoTargetToolCatalogue:
    """
    Attributes:
        currency (SeoTargetToolCatalogueCurrency):
        balance_micros (int): The organisation's Zinn® credit balance, USD micros.
        min_run_micros (int): The smallest charge any run has (USD 0.02), USD micros.
        products (list[SeoTargetToolCatalogueProductsItem]):
    """

    currency: SeoTargetToolCatalogueCurrency
    balance_micros: int
    min_run_micros: int
    products: list[SeoTargetToolCatalogueProductsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency.value

        balance_micros = self.balance_micros

        min_run_micros = self.min_run_micros

        products = []
        for products_item_data in self.products:
            products_item = products_item_data.to_dict()
            products.append(products_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "balance_micros": balance_micros,
                "min_run_micros": min_run_micros,
                "products": products,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_target_tool_catalogue_products_item import SeoTargetToolCatalogueProductsItem  # noqa: PLC0415

        d = dict(src_dict)
        currency = SeoTargetToolCatalogueCurrency(d.pop("currency"))

        balance_micros = d.pop("balance_micros")

        min_run_micros = d.pop("min_run_micros")

        products = []
        _products = d.pop("products")
        for products_item_data in _products:
            products_item = SeoTargetToolCatalogueProductsItem.from_dict(products_item_data)

            products.append(products_item)

        seo_target_tool_catalogue = cls(
            currency=currency,
            balance_micros=balance_micros,
            min_run_micros=min_run_micros,
            products=products,
        )

        seo_target_tool_catalogue.additional_properties = d
        return seo_target_tool_catalogue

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
