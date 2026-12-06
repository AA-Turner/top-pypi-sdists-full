from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_checkout_request_news_source import PublicCheckoutRequestNewsSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.public_billing import PublicBilling
    from ..models.public_checkout_request_attribution import PublicCheckoutRequestAttribution
    from ..models.public_checkout_request_registry_data import PublicCheckoutRequestRegistryData
    from ..models.public_checkout_request_sign_in_landing import PublicCheckoutRequestSignInLanding
    from ..models.registrant import Registrant


T = TypeVar("T", bound="PublicCheckoutRequest")


@_attrs_define
class PublicCheckoutRequest:
    """
    Attributes:
        cart_token (str):
        email (str):
        billing (PublicBilling): The buyer block. Only `country` is required, because tax is country- and currency-aware
            and an order with no jurisdiction has no determinable tax; the rest can be completed later in the dashboard.
        password (str | Unset): Optional. Omit it and the account is created without a credential, so the customer sets
            one through the identity provider's own verified flow — which is the safer default, because it proves the inbox
            before granting a password.
        name (str | Unset):
        locale (str | Unset):
        turnstile_token (str | Unset): Q114: the Cloudflare Turnstile token from the sign-up form's challenge (site key
            from `GET /v1/public/quotes/form`). Demanded once the `signup` human-check surface is on; a replay of an
            already-converted cart is not asked again (tokens are single-use).
        registrant (Registrant | Unset): Who a domain is registered to — the ICANN registrant. Validated as a registrar
            would: every field except `org_name` and `state` is required, `country` is ISO 3166-1 alpha-2, and `phone` must
            be international with its country code.
        registry_data (PublicCheckoutRequestRegistryData | Unset): Q10 — `domain_name` → the fields that domain's
            registry demands beyond the registrant (`getTldRequirements` lists them per extension: ID / tax / company
            numbers, `.us` nexus, `.ca` legal type, registry acceptances …). Every `domain_register` / `domain_transfer`
            line is checked against its extension BEFORE anything is placed; a missing or invalid value is `422
            REGISTRY_DATA_REQUIRED` with one `details[]` entry per problem (`domain`, `field`, `code`). Keys an extension
            does not declare are dropped. Write-only: never echoed on an order.
        news_opt_in (bool | Unset): The UNTICKED "Send me Zinn® news" box at sign-up / checkout. `true` sends ONE
            confirmation e-mail with a signed link; nothing is marketing until it is clicked (double opt-in). Omitted means
            `false`. No schema `default`, for the reason `marketing_opt_out` gives.
        news_source (PublicCheckoutRequestNewsSource | Unset): Where the box was ticked, for the consent record. Omitted
            means `checkout`.
        news_wording (str | Unset): The version of the sentence shown beside the box (`news-v1`), for the consent
            record. An unknown version records no request.
        marketing_opt_out (bool | Unset): "Don't email me offers and tips" — the marketing opt-out offered at collection
            (soft opt-in, PECR reg. 22(3); owner ruling 2026-08-26). `true` records the same suppression a one-click
            unsubscribe does for the account this checkout creates. OPTIONAL: omitted means `false` (we may send marketing)
            — the server applies that default. ⛔ No schema `default` here: the generated TS types turn a defaulted property
            into a REQUIRED one, which broke every existing caller of this public endpoint (marketplace-web build,
            2026-10-14).
        promo_code (str | Unset): A hosting/SEO-tool coupon typed on the public checkout, e.g. a partner's code. Checked
            before any account exists; a code that cannot apply is a `422` with `details[0].field = promo_code` and
            `details[0].code` naming why. The saving is taken off the first billing period of each eligible line of the
            placed order.
        expected_total_minor (int | None | Unset): The order total (tax included, minor units) the checkout page
            displayed. When sent and the placed order would total anything else, checkout refuses `422` with
            `details[0].code = TOTAL_CHANGED` before any order is placed, and nothing is charged: the visitor is shown the
            new total and confirms again.
            ⛔ **Becoming required** (CHKFIX-A, 2026-11-22). While the engine setting `CHECKOUT_REQUIRE_EXPECTED_TOTAL` is
            off (the default) a request without it is accepted, logged and counted in
            `checkout_expected_total_missing_total{endpoint}`. Once it is on, a request without it is refused `400` with
            `details[0].field = expected_total_minor` and `details[0].code = EXPECTED_TOTAL_REQUIRED` (key
            `refusal.commerce.expectedTotalRequired`) before anything is placed. A sent value that differs is refused `422
            TOTAL_CHANGED` in both states. Every client should send it now. Example: 7999.
        email_warning_accepted (bool | Unset): MAILQUOTA (owner ruling 2026-11-11). The buyer was told their inbox is
            full (`422`, `details[0].code = EMAIL_MAILBOX_FULL`) and chose "Continue anyway": with `true` the checkout goes
            ahead with this address and the result carries `email_warning`. Absent or `false`, a full inbox answers the
            `422` and nothing is created.
        idempotency_key (str | Unset): PAYFIRST r7. The storefront's key for this checkout ATTEMPT (a random UUID kept
            in the tab's session storage, so it survives a reload). When the first `201` was lost and the visitor rebuilt
            the basket, a repeat with the SAME key, the same address and the same basket, within 30 minutes, while the
            account is unverified and the order is still `pending_payment`, answers that SAME order (`201`, the same
            `order_id` and its `status_token`) instead of `409 ACCOUNT_EXISTS`. Nothing is created or charged twice. Without
            a key there is no resume (never the client address: a stranger on a shared IP must never reach another buyer's
            order). Optional; a value shorter than 16 characters is ignored. Example: 00000000-0000-4000-8000-000000000001.
        sign_in_landing (PublicCheckoutRequestSignInLanding | Unset): P1-040. Where a FREE order's one-use sign-in link
            (`sign_in_url`) lands: the app trial landing's own query. Only `trial`, `plan`, `stack`, `promo` and `pw` with
            short code values (`[A-Za-z0-9._:-]{1,64}`) are kept, appended to the fixed `/order/complete?order=…` path;
            anything else is dropped. Ignored on a paid order.
        accept_refund_terms (bool | Unset): The customer's EXPRESS agreement that **refunds are issued as Zinn® credit**
            on their account, not to the original payment method (owner ruling 2026-10-26; Consumer Contracts Regulations
            2013 reg 34(6)). A tick box on every sign-up form, unticked by default. Without `true` the checkout is refused
            `422 REFUND_TERMS_REQUIRED` before any account exists; with it the agreement is recorded against the
            organisation created. ⛔ No schema `default` (see `marketing_opt_out`).
        attribution (PublicCheckoutRequestAttribution | Unset):
    """

    cart_token: str
    email: str
    billing: PublicBilling
    password: str | Unset = UNSET
    name: str | Unset = UNSET
    locale: str | Unset = UNSET
    turnstile_token: str | Unset = UNSET
    registrant: Registrant | Unset = UNSET
    registry_data: PublicCheckoutRequestRegistryData | Unset = UNSET
    news_opt_in: bool | Unset = UNSET
    news_source: PublicCheckoutRequestNewsSource | Unset = UNSET
    news_wording: str | Unset = UNSET
    marketing_opt_out: bool | Unset = UNSET
    promo_code: str | Unset = UNSET
    expected_total_minor: int | None | Unset = UNSET
    email_warning_accepted: bool | Unset = UNSET
    idempotency_key: str | Unset = UNSET
    sign_in_landing: PublicCheckoutRequestSignInLanding | Unset = UNSET
    accept_refund_terms: bool | Unset = UNSET
    attribution: PublicCheckoutRequestAttribution | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cart_token = self.cart_token

        email = self.email

        billing = self.billing.to_dict()

        password = self.password

        name = self.name

        locale = self.locale

        turnstile_token = self.turnstile_token

        registrant: dict[str, Any] | Unset = UNSET
        if not isinstance(self.registrant, Unset):
            registrant = self.registrant.to_dict()

        registry_data: dict[str, Any] | Unset = UNSET
        if not isinstance(self.registry_data, Unset):
            registry_data = self.registry_data.to_dict()

        news_opt_in = self.news_opt_in

        news_source: str | Unset = UNSET
        if not isinstance(self.news_source, Unset):
            news_source = self.news_source.value

        news_wording = self.news_wording

        marketing_opt_out = self.marketing_opt_out

        promo_code = self.promo_code

        expected_total_minor: int | None | Unset
        if isinstance(self.expected_total_minor, Unset):
            expected_total_minor = UNSET
        else:
            expected_total_minor = self.expected_total_minor

        email_warning_accepted = self.email_warning_accepted

        idempotency_key = self.idempotency_key

        sign_in_landing: dict[str, Any] | Unset = UNSET
        if not isinstance(self.sign_in_landing, Unset):
            sign_in_landing = self.sign_in_landing.to_dict()

        accept_refund_terms = self.accept_refund_terms

        attribution: dict[str, Any] | Unset = UNSET
        if not isinstance(self.attribution, Unset):
            attribution = self.attribution.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cart_token": cart_token,
                "email": email,
                "billing": billing,
            }
        )
        if password is not UNSET:
            field_dict["password"] = password
        if name is not UNSET:
            field_dict["name"] = name
        if locale is not UNSET:
            field_dict["locale"] = locale
        if turnstile_token is not UNSET:
            field_dict["turnstile_token"] = turnstile_token
        if registrant is not UNSET:
            field_dict["registrant"] = registrant
        if registry_data is not UNSET:
            field_dict["registry_data"] = registry_data
        if news_opt_in is not UNSET:
            field_dict["news_opt_in"] = news_opt_in
        if news_source is not UNSET:
            field_dict["news_source"] = news_source
        if news_wording is not UNSET:
            field_dict["news_wording"] = news_wording
        if marketing_opt_out is not UNSET:
            field_dict["marketing_opt_out"] = marketing_opt_out
        if promo_code is not UNSET:
            field_dict["promo_code"] = promo_code
        if expected_total_minor is not UNSET:
            field_dict["expected_total_minor"] = expected_total_minor
        if email_warning_accepted is not UNSET:
            field_dict["email_warning_accepted"] = email_warning_accepted
        if idempotency_key is not UNSET:
            field_dict["idempotency_key"] = idempotency_key
        if sign_in_landing is not UNSET:
            field_dict["sign_in_landing"] = sign_in_landing
        if accept_refund_terms is not UNSET:
            field_dict["accept_refund_terms"] = accept_refund_terms
        if attribution is not UNSET:
            field_dict["attribution"] = attribution

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_billing import PublicBilling  # noqa: PLC0415
        from ..models.public_checkout_request_attribution import PublicCheckoutRequestAttribution  # noqa: PLC0415
        from ..models.public_checkout_request_registry_data import PublicCheckoutRequestRegistryData  # noqa: PLC0415
        from ..models.public_checkout_request_sign_in_landing import PublicCheckoutRequestSignInLanding  # noqa: PLC0415
        from ..models.registrant import Registrant  # noqa: PLC0415

        d = dict(src_dict)
        cart_token = d.pop("cart_token")

        email = d.pop("email")

        billing = PublicBilling.from_dict(d.pop("billing"))

        password = d.pop("password", UNSET)

        name = d.pop("name", UNSET)

        locale = d.pop("locale", UNSET)

        turnstile_token = d.pop("turnstile_token", UNSET)

        _registrant = d.pop("registrant", UNSET)
        registrant: Registrant | Unset
        if isinstance(_registrant, Unset):
            registrant = UNSET
        else:
            registrant = Registrant.from_dict(_registrant)

        _registry_data = d.pop("registry_data", UNSET)
        registry_data: PublicCheckoutRequestRegistryData | Unset
        if isinstance(_registry_data, Unset):
            registry_data = UNSET
        else:
            registry_data = PublicCheckoutRequestRegistryData.from_dict(_registry_data)

        news_opt_in = d.pop("news_opt_in", UNSET)

        _news_source = d.pop("news_source", UNSET)
        news_source: PublicCheckoutRequestNewsSource | Unset
        if isinstance(_news_source, Unset):
            news_source = UNSET
        else:
            news_source = PublicCheckoutRequestNewsSource(_news_source)

        news_wording = d.pop("news_wording", UNSET)

        marketing_opt_out = d.pop("marketing_opt_out", UNSET)

        promo_code = d.pop("promo_code", UNSET)

        def _parse_expected_total_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        expected_total_minor = _parse_expected_total_minor(d.pop("expected_total_minor", UNSET))

        email_warning_accepted = d.pop("email_warning_accepted", UNSET)

        idempotency_key = d.pop("idempotency_key", UNSET)

        _sign_in_landing = d.pop("sign_in_landing", UNSET)
        sign_in_landing: PublicCheckoutRequestSignInLanding | Unset
        if isinstance(_sign_in_landing, Unset):
            sign_in_landing = UNSET
        else:
            sign_in_landing = PublicCheckoutRequestSignInLanding.from_dict(_sign_in_landing)

        accept_refund_terms = d.pop("accept_refund_terms", UNSET)

        _attribution = d.pop("attribution", UNSET)
        attribution: PublicCheckoutRequestAttribution | Unset
        if isinstance(_attribution, Unset):
            attribution = UNSET
        else:
            attribution = PublicCheckoutRequestAttribution.from_dict(_attribution)

        public_checkout_request = cls(
            cart_token=cart_token,
            email=email,
            billing=billing,
            password=password,
            name=name,
            locale=locale,
            turnstile_token=turnstile_token,
            registrant=registrant,
            registry_data=registry_data,
            news_opt_in=news_opt_in,
            news_source=news_source,
            news_wording=news_wording,
            marketing_opt_out=marketing_opt_out,
            promo_code=promo_code,
            expected_total_minor=expected_total_minor,
            email_warning_accepted=email_warning_accepted,
            idempotency_key=idempotency_key,
            sign_in_landing=sign_in_landing,
            accept_refund_terms=accept_refund_terms,
            attribution=attribution,
        )

        public_checkout_request.additional_properties = d
        return public_checkout_request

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
