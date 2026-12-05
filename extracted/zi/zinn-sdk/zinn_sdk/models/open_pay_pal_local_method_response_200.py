from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OpenPayPalLocalMethodResponse200")


@_attrs_define
class OpenPayPalLocalMethodResponse200:
    """
    Attributes:
        paypal_order_id (str):
        redirect_url (str): PayPal's `payer-action` link (the bank's page).
    """

    paypal_order_id: str
    redirect_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        paypal_order_id = self.paypal_order_id

        redirect_url = self.redirect_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "paypal_order_id": paypal_order_id,
                "redirect_url": redirect_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        paypal_order_id = d.pop("paypal_order_id")

        redirect_url = d.pop("redirect_url")

        open_pay_pal_local_method_response_200 = cls(
            paypal_order_id=paypal_order_id,
            redirect_url=redirect_url,
        )

        open_pay_pal_local_method_response_200.additional_properties = d
        return open_pay_pal_local_method_response_200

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
