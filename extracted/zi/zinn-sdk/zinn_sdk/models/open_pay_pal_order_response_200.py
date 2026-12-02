from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="OpenPayPalOrderResponse200")


@_attrs_define
class OpenPayPalOrderResponse200:
    """
    Attributes:
        paypal_order_id (str): PayPal's order id, for `createOrder` in the JS SDK.
        amount_minor (int | Unset): What the PayPal order was opened for, in minor units (the total less any credit).
        credit_minor (int | Unset): The account credit that pays the rest, in minor units; 0 when none.
    """

    paypal_order_id: str
    amount_minor: int | Unset = UNSET
    credit_minor: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        paypal_order_id = self.paypal_order_id

        amount_minor = self.amount_minor

        credit_minor = self.credit_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "paypal_order_id": paypal_order_id,
            }
        )
        if amount_minor is not UNSET:
            field_dict["amount_minor"] = amount_minor
        if credit_minor is not UNSET:
            field_dict["credit_minor"] = credit_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        paypal_order_id = d.pop("paypal_order_id")

        amount_minor = d.pop("amount_minor", UNSET)

        credit_minor = d.pop("credit_minor", UNSET)

        open_pay_pal_order_response_200 = cls(
            paypal_order_id=paypal_order_id,
            amount_minor=amount_minor,
            credit_minor=credit_minor,
        )

        open_pay_pal_order_response_200.additional_properties = d
        return open_pay_pal_order_response_200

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
