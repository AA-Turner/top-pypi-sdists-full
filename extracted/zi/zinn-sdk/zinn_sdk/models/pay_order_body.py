from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PayOrderBody")


@_attrs_define
class PayOrderBody:
    """
    Attributes:
        accept_refund_terms (bool | Unset): The customer's EXPRESS agreement that **refunds are issued as Zinn® credit**
            on their account, not to the original payment method. Asked once per organisation and wording version, before a
            payment outside the cart. `true`: the customer agreed; it is recorded. `false`: this client can ask; with no
            agreement on file the request is refused `422 REFUND_TERMS_REQUIRED` before anything is charged, so ask the
            customer and send the same request with `true`. Omitted: this client cannot ask; the payment goes on and the
            question comes at a later payment. A bill the organisation already owes (a renewal, metered use) is never
            refused for it, nor is adding credit or saving a card while one is open. ⛔ No schema `default` (a defaulted
            property becomes REQUIRED in the generated TypeScript).
        gateway (str | Unset): The rail to settle on (`stripe`, `paypal`, `nowpayments`). Omit to use the org's
            nominated payment method. `422` if it is not one of this order's `getOrderPaymentOptions`. Example: paypal.
        payment_method_id (UUID | Unset): Which of the organisation's own saved cards to charge (row 1108#28). After a
            decline ("insufficient funds") the fix is another card, and without a pick a retry charges the primary mandate,
            which is the card that was just declined. Must be one of this organisation's chargeable mandates
            (`listPaymentMethods`, `status: active`) on the rail being charged; anything else is `422` with
            `details[0].field = payment_method_id` before anything is charged, never a fall back to the primary. A pick pins
            this charge only and never changes which card is primary. Omit to charge the primary, then backup. Example:
            3f6c1a52-8e0b-4d1e-9b7a-2c5d4e6f7a81.
        credit_only (bool | Unset): The customer was told account credit covers this order and pressed Pay without
            choosing a card. When `true` no card or other gateway is ever charged for this press: if credit no longer covers
            the whole order the answer is `422` with `details[0].code = CREDIT_NO_LONGER_COVERS`, nothing drawn and nothing
            charged, so the caller re-reads the order and lets the customer choose how to pay the rest. A balance that falls
            after that check declines the remainder (`payment_failed`, credit returned) instead of reaching the primary
            saved card. Omit, or send `false`, for the ordinary press. Anything that is not a JSON boolean is `422`.
            Example: True.
        use_balance (bool | Unset): Whether account credit pays first. Omit, or send `true`, for the default: the
            balance pays first and only the rest reaches `gateway`. Send `false` when the customer's balance covers the
            order but they chose to pay by card, PayPal or crypto instead: the balance is not drawn and the chosen rail is
            charged for the whole order. An order placed with `use_credit: false` never draws the balance, whatever is sent
            here. Anything that is not a JSON boolean is `422` with `details[0].field = use_balance`; `false` together with
            `credit_only: true` is a contradiction and also `422` on `use_balance`. Nothing is drawn or charged on either
            refusal. Example: False.
        expected_usd_total_minor (int | Unset): Crypto is priced and invoiced in USD only. When `gateway` is
            `nowpayments` and the unpaid order is in another currency, the exact USD total (minor units) the customer
            confirmed from `getOrderPaymentOptions.crypto_usd.total_minor`. The order is converted to USD in place only when
            this equals the engine's current quote; otherwise `422` with `details[0].code = USD_CONFIRMATION_REQUIRED` and
            `details[0].message` = the current exact USD total, nothing charged and nothing converted. Ignored for any other
            rail or a USD order. Example: 6000.
        renew_automatically (bool | Unset): Crypto's "renew automatically" choice (D4b, as V1). When `gateway` is
            `nowpayments`, `true` or omitted (the checkbox starts ticked) is stored on the crypto payment and, once it
            settles and fulfilment creates the subscription, crypto auto-renew is turned on for it (a NOWPayments link is
            e-mailed to the billing address before each renewal; see `setSubscriptionCryptoAutoRenew`). `false` leaves it
            off. Ignored on every other rail. Anything that is not a JSON boolean counts as omitted. Example: True.
    """

    accept_refund_terms: bool | Unset = UNSET
    gateway: str | Unset = UNSET
    payment_method_id: UUID | Unset = UNSET
    credit_only: bool | Unset = UNSET
    use_balance: bool | Unset = UNSET
    expected_usd_total_minor: int | Unset = UNSET
    renew_automatically: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accept_refund_terms = self.accept_refund_terms

        gateway = self.gateway

        payment_method_id: str | Unset = UNSET
        if not isinstance(self.payment_method_id, Unset):
            payment_method_id = str(self.payment_method_id)

        credit_only = self.credit_only

        use_balance = self.use_balance

        expected_usd_total_minor = self.expected_usd_total_minor

        renew_automatically = self.renew_automatically

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if accept_refund_terms is not UNSET:
            field_dict["accept_refund_terms"] = accept_refund_terms
        if gateway is not UNSET:
            field_dict["gateway"] = gateway
        if payment_method_id is not UNSET:
            field_dict["payment_method_id"] = payment_method_id
        if credit_only is not UNSET:
            field_dict["credit_only"] = credit_only
        if use_balance is not UNSET:
            field_dict["use_balance"] = use_balance
        if expected_usd_total_minor is not UNSET:
            field_dict["expected_usd_total_minor"] = expected_usd_total_minor
        if renew_automatically is not UNSET:
            field_dict["renew_automatically"] = renew_automatically

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        accept_refund_terms = d.pop("accept_refund_terms", UNSET)

        gateway = d.pop("gateway", UNSET)

        _payment_method_id = d.pop("payment_method_id", UNSET)
        payment_method_id: UUID | Unset
        if isinstance(_payment_method_id, Unset):
            payment_method_id = UNSET
        else:
            payment_method_id = UUID(_payment_method_id)

        credit_only = d.pop("credit_only", UNSET)

        use_balance = d.pop("use_balance", UNSET)

        expected_usd_total_minor = d.pop("expected_usd_total_minor", UNSET)

        renew_automatically = d.pop("renew_automatically", UNSET)

        pay_order_body = cls(
            accept_refund_terms=accept_refund_terms,
            gateway=gateway,
            payment_method_id=payment_method_id,
            credit_only=credit_only,
            use_balance=use_balance,
            expected_usd_total_minor=expected_usd_total_minor,
            renew_automatically=renew_automatically,
        )

        pay_order_body.additional_properties = d
        return pay_order_body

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
