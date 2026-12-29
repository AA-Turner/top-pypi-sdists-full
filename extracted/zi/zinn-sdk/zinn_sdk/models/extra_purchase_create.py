from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.extra_purchase_create_pay_with import ExtraPurchaseCreatePayWith
from ..models.extra_purchase_create_settle import ExtraPurchaseCreateSettle
from ..models.extra_purchase_create_source import ExtraPurchaseCreateSource
from ..models.extra_purchase_create_term import ExtraPurchaseCreateTerm
from ..types import UNSET, Unset

T = TypeVar("T", bound="ExtraPurchaseCreate")


@_attrs_define
class ExtraPurchaseCreate:
    """Optional body for purchasing an extra — the price + fulfilment path are server-decided.

    Attributes:
        accept_refund_terms (bool | Unset): The customer's EXPRESS agreement that **refunds are issued as Zinn® credit**
            on their account, not to the original payment method. Asked once per organisation and wording version, before a
            payment outside the cart. `true`: the customer agreed; it is recorded. `false`: this client can ask; with no
            agreement on file the request is refused `422 REFUND_TERMS_REQUIRED` before anything is charged, so ask the
            customer and send the same request with `true`. Omitted: this client cannot ask; the payment goes on and the
            question comes at a later payment. A bill the organisation already owes (a renewal, metered use) is never
            refused for it, nor is adding credit or saving a card while one is open. ⛔ No schema `default` (a defaulted
            property becomes REQUIRED in the generated TypeScript).
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        term (ExtraPurchaseCreateTerm | Unset): `annual` pays an **SEO tool** twelve months at a time at V1's yearly
            saving (16.67%, D19) and renews yearly. Blank or `monthly` buys the row's own interval. A `422` on any row with
            no yearly term — never silently bought monthly.
        site_id (None | Unset | UUID):
        domain_id (None | Unset | UUID): The domain a **domain-scoped** extra is bought for. Premium DNS (`premium_dns`)
            is the first: it is applied at the registrar, per zone, on a name held in our registrar account.

            Not interchangeable with `site_id`. Most domains on this estate are connected to no site at all, so scoping a
            per-domain product through a site would make it unbuyable for nearly all of them — and would force the UI to say
            "connect a site first", which is a false explanation, since the product has nothing to do with any site. A
            domain the caller cannot see is a `404`, exactly as a site is: that is the tenancy check, and the product line
            it decides eligibility against is read from the domain rather than defaulting to line-agnostic.
        mailbox_id (None | Unset | UUID): The mailbox a **mailbox size upgrade** (`mailbox_storage_25gb`,
            `mailbox_storage_50gb`) is bought for. It must be a mailbox of `org_id`: any other mailbox, or none, is a `422`
            at checkout **before any money moves**. Sending it with a mailbox pack is a `422`. When the upgrade lapses the
            mailbox falls back to the included 10 GB; no mail is deleted.
        mail_service_id (None | Unset | UUID): The mail domain (mail service) a **mailbox pack** (`mailbox_pack_10`, ten
            more mailboxes at the included 10 GB) is bought for. It must belong to `org_id`: any other, or none, is a `422`
            at checkout before any money moves. A pack never lifts the platform's per-domain mailbox limit. A fulfilment
            failure after payment puts the purchase on HOLD with a staff alert; it is never refunded automatically (refunds
            are Zinn® credit only).: a pack may instead be bought for a **domain with no mail service yet** (a free transfer
            grants no mailboxes) by sending `domain_id` and no `mail_service_id`; fulfilment then creates the domain's mail
            service with the pack's ten mailboxes. A domain that is not `org_id`'s, that already has a mail service, or
            whose DNS is run by an external app is a keyed `422` at checkout before any money moves.
        source (ExtraPurchaseCreateSource | Unset): Partner attribution: `zinnhub` for a sale started on Zinn Hub®
            (needs `ref`), `v1` for one started in the PBN.LTD app. Stored on the purchase; an unknown value, or `ref`
            without `source`, is a `400` before any money moves.
        ref (str | Unset): The partner's own order reference, returned in its order feed.
        consent_site_changes (bool | Unset): AIFIX: the buyer's ticked consent to let our AI change the site's files
            (backup first, health probe after each change, automatic undo). REQUIRED (`true`) for `seo_fix_pack_small`,
            `seo_fix_pack_full` and `ai_site_speedup`; without it the purchase is a 422 on this field before any order or
            charge. Recorded on the run. Default: False.
        seo_budget_minor (int | None | Unset): The monthly amount, USD minor units, for the custom SEO Autopilot budget
            (`seo_autopilot_custom`) and for no other code. It must be at least the row's price, in whole $10 steps, at most
            $20,000; anything else is a `422` before any money moves. The amount is quoted in the customer's currency by the
            same conversion as the catalogue, locked on the purchase (renewals bill it) and 60% of it becomes the monthly
            link budget. Paid at checkout only (`pay_with: credit` with an amount is a keyed `422`).
        currency (None | str | Unset): The currency the customer was quoted in on the catalogue screen. Omit it and the
            engine uses the `X-Zinn-Currency` header. `Extra` rows are stored in the base currency only, so the charge
            converts per request off the cached FX rates and **captures the converted amount immutably** on the purchase —
            which is why this must match what `listExtras` returned: showing one number and charging another is a different
            price, not a display bug. A currency we do not offer, or one no gateway can charge, is a `422` rather than a
            silent substitution.
        gateway (None | str | Unset): The payment rail the customer picked, from `getPaymentOptions`. Omit it (or send
            `null`) for "no preference", which follows the payment method the organization would be charged on anyway — that
            is the unchanged behaviour every script and every unattended sweep relies on.

            ⛔ Its absence is why a first-time buyer used to see **"Failed — no_payment_method"**: with no rail the charge
            follows the organization's default, which is the card gateway even for an organization that holds no card, so
            nothing could ever settle. A rail this purchase cannot be settled on is a `422` naming the ones that can —
            validated against the same list the picker is built from, so a screen can never offer a method the charge then
            refuses. Example: paypal.
        settle (ExtraPurchaseCreateSettle | Unset): `charge` (the default) charges at once as it always has. `checkout`
            places the order and answers `202` with its `payment` step, charging nothing, so the customer picks the method
            and credit in the checkout panel first (CHK-CONTRACT step B). Default: ExtraPurchaseCreateSettle.CHARGE.
        pay_with (ExtraPurchaseCreatePayWith | Unset): Where the money comes from.

            Only the AI products (`ai_webmaster`, `ai_update_guard` and any other row in those categories) accept `credit`;
            anything else is a `422`. That restriction is not a feature flag — the AI credit purse is a **single-purpose
            voucher taxed at issue**, and its tax character is bought by exactly this limit on what it may buy.

            A credit-funded purchase mints **no order, no invoice and no tax line**: the VAT was accounted for when the pack
            was bought, so redeeming it is not a second supply. The default is `card`, so a client that has never heard of
            this field keeps the behaviour it has always had. Default: ExtraPurchaseCreatePayWith.CARD.
    """

    accept_refund_terms: bool | Unset = UNSET
    org_id: UUID | Unset = UNSET
    term: ExtraPurchaseCreateTerm | Unset = UNSET
    site_id: None | Unset | UUID = UNSET
    domain_id: None | Unset | UUID = UNSET
    mailbox_id: None | Unset | UUID = UNSET
    mail_service_id: None | Unset | UUID = UNSET
    source: ExtraPurchaseCreateSource | Unset = UNSET
    ref: str | Unset = UNSET
    consent_site_changes: bool | Unset = False
    seo_budget_minor: int | None | Unset = UNSET
    currency: None | str | Unset = UNSET
    gateway: None | str | Unset = UNSET
    settle: ExtraPurchaseCreateSettle | Unset = ExtraPurchaseCreateSettle.CHARGE
    pay_with: ExtraPurchaseCreatePayWith | Unset = ExtraPurchaseCreatePayWith.CARD
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accept_refund_terms = self.accept_refund_terms

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        term: str | Unset = UNSET
        if not isinstance(self.term, Unset):
            term = self.term.value

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        domain_id: None | str | Unset
        if isinstance(self.domain_id, Unset):
            domain_id = UNSET
        elif isinstance(self.domain_id, UUID):
            domain_id = str(self.domain_id)
        else:
            domain_id = self.domain_id

        mailbox_id: None | str | Unset
        if isinstance(self.mailbox_id, Unset):
            mailbox_id = UNSET
        elif isinstance(self.mailbox_id, UUID):
            mailbox_id = str(self.mailbox_id)
        else:
            mailbox_id = self.mailbox_id

        mail_service_id: None | str | Unset
        if isinstance(self.mail_service_id, Unset):
            mail_service_id = UNSET
        elif isinstance(self.mail_service_id, UUID):
            mail_service_id = str(self.mail_service_id)
        else:
            mail_service_id = self.mail_service_id

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        ref = self.ref

        consent_site_changes = self.consent_site_changes

        seo_budget_minor: int | None | Unset
        if isinstance(self.seo_budget_minor, Unset):
            seo_budget_minor = UNSET
        else:
            seo_budget_minor = self.seo_budget_minor

        currency: None | str | Unset
        if isinstance(self.currency, Unset):
            currency = UNSET
        else:
            currency = self.currency

        gateway: None | str | Unset
        if isinstance(self.gateway, Unset):
            gateway = UNSET
        else:
            gateway = self.gateway

        settle: str | Unset = UNSET
        if not isinstance(self.settle, Unset):
            settle = self.settle.value

        pay_with: str | Unset = UNSET
        if not isinstance(self.pay_with, Unset):
            pay_with = self.pay_with.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if accept_refund_terms is not UNSET:
            field_dict["accept_refund_terms"] = accept_refund_terms
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if term is not UNSET:
            field_dict["term"] = term
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if domain_id is not UNSET:
            field_dict["domain_id"] = domain_id
        if mailbox_id is not UNSET:
            field_dict["mailbox_id"] = mailbox_id
        if mail_service_id is not UNSET:
            field_dict["mail_service_id"] = mail_service_id
        if source is not UNSET:
            field_dict["source"] = source
        if ref is not UNSET:
            field_dict["ref"] = ref
        if consent_site_changes is not UNSET:
            field_dict["consent_site_changes"] = consent_site_changes
        if seo_budget_minor is not UNSET:
            field_dict["seo_budget_minor"] = seo_budget_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if gateway is not UNSET:
            field_dict["gateway"] = gateway
        if settle is not UNSET:
            field_dict["settle"] = settle
        if pay_with is not UNSET:
            field_dict["pay_with"] = pay_with

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        accept_refund_terms = d.pop("accept_refund_terms", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        _term = d.pop("term", UNSET)
        term: ExtraPurchaseCreateTerm | Unset
        if isinstance(_term, Unset):
            term = UNSET
        else:
            term = ExtraPurchaseCreateTerm(_term)

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        def _parse_domain_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                domain_id_type_0 = UUID(data)

                return domain_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        domain_id = _parse_domain_id(d.pop("domain_id", UNSET))

        def _parse_mailbox_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                mailbox_id_type_0 = UUID(data)

                return mailbox_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        mailbox_id = _parse_mailbox_id(d.pop("mailbox_id", UNSET))

        def _parse_mail_service_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                mail_service_id_type_0 = UUID(data)

                return mail_service_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        mail_service_id = _parse_mail_service_id(d.pop("mail_service_id", UNSET))

        _source = d.pop("source", UNSET)
        source: ExtraPurchaseCreateSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = ExtraPurchaseCreateSource(_source)

        ref = d.pop("ref", UNSET)

        consent_site_changes = d.pop("consent_site_changes", UNSET)

        def _parse_seo_budget_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        seo_budget_minor = _parse_seo_budget_minor(d.pop("seo_budget_minor", UNSET))

        def _parse_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        currency = _parse_currency(d.pop("currency", UNSET))

        def _parse_gateway(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        gateway = _parse_gateway(d.pop("gateway", UNSET))

        _settle = d.pop("settle", UNSET)
        settle: ExtraPurchaseCreateSettle | Unset
        if isinstance(_settle, Unset):
            settle = UNSET
        else:
            settle = ExtraPurchaseCreateSettle(_settle)

        _pay_with = d.pop("pay_with", UNSET)
        pay_with: ExtraPurchaseCreatePayWith | Unset
        if isinstance(_pay_with, Unset):
            pay_with = UNSET
        else:
            pay_with = ExtraPurchaseCreatePayWith(_pay_with)

        extra_purchase_create = cls(
            accept_refund_terms=accept_refund_terms,
            org_id=org_id,
            term=term,
            site_id=site_id,
            domain_id=domain_id,
            mailbox_id=mailbox_id,
            mail_service_id=mail_service_id,
            source=source,
            ref=ref,
            consent_site_changes=consent_site_changes,
            seo_budget_minor=seo_budget_minor,
            currency=currency,
            gateway=gateway,
            settle=settle,
            pay_with=pay_with,
        )

        extra_purchase_create.additional_properties = d
        return extra_purchase_create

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
