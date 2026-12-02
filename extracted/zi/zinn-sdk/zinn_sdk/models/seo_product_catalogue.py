from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_product_catalogue_currency import SeoProductCatalogueCurrency

if TYPE_CHECKING:
    from ..models.seo_product_catalogue_products_item import SeoProductCatalogueProductsItem


T = TypeVar("T", bound="SeoProductCatalogue")


@_attrs_define
class SeoProductCatalogue:
    """
    Attributes:
        currency (SeoProductCatalogueCurrency):
        products (list[SeoProductCatalogueProductsItem]):
        cadences (list[int]): Allowed schedule periods in days.
        grid_sizes (list[int]): Allowed local grid widths.
    """

    currency: SeoProductCatalogueCurrency
    products: list[SeoProductCatalogueProductsItem]
    cadences: list[int]
    grid_sizes: list[int]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency.value

        products = []
        for products_item_data in self.products:
            products_item = products_item_data.to_dict()
            products.append(products_item)

        cadences = self.cadences

        grid_sizes = self.grid_sizes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "products": products,
                "cadences": cadences,
                "grid_sizes": grid_sizes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_product_catalogue_products_item import SeoProductCatalogueProductsItem  # noqa: PLC0415

        d = dict(src_dict)
        currency = SeoProductCatalogueCurrency(d.pop("currency"))

        products = []
        _products = d.pop("products")
        for products_item_data in _products:
            products_item = SeoProductCatalogueProductsItem.from_dict(products_item_data)

            products.append(products_item)

        cadences = cast(list[int], d.pop("cadences"))

        grid_sizes = cast(list[int], d.pop("grid_sizes"))

        seo_product_catalogue = cls(
            currency=currency,
            products=products,
            cadences=cadences,
            grid_sizes=grid_sizes,
        )

        seo_product_catalogue.additional_properties = d
        return seo_product_catalogue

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
