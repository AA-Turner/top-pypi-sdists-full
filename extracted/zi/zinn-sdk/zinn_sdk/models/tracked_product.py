from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TrackedProduct")


@_attrs_define
class TrackedProduct:
    """One product to price-track. `title` is literally the marketplace search term, so it should read as a shopper would
    type it. `asin` is optional and Amazon-only — a customer selling only through their own shop has none.

        Attributes:
            title (str):
            sku (str | Unset): The customer's own reference. Never sent to a marketplace — it exists so a row on our screen
                matches a row in their shop admin.
            asin (str | Unset):
    """

    title: str
    sku: str | Unset = UNSET
    asin: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        sku = self.sku

        asin = self.asin

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "title": title,
            }
        )
        if sku is not UNSET:
            field_dict["sku"] = sku
        if asin is not UNSET:
            field_dict["asin"] = asin

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        title = d.pop("title")

        sku = d.pop("sku", UNSET)

        asin = d.pop("asin", UNSET)

        tracked_product = cls(
            title=title,
            sku=sku,
            asin=asin,
        )

        tracked_product.additional_properties = d
        return tracked_product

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
