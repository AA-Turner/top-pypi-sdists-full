from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.order_card_payment_start_intent_kind import OrderCardPaymentStartIntentKind
from ..models.order_card_payment_start_rail import OrderCardPaymentStartRail
from ..models.order_card_payment_start_status import OrderCardPaymentStartStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="OrderCardPaymentStart")


@_attrs_define
class OrderCardPaymentStart:
    """A card payment the customer's browser confirms (CARDAUTH, DAY-0434), so a 3-D Secure challenge opens in the page.
    `covered_by_credit`: account credit pays the whole order, no card payment was opened, and the client settles with
    `payOrder`.

        Attributes:
            status (OrderCardPaymentStartStatus):
            rail (OrderCardPaymentStartRail):
            amount_minor (int): What the card is asked for, in minor units (the order total less credit).
            credit_minor (int): The account credit that pays the rest, drawn only once the card part is captured.
            currency (str):
            intent_kind (OrderCardPaymentStartIntentKind | Unset):
            client_token (str | Unset): The processor's client secret, for `confirmPayment` in the browser only. Never
                stored or logged by the client. Absent when `status` is `covered_by_credit`.
            payment_intent_id (str | Unset): The processor's payment id, posted back to `confirmOrderCardPayment`.
            publishable_key (str | Unset): The processor's publishable key for the browser library.
            card_reuse_applied (bool | Unset): True only when the customer asked to renew automatically and the market
                allows it: the processor keeps the card for off-session renewals. False is pay once; nothing is kept.
    """

    status: OrderCardPaymentStartStatus
    rail: OrderCardPaymentStartRail
    amount_minor: int
    credit_minor: int
    currency: str
    intent_kind: OrderCardPaymentStartIntentKind | Unset = UNSET
    client_token: str | Unset = UNSET
    payment_intent_id: str | Unset = UNSET
    publishable_key: str | Unset = UNSET
    card_reuse_applied: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        rail = self.rail.value

        amount_minor = self.amount_minor

        credit_minor = self.credit_minor

        currency = self.currency

        intent_kind: str | Unset = UNSET
        if not isinstance(self.intent_kind, Unset):
            intent_kind = self.intent_kind.value

        client_token = self.client_token

        payment_intent_id = self.payment_intent_id

        publishable_key = self.publishable_key

        card_reuse_applied = self.card_reuse_applied

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "rail": rail,
                "amount_minor": amount_minor,
                "credit_minor": credit_minor,
                "currency": currency,
            }
        )
        if intent_kind is not UNSET:
            field_dict["intent_kind"] = intent_kind
        if client_token is not UNSET:
            field_dict["client_token"] = client_token
        if payment_intent_id is not UNSET:
            field_dict["payment_intent_id"] = payment_intent_id
        if publishable_key is not UNSET:
            field_dict["publishable_key"] = publishable_key
        if card_reuse_applied is not UNSET:
            field_dict["card_reuse_applied"] = card_reuse_applied

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = OrderCardPaymentStartStatus(d.pop("status"))

        rail = OrderCardPaymentStartRail(d.pop("rail"))

        amount_minor = d.pop("amount_minor")

        credit_minor = d.pop("credit_minor")

        currency = d.pop("currency")

        _intent_kind = d.pop("intent_kind", UNSET)
        intent_kind: OrderCardPaymentStartIntentKind | Unset
        if isinstance(_intent_kind, Unset):
            intent_kind = UNSET
        else:
            intent_kind = OrderCardPaymentStartIntentKind(_intent_kind)

        client_token = d.pop("client_token", UNSET)

        payment_intent_id = d.pop("payment_intent_id", UNSET)

        publishable_key = d.pop("publishable_key", UNSET)

        card_reuse_applied = d.pop("card_reuse_applied", UNSET)

        order_card_payment_start = cls(
            status=status,
            rail=rail,
            amount_minor=amount_minor,
            credit_minor=credit_minor,
            currency=currency,
            intent_kind=intent_kind,
            client_token=client_token,
            payment_intent_id=payment_intent_id,
            publishable_key=publishable_key,
            card_reuse_applied=card_reuse_applied,
        )

        order_card_payment_start.additional_properties = d
        return order_card_payment_start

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
