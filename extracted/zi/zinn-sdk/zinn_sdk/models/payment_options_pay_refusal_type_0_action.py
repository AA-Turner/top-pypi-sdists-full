from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="PaymentOptionsPayRefusalType0Action")


@_attrs_define
class PaymentOptionsPayRefusalType0Action:
    """The way forward the `409` carries as `error.refusal.action`, with the same rules: for
    `refusal.commerce.periodAlreadyPaid` a link to the order that paid the period. Absent when there is none, and for a
    reseller's client.

        Attributes:
            label_key (str):  Example: refusal.action.openPaidOrder.
            target (str):  Example: /billing/orders/0b0e8a52-6a52-4b0c-8f5e-0c5c1b1f2a11.
    """

    label_key: str
    target: str

    def to_dict(self) -> dict[str, Any]:
        label_key = self.label_key

        target = self.target

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "label_key": label_key,
                "target": target,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        label_key = d.pop("label_key")

        target = d.pop("target")

        payment_options_pay_refusal_type_0_action = cls(
            label_key=label_key,
            target=target,
        )

        return payment_options_pay_refusal_type_0_action
