from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_verification_start_self_billing_vat_status import (
    MarketplaceVerificationStartSelfBillingVatStatus,
)
from ..models.marketplace_verification_start_tin_unavailable_reason import (
    MarketplaceVerificationStartTinUnavailableReason,
)
from ..models.marketplace_verification_track import MarketplaceVerificationTrack
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceVerificationStart")


@_attrs_define
class MarketplaceVerificationStart:
    """
    Attributes:
        track (MarketplaceVerificationTrack): Which set of rules the identity file is judged against (docs/82 §7a). The
            company track is not the individual track with extra fields: the required documents, the number of natural
            persons and the approval rule all differ.
        legal_name (str): The name exactly as it appears on the documents — a person's on the individual track, the
            company's on the company track. Not the storefront name: a storefront name is chosen and a legal name is given,
            and screening the wrong one screens nothing.
        country (str | Unset): ISO-3166-1 alpha-2.
        company_number (str | Unset):
        registered_address (str | Unset):
        tin (str | Unset): The seller's Tax Identification Number (docs/298 §2). For a UK **company** this is the CRN;
            for a UK **individual** their National Insurance number; elsewhere the local TIN. ⛔ Required before the file can
            be submitted or a payout released — HMRC's schema makes it a mandatory element, so a missing one is a return
            that cannot be produced, not a blank field. Give this OR `tin_unavailable_reason`, never both.
        tin_issued_in (str | Unset): ISO-3166-1 alpha-2 jurisdiction that ISSUED the TIN. ⛔ Not the same as `country`: a
            person resident in Ireland can hold a UK NI number, and reporting the residence country as the issuer is a wrong
            fact about a real taxpayer.
        tin_unavailable_reason (MarketplaceVerificationStartTinUnavailableReason | Unset): Why there is no TIN, where
            there legitimately is none. ⛔ There is deliberately no "seller refused" value — that is not a reason a TIN is
            unavailable, it is the reason the payout is blocked. A stated reason is filed as `<TIN unknown="true"/>`.
        residential_address (str | Unset): The individual seller's primary residence, as DAC7 asks for it. Individual
            track only — on the company track the primary address is `registered_address`, and a second column would be one
            address in two places free to disagree.
        residence_country (str | Unset): ISO-3166-1 alpha-2 country the seller LIVES in (KYC, `docs/82` §7a). Empty
            means the same as `country`. Refused (422 `RESIDENCE_COUNTRY_INVALID`) when it is not a country on the ISO list;
            omit the key to leave the stored value alone.
        payout_bank_country (str | Unset): ISO-3166-1 alpha-2 country the seller's payout bank is in (KYC, `docs/82`
            §7a). Required before a payout: a file without it reads `information_needed` and the payout is held with
            `country_details_incomplete`. Refused (422 `PAYOUT_BANK_COUNTRY_INVALID`) when it is not a country. ⭐ On an
            APPROVED file that owes information, this endpoint accepts the data items (country, residence and payout-bank
            country, TIN and its country, the residential address) and nothing else; the approval stands. `country` and
            `tin_issued_in` are refused the same way (`COUNTRY_INVALID`, `TIN_ISSUED_IN_INVALID`); a newly declared
            restricted country is refused with `COUNTRY_RESTRICTED`.
        accept_self_billing (bool | Unset): Accept the self-billing agreement (docs/82 §8). Recorded with a timestamp
            and never cleared; required before the file can be submitted. Refused while `self_billing_vat_status` is
            `unknown` — we raise the invoice in your name, so we have to know your tax position before we do.
        self_billing_vat_status (MarketplaceVerificationStartSelfBillingVatStatus | Unset): Whether you are VAT
            registered. `not_registered` is a perfectly ordinary answer and self-bills correctly with no number on the
            document; what we cannot do is proceed without an answer, because an absent number would then mean either "they
            are not registered" or "we never asked" and the invoice would be wrong in one of those cases.
        self_billing_vat_number (str | Unset): Your VAT registration number. Required when `self_billing_vat_status` is
            `registered`: an invoice we raise in your name must show it, or neither of us can account for the tax on it.
    """

    track: MarketplaceVerificationTrack
    legal_name: str
    country: str | Unset = UNSET
    company_number: str | Unset = UNSET
    registered_address: str | Unset = UNSET
    tin: str | Unset = UNSET
    tin_issued_in: str | Unset = UNSET
    tin_unavailable_reason: MarketplaceVerificationStartTinUnavailableReason | Unset = UNSET
    residential_address: str | Unset = UNSET
    residence_country: str | Unset = UNSET
    payout_bank_country: str | Unset = UNSET
    accept_self_billing: bool | Unset = UNSET
    self_billing_vat_status: MarketplaceVerificationStartSelfBillingVatStatus | Unset = UNSET
    self_billing_vat_number: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        track = self.track.value

        legal_name = self.legal_name

        country = self.country

        company_number = self.company_number

        registered_address = self.registered_address

        tin = self.tin

        tin_issued_in = self.tin_issued_in

        tin_unavailable_reason: str | Unset = UNSET
        if not isinstance(self.tin_unavailable_reason, Unset):
            tin_unavailable_reason = self.tin_unavailable_reason.value

        residential_address = self.residential_address

        residence_country = self.residence_country

        payout_bank_country = self.payout_bank_country

        accept_self_billing = self.accept_self_billing

        self_billing_vat_status: str | Unset = UNSET
        if not isinstance(self.self_billing_vat_status, Unset):
            self_billing_vat_status = self.self_billing_vat_status.value

        self_billing_vat_number = self.self_billing_vat_number

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "track": track,
                "legal_name": legal_name,
            }
        )
        if country is not UNSET:
            field_dict["country"] = country
        if company_number is not UNSET:
            field_dict["company_number"] = company_number
        if registered_address is not UNSET:
            field_dict["registered_address"] = registered_address
        if tin is not UNSET:
            field_dict["tin"] = tin
        if tin_issued_in is not UNSET:
            field_dict["tin_issued_in"] = tin_issued_in
        if tin_unavailable_reason is not UNSET:
            field_dict["tin_unavailable_reason"] = tin_unavailable_reason
        if residential_address is not UNSET:
            field_dict["residential_address"] = residential_address
        if residence_country is not UNSET:
            field_dict["residence_country"] = residence_country
        if payout_bank_country is not UNSET:
            field_dict["payout_bank_country"] = payout_bank_country
        if accept_self_billing is not UNSET:
            field_dict["accept_self_billing"] = accept_self_billing
        if self_billing_vat_status is not UNSET:
            field_dict["self_billing_vat_status"] = self_billing_vat_status
        if self_billing_vat_number is not UNSET:
            field_dict["self_billing_vat_number"] = self_billing_vat_number

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        track = MarketplaceVerificationTrack(d.pop("track"))

        legal_name = d.pop("legal_name")

        country = d.pop("country", UNSET)

        company_number = d.pop("company_number", UNSET)

        registered_address = d.pop("registered_address", UNSET)

        tin = d.pop("tin", UNSET)

        tin_issued_in = d.pop("tin_issued_in", UNSET)

        _tin_unavailable_reason = d.pop("tin_unavailable_reason", UNSET)
        tin_unavailable_reason: MarketplaceVerificationStartTinUnavailableReason | Unset
        if isinstance(_tin_unavailable_reason, Unset):
            tin_unavailable_reason = UNSET
        else:
            tin_unavailable_reason = MarketplaceVerificationStartTinUnavailableReason(_tin_unavailable_reason)

        residential_address = d.pop("residential_address", UNSET)

        residence_country = d.pop("residence_country", UNSET)

        payout_bank_country = d.pop("payout_bank_country", UNSET)

        accept_self_billing = d.pop("accept_self_billing", UNSET)

        _self_billing_vat_status = d.pop("self_billing_vat_status", UNSET)
        self_billing_vat_status: MarketplaceVerificationStartSelfBillingVatStatus | Unset
        if isinstance(_self_billing_vat_status, Unset):
            self_billing_vat_status = UNSET
        else:
            self_billing_vat_status = MarketplaceVerificationStartSelfBillingVatStatus(_self_billing_vat_status)

        self_billing_vat_number = d.pop("self_billing_vat_number", UNSET)

        marketplace_verification_start = cls(
            track=track,
            legal_name=legal_name,
            country=country,
            company_number=company_number,
            registered_address=registered_address,
            tin=tin,
            tin_issued_in=tin_issued_in,
            tin_unavailable_reason=tin_unavailable_reason,
            residential_address=residential_address,
            residence_country=residence_country,
            payout_bank_country=payout_bank_country,
            accept_self_billing=accept_self_billing,
            self_billing_vat_status=self_billing_vat_status,
            self_billing_vat_number=self_billing_vat_number,
        )

        marketplace_verification_start.additional_properties = d
        return marketplace_verification_start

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
