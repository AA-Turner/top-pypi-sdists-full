from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CapturePayPalOrderBody")


@_attrs_define
class CapturePayPalOrderBody:
    """
    Attributes:
        paypal_order_id (str): The id returned by `openPayPalOrder` and completed in the browser.
    """

    paypal_order_id: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        paypal_order_id = self.paypal_order_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "paypal_order_id": paypal_order_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        paypal_order_id = d.pop("paypal_order_id")

        capture_pay_pal_order_body = cls(
            paypal_order_id=paypal_order_id,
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
