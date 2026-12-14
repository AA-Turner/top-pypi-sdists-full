from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.payment_options_pay_refusal_type_0_params import PaymentOptionsPayRefusalType0Params


T = TypeVar("T", bound="PaymentOptionsPayRefusalType0")


@_attrs_define
class PaymentOptionsPayRefusalType0:
    """`getOrderPaymentOptions` only. Why `payOrder` would refuse this order BEFORE any gateway is chosen, so the pay
    screen says so up front instead of collecting a card first: today `refusal.commerce.orderDomainAlreadyHosted` (the
    order would host a domain the organization already hosts on a live plan; `payOrder` answers `409` with the same
    key). `null` when nothing known refuses it. The key and params render in the reader's language; `message` is the
    English sentence.

        Attributes:
            key (str):  Example: refusal.commerce.orderDomainAlreadyHosted.
            params (PaymentOptionsPayRefusalType0Params):  Example: {'domain': 'example.com', 'plan': 'Business'}.
            message (str):
    """

    key: str
    params: PaymentOptionsPayRefusalType0Params
    message: str

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        params = self.params.to_dict()

        message = self.message

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "params": params,
                "message": message,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.payment_options_pay_refusal_type_0_params import PaymentOptionsPayRefusalType0Params  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        params = PaymentOptionsPayRefusalType0Params.from_dict(d.pop("params"))

        message = d.pop("message")

        payment_options_pay_refusal_type_0 = cls(
            key=key,
            params=params,
            message=message,
        )

        return payment_options_pay_refusal_type_0
