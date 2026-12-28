from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.order_card_payment_result_status import OrderCardPaymentResultStatus
from ..models.payment_decline_class import PaymentDeclineClass
from ..types import UNSET, Unset

T = TypeVar("T", bound="OrderCardPaymentResult")


@_attrs_define
class OrderCardPaymentResult:
    """The order after the engine re-read the card payment from the processor. `paid`: settled. `requires_action`: the
    browser still has a step to finish (3-D Secure). `processing`: the processor has not decided; the webhook settles
    it. `held`: money was captured but cannot settle this order as recorded (another payment paid it, or the amount
    changed); staff were told and nothing is refunded automatically. `payment_failed`: nothing was taken; read
    `failure_class` and offer `other_rails`.

        Attributes:
            status (OrderCardPaymentResultStatus):
            settled (bool):
            order_status (str | Unset):
            failure_class (PaymentDeclineClass | Unset): Why a payment did not go through, named for what the customer can
                do about it (`engine.commerce.payment_help.NoticeClass`). `processing`: our side or the gateway's, not the
                customer's card. `unknown`: not positively identified, so nothing is guessed. `card_postcode`: the billing
                postcode did not match the one the card's bank holds. `other_method`: this card will not go through; another
                card or way to pay can.
            recurring_refused (bool | Unset): On `payment_failed` only. The declined payment asked to keep the card and the
                bank refused it with a decline code that can mean it refused automatic renewal (`do_not_honor`,
                `transaction_not_allowed`, `service_not_allowed`, `card_not_supported`, a revoked authorization); a plain
                `generic_decline` is false. The pay step switches to a one-time payment, says why, and offers PayPal or crypto
                to renew automatically.
            other_rails (list[str] | Unset): The other gateways this order may be paid on (`getOrderPaymentOptions`).
    """

    status: OrderCardPaymentResultStatus
    settled: bool
    order_status: str | Unset = UNSET
    failure_class: PaymentDeclineClass | Unset = UNSET
    recurring_refused: bool | Unset = UNSET
    other_rails: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        settled = self.settled

        order_status = self.order_status

        failure_class: str | Unset = UNSET
        if not isinstance(self.failure_class, Unset):
            failure_class = self.failure_class.value

        recurring_refused = self.recurring_refused

        other_rails: list[str] | Unset = UNSET
        if not isinstance(self.other_rails, Unset):
            other_rails = self.other_rails

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "settled": settled,
            }
        )
        if order_status is not UNSET:
            field_dict["order_status"] = order_status
        if failure_class is not UNSET:
            field_dict["failure_class"] = failure_class
        if recurring_refused is not UNSET:
            field_dict["recurring_refused"] = recurring_refused
        if other_rails is not UNSET:
            field_dict["other_rails"] = other_rails

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = OrderCardPaymentResultStatus(d.pop("status"))

        settled = d.pop("settled")

        order_status = d.pop("order_status", UNSET)

        _failure_class = d.pop("failure_class", UNSET)
        failure_class: PaymentDeclineClass | Unset
        if isinstance(_failure_class, Unset):
            failure_class = UNSET
        else:
            failure_class = PaymentDeclineClass(_failure_class)

        recurring_refused = d.pop("recurring_refused", UNSET)

        other_rails = cast(list[str], d.pop("other_rails", UNSET))

        order_card_payment_result = cls(
            status=status,
            settled=settled,
            order_status=order_status,
            failure_class=failure_class,
            recurring_refused=recurring_refused,
            other_rails=other_rails,
        )

        order_card_payment_result.additional_properties = d
        return order_card_payment_result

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
