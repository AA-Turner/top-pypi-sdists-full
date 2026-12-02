from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_v2_catalogue_owned_item import SeoV2CatalogueOwnedItem
    from ..models.seo_v2_catalogue_products_item import SeoV2CatalogueProductsItem


T = TypeVar("T", bound="SeoV2Catalogue")


@_attrs_define
class SeoV2Catalogue:
    """
    Attributes:
        products (list[SeoV2CatalogueProductsItem]):
        owned (list[SeoV2CatalogueOwnedItem]):
    """

    products: list[SeoV2CatalogueProductsItem]
    owned: list[SeoV2CatalogueOwnedItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        products = []
        for products_item_data in self.products:
            products_item = products_item_data.to_dict()
            products.append(products_item)

        owned = []
        for owned_item_data in self.owned:
            owned_item = owned_item_data.to_dict()
            owned.append(owned_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "products": products,
                "owned": owned,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_v2_catalogue_owned_item import SeoV2CatalogueOwnedItem  # noqa: PLC0415
        from ..models.seo_v2_catalogue_products_item import SeoV2CatalogueProductsItem  # noqa: PLC0415

        d = dict(src_dict)
        products = []
        _products = d.pop("products")
        for products_item_data in _products:
            products_item = SeoV2CatalogueProductsItem.from_dict(products_item_data)

            products.append(products_item)

        owned = []
        _owned = d.pop("owned")
        for owned_item_data in _owned:
            owned_item = SeoV2CatalogueOwnedItem.from_dict(owned_item_data)

            owned.append(owned_item)

        seo_v2_catalogue = cls(
            products=products,
            owned=owned,
        )

        seo_v2_catalogue.additional_properties = d
        return seo_v2_catalogue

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
