from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CapturePayPalOrderBody")


@_attrs_define
class CapturePayPalOrderBody:
    """
    Attributes:
        paypal_order_id (str): The id returned by `openPayPalOrder` and completed in the browser.
        renew_by_hand (bool | Unset): `true` when the buyer chose "Pay this time only" instead of "Save PayPal and renew
            automatically". A captured payment then records the choice and the subscription the order creates renews by hand
            (an invoice each period). Default: False.
    """

    paypal_order_id: str
    renew_by_hand: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        paypal_order_id = self.paypal_order_id

        renew_by_hand = self.renew_by_hand

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "paypal_order_id": paypal_order_id,
            }
        )
        if renew_by_hand is not UNSET:
            field_dict["renew_by_hand"] = renew_by_hand

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        paypal_order_id = d.pop("paypal_order_id")

        renew_by_hand = d.pop("renew_by_hand", UNSET)

        capture_pay_pal_order_body = cls(
            paypal_order_id=paypal_order_id,
            renew_by_hand=renew_by_hand,
        )

        capture_pay_pal_order_body.additional_properties = d
        return capture_pay_pal_order_body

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
