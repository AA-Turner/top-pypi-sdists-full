from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsProductCost")


@_attrs_define
class AdsProductCost:
    """What one product / plan costs the customer, in integer minor units (za-189).

    Attributes:
        product_ref (str): The provider's id: Stripe metadata.product (or zinn_product / plan), Paddle product id,
            Freemius plan id.
        cost_minor (int):
        currency (str):
        label (str | Unset):
    """

    product_ref: str
    cost_minor: int
    currency: str
    label: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product_ref = self.product_ref

        cost_minor = self.cost_minor

        currency = self.currency

        label = self.label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product_ref": product_ref,
                "cost_minor": cost_minor,
                "currency": currency,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_ref = d.pop("product_ref")

        cost_minor = d.pop("cost_minor")

        currency = d.pop("currency")

        label = d.pop("label", UNSET)

        ads_product_cost = cls(
            product_ref=product_ref,
            cost_minor=cost_minor,
            currency=currency,
            label=label,
        )

        ads_product_cost.additional_properties = d
        return ads_product_cost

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
