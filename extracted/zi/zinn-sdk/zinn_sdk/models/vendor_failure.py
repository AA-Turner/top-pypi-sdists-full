from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.vendor_failure_class import VendorFailureClass
from ..models.vendor_failure_tone import VendorFailureTone
from ..types import UNSET, Unset

T = TypeVar("T", bound="VendorFailure")


@_attrs_define
class VendorFailure:
    """One vendor failure, in the shape every AI surface renders. ⚖️ `CLAUDE.md` §57, owner ruling 2026-09-03: when an AI
    call fails, tell the customer whether the **provider** is down or whether **their own** account with that provider
    needs attention, and link that provider's own status board in a new tab.

    ⛔⛔ The vendor is named only when the CUSTOMER chose it — an AI provider they may hold the key for, their Stripe,
    their Xero, their own mail server. The suppliers *we* chose (hosting, compute, CDN, network) are never named: the
    customer bought hosting and never picked them, so naming one leaks our supply chain, teaches them a vendor to blame,
    and gives them nothing they can act on. The registry behind this is default-deny, so an unregistered vendor is
    silent rather than exposed.

        Attributes:
            class_ (VendorFailureClass): What kind of thing this is, and therefore which link the customer gets.
                `provider_outage` links the vendor's status page. `credential_problem` is the customer's OWN account with that
                vendor — unpaid, out of quota, revoked — and links their billing page, deliberately **not** a status page,
                because the vendor is up and a green status board would only confuse.

                `refused` is **us** declining on purpose: no credits, or an account not in good standing. ⛔ Not an error, no
                vendor named, and never a status link — a vendor's status board is the wrong place to send somebody whose
                credits ran out.

                `our_fault` is everything else **including everything unclassified**. ⛔⛔ An unclassified failure is never
                reported as an outage: a 500 from our own code and a vendor outage look identical to a naive handler, and
                guessing "outage" blames a third party for our bug — the exact reverse of what §57 exists for.
            code (str): The narrower machine code, so a client can still tell a rate limit from a 5xx inside
                `provider_outage`. Open vocabulary: an unrecognised value renders through the `class`'s generic sentence rather
                than failing.
            message_key (str): A stable i18n key the client renders from its own catalogues. ⛔ Never an English sentence —
                an engine-authored sentence in a JSON body is the hardcoded user-facing string §2.7 forbids. `vendor_name` is
                interpolated into it and is itself **not** translated, being a proper noun. Example: aiError.providerOutage.
            tone (VendorFailureTone): How the surface should paint it, and it is a correctness property rather than
                decoration. A refusal is not always bad news — a board AI function that reports nothing is blocked arrives down
                the refusal path with the good answer, and painting it amber teaches a customer that good news looks like a
                fault.
            retryable (bool): Whether trying the same thing again could plausibly work.
            vendor (str | Unset): The vendor slug, present only when the customer chose that vendor. Absent otherwise —
                including for every supplier we chose.
            vendor_name (str | Unset): The vendor's own name, shown verbatim and never translated. Example: Anthropic
                (Claude).
            status_url (str | Unset): The vendor's OWN status board, opened in a new tab. Present only on `provider_outage`
                for a customer-connected vendor. A vendor with no published status page simply omits it and the sentence stands
                on its own.
            billing_url (str | Unset): Where the customer fixes a billing or quota problem on their own account with that
                vendor. Present only on `credential_problem`, and only when the problem is an empty balance (or the vendor's
                reply names both a key and a balance problem; see `keys_url`).
            keys_url (str | Unset): Where the customer mints a REPLACEMENT key on their own account with that vendor.
                Present only on `credential_problem`, and only when the key itself was rejected.

                ⛔ This or `billing_url` whenever the cause is known. A revoked key and an unpaid bill are different problems
                with different doors, and sending somebody whose key was revoked to a billing page shows them an account where
                nothing is wrong — they spend the trip and come back no better off, which is worse than no link at all. ⚖️ Both
                only when the vendor's own reply names both causes and cannot say which (ZeroBounce's "Invalid API key or your
                account ran out of credits", X1234 ruling). A vendor connected by OAuth has no keys page and correctly carries
                neither.
            retry_after (float | Unset): Seconds the vendor asked us to wait, when it told us. Omitted when nobody told us —
                ⛔ `null` and `0` are different answers and only one of them is honest.
    """

    class_: VendorFailureClass
    code: str
    message_key: str
    tone: VendorFailureTone
    retryable: bool
    vendor: str | Unset = UNSET
    vendor_name: str | Unset = UNSET
    status_url: str | Unset = UNSET
    billing_url: str | Unset = UNSET
    keys_url: str | Unset = UNSET
    retry_after: float | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        class_ = self.class_.value

        code = self.code

        message_key = self.message_key

        tone = self.tone.value

        retryable = self.retryable

        vendor = self.vendor

        vendor_name = self.vendor_name

        status_url = self.status_url

        billing_url = self.billing_url

        keys_url = self.keys_url

        retry_after = self.retry_after

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "class": class_,
                "code": code,
                "message_key": message_key,
                "tone": tone,
                "retryable": retryable,
            }
        )
        if vendor is not UNSET:
            field_dict["vendor"] = vendor
        if vendor_name is not UNSET:
            field_dict["vendor_name"] = vendor_name
        if status_url is not UNSET:
            field_dict["status_url"] = status_url
        if billing_url is not UNSET:
            field_dict["billing_url"] = billing_url
        if keys_url is not UNSET:
            field_dict["keys_url"] = keys_url
        if retry_after is not UNSET:
            field_dict["retry_after"] = retry_after

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        class_ = VendorFailureClass(d.pop("class"))

        code = d.pop("code")

        message_key = d.pop("message_key")

        tone = VendorFailureTone(d.pop("tone"))

        retryable = d.pop("retryable")

        vendor = d.pop("vendor", UNSET)

        vendor_name = d.pop("vendor_name", UNSET)

        status_url = d.pop("status_url", UNSET)

        billing_url = d.pop("billing_url", UNSET)

        keys_url = d.pop("keys_url", UNSET)

        retry_after = d.pop("retry_after", UNSET)

        vendor_failure = cls(
            class_=class_,
            code=code,
            message_key=message_key,
            tone=tone,
            retryable=retryable,
            vendor=vendor,
            vendor_name=vendor_name,
            status_url=status_url,
            billing_url=billing_url,
            keys_url=keys_url,
            retry_after=retry_after,
        )

        vendor_failure.additional_properties = d
        return vendor_failure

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
