from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteProDiscountOfferType0")


@_attrs_define
class SiteProDiscountOfferType0:
    """
    Attributes:
        product (str | Unset):
        name (str | Unset):
    """

    product: str | Unset = UNSET
    name: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        product = self.product

        name = self.name

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if product is not UNSET:
            field_dict["product"] = product
        if name is not UNSET:
            field_dict["name"] = name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product = d.pop("product", UNSET)

        name = d.pop("name", UNSET)

        site_pro_discount_offer_type_0 = cls(
            product=product,
            name=name,
        )

        return site_pro_discount_offer_type_0
