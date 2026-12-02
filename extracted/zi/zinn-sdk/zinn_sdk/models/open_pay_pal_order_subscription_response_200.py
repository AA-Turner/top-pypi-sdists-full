from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OpenPayPalOrderSubscriptionResponse200")


@_attrs_define
class OpenPayPalOrderSubscriptionResponse200:
    """
    Attributes:
        approve_url (str): PayPal's approval page for this agreement.
        paypal_subscription_id (str): PayPal's agreement id (`I-…`).
    """

    approve_url: str
    paypal_subscription_id: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        approve_url = self.approve_url

        paypal_subscription_id = self.paypal_subscription_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "approve_url": approve_url,
                "paypal_subscription_id": paypal_subscription_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        approve_url = d.pop("approve_url")

        paypal_subscription_id = d.pop("paypal_subscription_id")

        open_pay_pal_order_subscription_response_200 = cls(
            approve_url=approve_url,
            paypal_subscription_id=paypal_subscription_id,
        )

        open_pay_pal_order_subscription_response_200.additional_properties = d
        return open_pay_pal_order_subscription_response_200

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
