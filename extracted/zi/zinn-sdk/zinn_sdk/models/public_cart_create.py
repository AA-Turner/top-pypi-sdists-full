from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PublicCartCreate")


@_attrs_define
class PublicCartCreate:
    """
    Attributes:
        currency (str | Unset): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example:
            USD.
        product_line (str | Unset):
    """

    currency: str | Unset = UNSET
    product_line: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        product_line = self.product_line

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if currency is not UNSET:
            field_dict["currency"] = currency
        if product_line is not UNSET:
            field_dict["product_line"] = product_line

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency", UNSET)

        product_line = d.pop("product_line", UNSET)

        public_cart_create = cls(
            currency=currency,
            product_line=product_line,
        )

        public_cart_create.additional_properties = d
        return public_cart_create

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
