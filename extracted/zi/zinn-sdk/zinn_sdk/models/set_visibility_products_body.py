from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.tracked_product import TrackedProduct


T = TypeVar("T", bound="SetVisibilityProductsBody")


@_attrs_define
class SetVisibilityProductsBody:
    """
    Attributes:
        products (list[TrackedProduct] | Unset):
        merchant_names (list[str] | Unset):
    """

    products: list[TrackedProduct] | Unset = UNSET
    merchant_names: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        products: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.products, Unset):
            products = []
            for products_item_data in self.products:
                products_item = products_item_data.to_dict()
                products.append(products_item)

        merchant_names: list[str] | Unset = UNSET
        if not isinstance(self.merchant_names, Unset):
            merchant_names = self.merchant_names

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if products is not UNSET:
            field_dict["products"] = products
        if merchant_names is not UNSET:
            field_dict["merchant_names"] = merchant_names

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tracked_product import TrackedProduct  # noqa: PLC0415

        d = dict(src_dict)
        _products = d.pop("products", UNSET)
        products: list[TrackedProduct] | Unset = UNSET
        if _products is not UNSET:
            products = []
            for products_item_data in _products:
                products_item = TrackedProduct.from_dict(products_item_data)

                products.append(products_item)

        merchant_names = cast(list[str], d.pop("merchant_names", UNSET))

        set_visibility_products_body = cls(
            products=products,
            merchant_names=merchant_names,
        )

        set_visibility_products_body.additional_properties = d
        return set_visibility_products_body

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
