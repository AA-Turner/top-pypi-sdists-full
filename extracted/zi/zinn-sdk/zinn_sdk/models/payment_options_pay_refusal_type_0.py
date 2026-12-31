from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.payment_options_pay_refusal_type_0_action import PaymentOptionsPayRefusalType0Action
    from ..models.payment_options_pay_refusal_type_0_params import PaymentOptionsPayRefusalType0Params


T = TypeVar("T", bound="PaymentOptionsPayRefusalType0")


@_attrs_define
class PaymentOptionsPayRefusalType0:
    """`getOrderPaymentOptions` only. Why `payOrder` would refuse this order BEFORE any gateway is chosen, so the pay
    screen says so up front instead of collecting a card first: `refusal.commerce.orderDomainAlreadyHosted` (the order
    would host a domain the organization already hosts on a live plan) or `refusal.commerce.periodAlreadyPaid` (another
    order already paid the plan period this order sells). `payOrder` answers `409` with the same key. `null` when
    nothing known refuses it. The key and params render in the reader's language; `message` is the English sentence.

        Attributes:
            key (str):  Example: refusal.commerce.orderDomainAlreadyHosted.
            params (PaymentOptionsPayRefusalType0Params):  Example: {'domain': 'example.com', 'plan': 'Business'}.
            message (str):
            action (PaymentOptionsPayRefusalType0Action | Unset): The way forward the `409` carries as
                `error.refusal.action`, with the same rules: for `refusal.commerce.periodAlreadyPaid` a link to the order that
                paid the period. Absent when there is none, and for a reseller's client.
    """

    key: str
    params: PaymentOptionsPayRefusalType0Params
    message: str
    action: PaymentOptionsPayRefusalType0Action | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        params = self.params.to_dict()

        message = self.message

        action: dict[str, Any] | Unset = UNSET
        if not isinstance(self.action, Unset):
            action = self.action.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "params": params,
                "message": message,
            }
        )
        if action is not UNSET:
            field_dict["action"] = action

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.payment_options_pay_refusal_type_0_action import PaymentOptionsPayRefusalType0Action  # noqa: PLC0415
        from ..models.payment_options_pay_refusal_type_0_params import PaymentOptionsPayRefusalType0Params  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        params = PaymentOptionsPayRefusalType0Params.from_dict(d.pop("params"))

        message = d.pop("message")

        _action = d.pop("action", UNSET)
        action: PaymentOptionsPayRefusalType0Action | Unset
        if isinstance(_action, Unset):
            action = UNSET
        else:
            action = PaymentOptionsPayRefusalType0Action.from_dict(_action)

        payment_options_pay_refusal_type_0 = cls(
            key=key,
            params=params,
            message=message,
            action=action,
        )

        return payment_options_pay_refusal_type_0
