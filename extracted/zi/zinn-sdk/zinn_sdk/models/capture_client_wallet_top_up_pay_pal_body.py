from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="CaptureClientWalletTopUpPayPalBody")


@_attrs_define
class CaptureClientWalletTopUpPayPalBody:
    """
    Attributes:
        paypal_order_id (str): The PayPal order id (`token` on the PayPal return URL).
    """

    paypal_order_id: str

    def to_dict(self) -> dict[str, Any]:
        paypal_order_id = self.paypal_order_id

        field_dict: dict[str, Any] = {}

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

        capture_client_wallet_top_up_pay_pal_body = cls(
            paypal_order_id=paypal_order_id,
        )

        return capture_client_wallet_top_up_pay_pal_body
