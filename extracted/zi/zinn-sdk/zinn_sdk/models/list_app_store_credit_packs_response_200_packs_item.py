from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ListAppStoreCreditPacksResponse200PacksItem")


@_attrs_define
class ListAppStoreCreditPacksResponse200PacksItem:
    """
    Attributes:
        product_id (str):
        amount_minor (int):
        currency (str):
    """

    product_id: str
    amount_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product_id = self.product_id

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product_id": product_id,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_id = d.pop("product_id")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        list_app_store_credit_packs_response_200_packs_item = cls(
            product_id=product_id,
            amount_minor=amount_minor,
            currency=currency,
        )

        list_app_store_credit_packs_response_200_packs_item.additional_properties = d
        return list_app_store_credit_packs_response_200_packs_item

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
