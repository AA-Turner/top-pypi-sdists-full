from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.checkout_request_availability_tokens import CheckoutRequestAvailabilityTokens
    from ..models.checkout_request_registry_data import CheckoutRequestRegistryData
    from ..models.registrant import Registrant


T = TypeVar("T", bound="CheckoutRequest")


@_attrs_define
class CheckoutRequest:
    """
    Attributes:
        prompt_source (str | Unset): The in-app offer that led here, as `offer:<offer key>@<placement>` (written by the
            dashboard when a customer clicks an offer). Optional; blank means none. Kept on the order it produces, once: a
            retried request that returns the same order never re-attributes it. Any other shape is a `422`. Example:
            offer:agency@offer_panel.
        registrant (None | Registrant | Unset): The owner of any domain this basket registers or transfers. Optional
            when the organization already has a complete default registrant (`getDefaultRegistrant`); when sent, it
            **becomes** that default, in the same transaction as the placement. Without either, a basket holding a
            `domain_register` or `domain_transfer` line is refused `422 REGISTRANT_REQUIRED` before anything is placed or
            charged. Ignored on an idempotent replay.
        registry_data (CheckoutRequestRegistryData | Unset): Q10 — `domain_name` → the fields that domain's registry
            demands beyond the registrant (`getTldRequirements` lists them per extension: ID / tax / company numbers, `.us`
            nexus, `.ca` legal type, registry acceptances …). Every `domain_register` / `domain_transfer` line is checked
            against its extension BEFORE anything is placed; a missing or invalid value is `422 REGISTRY_DATA_REQUIRED` with
            one `details[]` entry per problem (`domain`, `field`, `code`). Keys an extension does not declare are dropped.
            Write-only: never echoed on an order.
        billing_country (None | str | Unset): ISO 3166-1 alpha-2 country for the tax jurisdiction. Example: GB.
        availability_tokens (CheckoutRequestAvailabilityTokens | Unset): `domain_name` → the availability token issued
            by the domain search endpoint. Required for every `domain_register` line; each is re-verified at checkout and a
            stale one is a `409`.
        gateway (None | str | Unset): The payment rail the customer chose at checkout — one of the codes
            `getPaymentOptions` returned for this organization and currency. Omit it and the order is charged wallet-first
            on whichever rail the organization's stored mandate lives on, which is the behaviour every client had before a
            picker existed.

            When the chosen rail cannot settle the order **with nobody present** — the customer picked PayPal or crypto, or
            holds no stored mandate on that rail — the order is placed and **nothing is presented to a gateway**. It comes
            back `pending_payment` with no payment attempt against it, and the browser then drives that rail's own on-
            session flow (`payOrder` / `openOrderCustomerAction`, or PayPal's in-page approval). A refused charge is never
            recorded for a charge that was never asked for. Example: paypal.
        payment_method_id (None | Unset | UUID): Which of the organisation's **own saved cards** pays (row 1107#10,). An
            `id` from `listPaymentMethods` that is active, confirmed, unexpired and on the chosen `gateway`. The charge is
            pinned to that card for this order only; the account's primary and backup roles are not changed. Omit it (or
            send `null`) and the primary is tried first, then the backup, as before. Any other id (another organisation's, a
            revoked or expired card, a card on another rail) is refused `422` with `details[0].field = payment_method_id`
            before any order is placed. Example: 0190f1a2-7c3e-7b1a-9a55-2f7c4e1d0b3a.
        retry_of_order_id (None | Unset | UUID): J2-STALE (r5): the declined order this checkout re-tries, sent by the
            dashboard's **Buy again** on a declined order. Recorded on the new order only when it names an unpaid order of
            the cart's organisation with no money taken (another organisation's order reads as not found and is dropped).
            Once the new order is paid, exactly that order is cancelled as superseded (audit `order.superseded`) and paying
            it is refused `409`. Omit it for a new purchase: a paid plan is never matched on its plan alone. Example:
            0190f1a2-7c3e-7b1a-9a55-2f7c4e1d0b3b.
        new_card (bool | Unset): The customer pays with a card they enter **after** the order is placed. `true`: the
            order is placed `pending_payment` and **nothing is charged**, not even a saved card (it wins over
            `payment_method_id`); a replay with the same `Idempotency-Key` charges nothing either. The browser then pays it
            with `createOrderCardPayment`, which handles 3-D Secure in the page and keeps the card for renewals only when
            the customer leaves "Renew automatically" ticked. A free order settles as before. Omitted or `false`: the
            behaviour described for `gateway`. ⛔ No schema `default` (a defaulted property becomes REQUIRED in the generated
            TypeScript).
        credit_only (bool | Unset): The customer was told account credit covers this whole order and pressed Pay without
            choosing another way. When `true` no card or other gateway is ever charged for this checkout: `gateway`,
            `payment_method_id` and `new_card` are ignored. If credit does not cover the total the answer is `422` with
            `details[0].code = CREDIT_NO_LONGER_COVERS` and no order is placed, nothing drawn and nothing charged. A balance
            that falls after that check declines the order (`payment_failed`, credit returned). A repeat with the same
            `Idempotency-Key` returns the same order and never reaches a gateway, even if it leaves this field out.
            `use_credit: false` together with `credit_only: true` is a contradiction: `422` on `use_credit`. Omit it, or
            send `false`, for the ordinary checkout. Example: True.
        accept_refund_terms (bool | Unset): The customer's EXPRESS agreement that **refunds are issued as Zinn® credit**
            on their account, not to the original payment method (Consumer Contracts Regulations 2013 reg 34(6)). Needed
            once per organisation and wording version: without it, and with no agreement on file, checkout is refused `422
            REFUND_TERMS_REQUIRED` before anything is placed or charged — ask the customer, then retry the same request
            (same `Idempotency-Key`) with `true`. ⛔ No schema `default` (a defaulted property becomes REQUIRED in the
            generated TypeScript).
        renew_automatically (bool | Unset): Crypto's "renew automatically" choice (D4b, as V1). On the `nowpayments`
            rail, `true` or omitted (the checkbox starts ticked) is stored on the crypto payment and turns crypto auto-renew
            on for each subscription the order creates once it is paid; `false` leaves it off. Ignored on every other rail.
            ⛔ No schema `default` (a defaulted property becomes REQUIRED in the generated TypeScript).
        use_credit (bool | Unset): Whether the organisation's **account credit pays first** (row 1106#49). Omitted or
            `true`: credit is debited before the chosen rail and the rail is charged only the remainder (card and crypto
            through the charge itself; PayPal opens its order for the remainder and the credit is debited just before
            capture, given back if the capture fails or the approval is abandoned). Credit that covers the whole total
            settles the order with no gateway. `false`: the balance is left untouched and the rail is charged the whole
            total. Either way the order is `paid` only when the whole total is settled, and the payment records the credit
            part in `wallet_applied_minor`.
        expected_total_minor (int | None | Unset): The order total the checkout page **displayed to the customer**, in
            minor units, tax included (`POST /v1/pricing/tax-quote` `{cart_id}` → `gross_total_minor`). Checkout refuses
            with `422` when the basket no longer comes to that figure.
            ⛔ **Becoming required** (CHKFIX-A, 2026-11-22). While the engine setting `CHECKOUT_REQUIRE_EXPECTED_TOTAL` is
            off (the default) a request without it is accepted, logged and counted in
            `checkout_expected_total_missing_total{endpoint}`. Once it is on, a request without it is refused `400` with
            `details[0].field = expected_total_minor` and `details[0].code = EXPECTED_TOTAL_REQUIRED` (key
            `refusal.commerce.expectedTotalRequired`) before anything is placed. A sent value that differs is refused `422
            TOTAL_CHANGED` in both states. Every client should send it now.

            The basket is re-priced at the moment of placement — deliberately, because a basket that quotes last week's
            price and charges it is a dispute — so a page left open while a price **rises** would otherwise charge a total
            the customer never saw. The refusal happens **before the order row is created**, so nothing is placed, nothing
            is charged and there is nothing to reconcile: the client reloads the basket and shows the new figure.
            The refusal is `422` with `details[0].field = expected_total_minor` and `details[0].code = TOTAL_CHANGED` (key
            `refusal.commerce.totalChanged`). A hosting/SEO coupon in the basket that stopped applying (: a cap reached, an
            expiry, a deactivation) is refused whether or not this field is sent — `details[0].field = promo_code` — so the
            order is never placed at the full price silently. Example: 5999.
    """

    prompt_source: str | Unset = UNSET
    registrant: None | Registrant | Unset = UNSET
    registry_data: CheckoutRequestRegistryData | Unset = UNSET
    billing_country: None | str | Unset = UNSET
    availability_tokens: CheckoutRequestAvailabilityTokens | Unset = UNSET
    gateway: None | str | Unset = UNSET
    payment_method_id: None | Unset | UUID = UNSET
    retry_of_order_id: None | Unset | UUID = UNSET
    new_card: bool | Unset = UNSET
    credit_only: bool | Unset = UNSET
    accept_refund_terms: bool | Unset = UNSET
    renew_automatically: bool | Unset = UNSET
    use_credit: bool | Unset = UNSET
    expected_total_minor: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.registrant import Registrant  # noqa: PLC0415

        prompt_source = self.prompt_source

        registrant: dict[str, Any] | None | Unset
        if isinstance(self.registrant, Unset):
            registrant = UNSET
        elif isinstance(self.registrant, Registrant):
            registrant = self.registrant.to_dict()
        else:
            registrant = self.registrant

        registry_data: dict[str, Any] | Unset = UNSET
        if not isinstance(self.registry_data, Unset):
            registry_data = self.registry_data.to_dict()

        billing_country: None | str | Unset
        if isinstance(self.billing_country, Unset):
            billing_country = UNSET
        else:
            billing_country = self.billing_country

        availability_tokens: dict[str, Any] | Unset = UNSET
        if not isinstance(self.availability_tokens, Unset):
            availability_tokens = self.availability_tokens.to_dict()

        gateway: None | str | Unset
        if isinstance(self.gateway, Unset):
            gateway = UNSET
        else:
            gateway = self.gateway

        payment_method_id: None | str | Unset
        if isinstance(self.payment_method_id, Unset):
            payment_method_id = UNSET
        elif isinstance(self.payment_method_id, UUID):
            payment_method_id = str(self.payment_method_id)
        else:
            payment_method_id = self.payment_method_id

        retry_of_order_id: None | str | Unset
        if isinstance(self.retry_of_order_id, Unset):
            retry_of_order_id = UNSET
        elif isinstance(self.retry_of_order_id, UUID):
            retry_of_order_id = str(self.retry_of_order_id)
        else:
            retry_of_order_id = self.retry_of_order_id

        new_card = self.new_card

        credit_only = self.credit_only

        accept_refund_terms = self.accept_refund_terms

        renew_automatically = self.renew_automatically

        use_credit = self.use_credit

        expected_total_minor: int | None | Unset
        if isinstance(self.expected_total_minor, Unset):
            expected_total_minor = UNSET
        else:
            expected_total_minor = self.expected_total_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if prompt_source is not UNSET:
            field_dict["prompt_source"] = prompt_source
        if registrant is not UNSET:
            field_dict["registrant"] = registrant
        if registry_data is not UNSET:
            field_dict["registry_data"] = registry_data
        if billing_country is not UNSET:
            field_dict["billing_country"] = billing_country
        if availability_tokens is not UNSET:
            field_dict["availability_tokens"] = availability_tokens
        if gateway is not UNSET:
            field_dict["gateway"] = gateway
        if payment_method_id is not UNSET:
            field_dict["payment_method_id"] = payment_method_id
        if retry_of_order_id is not UNSET:
            field_dict["retry_of_order_id"] = retry_of_order_id
        if new_card is not UNSET:
            field_dict["new_card"] = new_card
        if credit_only is not UNSET:
            field_dict["credit_only"] = credit_only
        if accept_refund_terms is not UNSET:
            field_dict["accept_refund_terms"] = accept_refund_terms
        if renew_automatically is not UNSET:
            field_dict["renew_automatically"] = renew_automatically
        if use_credit is not UNSET:
            field_dict["use_credit"] = use_credit
        if expected_total_minor is not UNSET:
            field_dict["expected_total_minor"] = expected_total_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.checkout_request_availability_tokens import CheckoutRequestAvailabilityTokens  # noqa: PLC0415
        from ..models.checkout_request_registry_data import CheckoutRequestRegistryData  # noqa: PLC0415
        from ..models.registrant import Registrant  # noqa: PLC0415

        d = dict(src_dict)
        prompt_source = d.pop("prompt_source", UNSET)

        def _parse_registrant(data: object) -> None | Registrant | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                registrant_type_0 = Registrant.from_dict(data)

                return registrant_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Registrant | Unset, data)

        registrant = _parse_registrant(d.pop("registrant", UNSET))

        _registry_data = d.pop("registry_data", UNSET)
        registry_data: CheckoutRequestRegistryData | Unset
        if isinstance(_registry_data, Unset):
            registry_data = UNSET
        else:
            registry_data = CheckoutRequestRegistryData.from_dict(_registry_data)

        def _parse_billing_country(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        billing_country = _parse_billing_country(d.pop("billing_country", UNSET))

        _availability_tokens = d.pop("availability_tokens", UNSET)
        availability_tokens: CheckoutRequestAvailabilityTokens | Unset
        if isinstance(_availability_tokens, Unset):
            availability_tokens = UNSET
        else:
            availability_tokens = CheckoutRequestAvailabilityTokens.from_dict(_availability_tokens)

        def _parse_gateway(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        gateway = _parse_gateway(d.pop("gateway", UNSET))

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

        def _parse_retry_of_order_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                retry_of_order_id_type_0 = UUID(data)

                return retry_of_order_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        retry_of_order_id = _parse_retry_of_order_id(d.pop("retry_of_order_id", UNSET))

        new_card = d.pop("new_card", UNSET)

        credit_only = d.pop("credit_only", UNSET)

        accept_refund_terms = d.pop("accept_refund_terms", UNSET)

        renew_automatically = d.pop("renew_automatically", UNSET)

        use_credit = d.pop("use_credit", UNSET)

        def _parse_expected_total_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        expected_total_minor = _parse_expected_total_minor(d.pop("expected_total_minor", UNSET))

        checkout_request = cls(
            prompt_source=prompt_source,
            registrant=registrant,
            registry_data=registry_data,
            billing_country=billing_country,
            availability_tokens=availability_tokens,
            gateway=gateway,
            payment_method_id=payment_method_id,
            retry_of_order_id=retry_of_order_id,
            new_card=new_card,
            credit_only=credit_only,
            accept_refund_terms=accept_refund_terms,
            renew_automatically=renew_automatically,
            use_credit=use_credit,
            expected_total_minor=expected_total_minor,
        )

        checkout_request.additional_properties = d
        return checkout_request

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
