from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ClientWalletTopUpCreate")


@_attrs_define
class ClientWalletTopUpCreate:
    """
    Attributes:
        amount_minor (int): Minor units. The ceiling is a fat-finger guard, not a business rule — your provider's own
            gateway applies the real limits.
        currency (str):
        accept_refund_terms (bool | Unset): The customer's EXPRESS agreement that **refunds are issued as Zinn® credit**
            on their account, not to the original payment method. Asked once per organisation and wording version, before a
            payment outside the cart. `true`: the customer agreed; it is recorded. `false`: this client can ask; with no
            agreement on file the request is refused `422 REFUND_TERMS_REQUIRED` before anything is charged, so ask the
            customer and send the same request with `true`. Omitted: this client cannot ask; the payment goes on and the
            question comes at a later payment. A bill the organisation already owes (a renewal, metered use) is never
            refused for it, nor is adding credit or saving a card while one is open. ⛔ No schema `default` (a defaulted
            property becomes REQUIRED in the generated TypeScript).
        idempotency_key (str | Unset): Your own replay key. Optional; when absent the server mints one, so a double-
            submit is at worst a second deliberate-looking top-up rather than a silent double charge.
        gateway (str | Unset): Which rail to take the money on — `stripe`, `paypal` or `nowpayments`. ⛔ Only meaningful
            when you buy directly from Zinn®: a reseller's client is always charged on their provider's connected gateway
            and has no choice to make, so this is ignored on that path rather than refused.
        payment_method_id (None | Unset | UUID): The saved card to charge: the `id` `POST /v1/payment-
            methods/stripe/confirm` returned for the card the customer just added (TOPUPCAP r10). That card is charged and
            nothing else. A 422 `refusal.commerce.paymentMethodCannotUsed` before anything is written or charged when it is
            not one of your chargeable Stripe cards, when `gateway` is not the card rail, or on a reseller's client wallet
            (the provider's gateway cannot charge a card saved with Zinn®). Omit it to charge your primary card.
        paypal_card (bool | Unset): You chose **Pay by card with PayPal** on the `paypal` rail: the PayPal page at
            `action_url` opens on its guest card form instead of the PayPal login. It changes which PayPal page opens, never
            what is charged. Ignored on any other rail and on a reseller's client wallet. Absent means `false`.
        ai_pack (str | Unset): ONE wallet: this top-up buys that AI credit pack (an `ai_credits` extra code from `GET
            /v1/extras`). `amount_minor` must equal the pack's price in `currency` and the credit goes into the general
            Zinn® wallet; the pack's bonus is added as a second wallet grant when the payment settles, scaled to what was
            actually credited. Untaxed here like every top-up: VAT is charged when the credit is spent. A 422 when the
            amount is not the pack's price or the code is not a pack; a 422 `refusal.wallet.aiPackNotOnClientWallet` on a
            reseller's client wallet (those accounts buy packs through `POST /v1/extras/{code}/purchase`).
    """

    amount_minor: int
    currency: str
    accept_refund_terms: bool | Unset = UNSET
    idempotency_key: str | Unset = UNSET
    gateway: str | Unset = UNSET
    payment_method_id: None | Unset | UUID = UNSET
    paypal_card: bool | Unset = UNSET
    ai_pack: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        amount_minor = self.amount_minor

        currency = self.currency

        accept_refund_terms = self.accept_refund_terms

        idempotency_key = self.idempotency_key

        gateway = self.gateway

        payment_method_id: None | str | Unset
        if isinstance(self.payment_method_id, Unset):
            payment_method_id = UNSET
        elif isinstance(self.payment_method_id, UUID):
            payment_method_id = str(self.payment_method_id)
        else:
            payment_method_id = self.payment_method_id

        paypal_card = self.paypal_card

        ai_pack = self.ai_pack

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )
        if accept_refund_terms is not UNSET:
            field_dict["accept_refund_terms"] = accept_refund_terms
        if idempotency_key is not UNSET:
            field_dict["idempotency_key"] = idempotency_key
        if gateway is not UNSET:
            field_dict["gateway"] = gateway
        if payment_method_id is not UNSET:
            field_dict["payment_method_id"] = payment_method_id
        if paypal_card is not UNSET:
            field_dict["paypal_card"] = paypal_card
        if ai_pack is not UNSET:
            field_dict["ai_pack"] = ai_pack

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        accept_refund_terms = d.pop("accept_refund_terms", UNSET)

        idempotency_key = d.pop("idempotency_key", UNSET)

        gateway = d.pop("gateway", UNSET)

        def _parse_payment_method_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                payment_method_id_type_0 = UUID(data)

                return payment_method_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        payment_method_id = _parse_payment_method_id(d.pop("payment_method_id", UNSET))

        paypal_card = d.pop("paypal_card", UNSET)

        ai_pack = d.pop("ai_pack", UNSET)

        client_wallet_top_up_create = cls(
            amount_minor=amount_minor,
            currency=currency,
            accept_refund_terms=accept_refund_terms,
            idempotency_key=idempotency_key,
            gateway=gateway,
            payment_method_id=payment_method_id,
            paypal_card=paypal_card,
            ai_pack=ai_pack,
        )

        client_wallet_top_up_create.additional_properties = d
        return client_wallet_top_up_create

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
