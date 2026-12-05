from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TransferCandidate")


@_attrs_define
class TransferCandidate:
    """
    Attributes:
        fqdn (str):
        tld (str):
        eligible (bool):
        reason (None | str): Why this name cannot be transferred. `TLD_NOT_OFFERED` — we do not sell that extension, or
            the name is not registrable (a sub-domain). `NOT_REGISTERED` — the name is available, so it is a registration,
            not a transfer. `CHECK_FAILED` — the registrar could not be asked, so the answer is "try again", **not** "you
            can buy it instead"; those are different facts and the customer's next action differs. `ALREADY_ON_PLATFORM` —
            this organisation already holds it (registered here, a transfer already in hand) or has connected it with
            externally managed DNS; a connected name can be transferred in whatever runs on it (a site, mail or a DNS zone
            here keeps its delegation through the transfer). `NOT_TRANSFERABLE_HERE` — the name is held on the platform
            outside this organisation, so fulfilment could never take it in; refused before payment with neutral copy that
            names no organisation (the cart and order placement refuse it with
            `refusal.checkout.domainNotTransferableHere`). `MAIL_LIVE_ON_NAME` — no longer produced (mail does not refuse a
            connected name since XFERCONN, 2026-12-01); kept so older clients still render it. `NOT_PRICED` — we sell the
            TLD but hold no transfer price in this currency. Read from the registry's own record (RDAP), before payment
            (P6d-017): `LOCKED` — a client or server transfer lock is on; unlock it at the current registrar and check
            again. `TOO_NEW` — registered under 60 days ago, and `RECENTLY_TRANSFERRED` — transferred under 60 days ago;
            both carry `eligible_from`. `REDEMPTION` — in redemption or pending delete; the current registrar must restore
            it first. `PREMIUM_NAME` — the registrar prices this name at a registry premium (P6d-003); the cart refuses it
            on add with the same code, so it is refused here before anybody pays.
        amount_minor (int | None): What this name costs as the next line of a basket holding the eligible rows above it,
            priced the way the cart prices it: with the automatic free-transfer offer (its allowance for a never-paid
            account and its cost ceiling), so a row the confirm prices 0 says 0 here. A plan-included free transfer is
            applied only by the cart. `null` on a refused row.
        currency (None | str):
        grants_year (bool | None): Whether the registry adds a year to the term when the transfer completes. ⛔ `null`
            means **unknown, not "no"** — true for every gTLD under ICANN's transfer policy, but country registries differ
            and we hold no source for most of them. Show the "+1 year" line only on `true`.
        eligible_from (datetime.date | None | Unset): For `TOO_NEW` and `RECENTLY_TRANSFERRED`: the first day the
            registry allows the transfer (60 days after the registration or the last transfer). `null` otherwise.
        registry_checked (bool | None | Unset): Whether the registry's own record (RDAP) was read for this name. `false`
            on an eligible row means nothing we could see blocks it but the lock state could not be read (some country
            registries publish no RDAP): show "could not check the lock", never a plain "ready". `null` where the check was
            not reached (the row was refused earlier).
        premium_checked (bool | None | Unset): Whether the registrar said, before this answer was sent, if the name is
            priced at a registry premium. `false` on an eligible row means the registry confirmed the name is registered but
            the registrar had not answered within the pre-flight's time budget: show "ready, confirmed at checkout", never a
            plain "ready". The cart re-asks the registrar before payment and refuses a premium name with `PREMIUM_NAME`.
            `null` where the check was not reached (the row was refused earlier).
    """

    fqdn: str
    tld: str
    eligible: bool
    reason: None | str
    amount_minor: int | None
    currency: None | str
    grants_year: bool | None
    eligible_from: datetime.date | None | Unset = UNSET
    registry_checked: bool | None | Unset = UNSET
    premium_checked: bool | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        tld = self.tld

        eligible = self.eligible

        reason: None | str
        reason = self.reason

        amount_minor: int | None
        amount_minor = self.amount_minor

        currency: None | str
        currency = self.currency

        grants_year: bool | None
        grants_year = self.grants_year

        eligible_from: None | str | Unset
        if isinstance(self.eligible_from, Unset):
            eligible_from = UNSET
        elif isinstance(self.eligible_from, datetime.date):
            eligible_from = self.eligible_from.isoformat()
        else:
            eligible_from = self.eligible_from

        registry_checked: bool | None | Unset
        if isinstance(self.registry_checked, Unset):
            registry_checked = UNSET
        else:
            registry_checked = self.registry_checked

        premium_checked: bool | None | Unset
        if isinstance(self.premium_checked, Unset):
            premium_checked = UNSET
        else:
            premium_checked = self.premium_checked

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
                "tld": tld,
                "eligible": eligible,
                "reason": reason,
                "amount_minor": amount_minor,
                "currency": currency,
                "grants_year": grants_year,
            }
        )
        if eligible_from is not UNSET:
            field_dict["eligible_from"] = eligible_from
        if registry_checked is not UNSET:
            field_dict["registry_checked"] = registry_checked
        if premium_checked is not UNSET:
            field_dict["premium_checked"] = premium_checked

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        tld = d.pop("tld")

        eligible = d.pop("eligible")

        def _parse_reason(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        reason = _parse_reason(d.pop("reason"))

        def _parse_amount_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        amount_minor = _parse_amount_minor(d.pop("amount_minor"))

        def _parse_currency(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        currency = _parse_currency(d.pop("currency"))

        def _parse_grants_year(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        grants_year = _parse_grants_year(d.pop("grants_year"))

        def _parse_eligible_from(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                eligible_from_type_0 = datetime.date.fromisoformat(data)

                return eligible_from_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        eligible_from = _parse_eligible_from(d.pop("eligible_from", UNSET))

        def _parse_registry_checked(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        registry_checked = _parse_registry_checked(d.pop("registry_checked", UNSET))

        def _parse_premium_checked(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        premium_checked = _parse_premium_checked(d.pop("premium_checked", UNSET))

        transfer_candidate = cls(
            fqdn=fqdn,
            tld=tld,
            eligible=eligible,
            reason=reason,
            amount_minor=amount_minor,
            currency=currency,
            grants_year=grants_year,
            eligible_from=eligible_from,
            registry_checked=registry_checked,
            premium_checked=premium_checked,
        )

        transfer_candidate.additional_properties = d
        return transfer_candidate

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
