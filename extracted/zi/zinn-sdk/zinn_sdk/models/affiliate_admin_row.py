from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.affiliate_account_commission_plan import AffiliateAccountCommissionPlan
from ..models.affiliate_account_kyc_state import AffiliateAccountKycState
from ..models.affiliate_account_payout_destination import AffiliateAccountPayoutDestination
from ..models.affiliate_account_state import AffiliateAccountState
from ..types import UNSET, Unset

T = TypeVar("T", bound="AffiliateAdminRow")


@_attrs_define
class AffiliateAdminRow:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        state (AffiliateAccountState):
        code (str): The referral code. Its alphabet excludes the characters people transcribe wrongly (`0`/`O`,
            `1`/`I`/`l`), because it is read aloud and typed off a slide.
        referral_url (str): The link to share — the public site with `?ref=CODE`.
        commission_plan (AffiliateAccountCommissionPlan): The line **new** referrals will be created on. Changing it
            never affects customers already referred.
        payout_destination (AffiliateAccountPayoutDestination):
        kyc_state (AffiliateAccountKycState):
        review_note (str | Unset):
        terms_accepted_at (datetime.datetime | None | Unset):
        applied_at (datetime.datetime | Unset):
        referral_count (int | Unset):
    """

    id: UUID
    org_id: UUID
    state: AffiliateAccountState
    code: str
    referral_url: str
    commission_plan: AffiliateAccountCommissionPlan
    payout_destination: AffiliateAccountPayoutDestination
    kyc_state: AffiliateAccountKycState
    review_note: str | Unset = UNSET
    terms_accepted_at: datetime.datetime | None | Unset = UNSET
    applied_at: datetime.datetime | Unset = UNSET
    referral_count: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        state = self.state.value

        code = self.code

        referral_url = self.referral_url

        commission_plan = self.commission_plan.value

        payout_destination = self.payout_destination.value

        kyc_state = self.kyc_state.value

        review_note = self.review_note

        terms_accepted_at: None | str | Unset
        if isinstance(self.terms_accepted_at, Unset):
            terms_accepted_at = UNSET
        elif isinstance(self.terms_accepted_at, datetime.datetime):
            terms_accepted_at = self.terms_accepted_at.isoformat()
        else:
            terms_accepted_at = self.terms_accepted_at

        applied_at: str | Unset = UNSET
        if not isinstance(self.applied_at, Unset):
            applied_at = self.applied_at.isoformat()

        referral_count = self.referral_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "state": state,
                "code": code,
                "referral_url": referral_url,
                "commission_plan": commission_plan,
                "payout_destination": payout_destination,
                "kyc_state": kyc_state,
            }
        )
        if review_note is not UNSET:
            field_dict["review_note"] = review_note
        if terms_accepted_at is not UNSET:
            field_dict["terms_accepted_at"] = terms_accepted_at
        if applied_at is not UNSET:
            field_dict["applied_at"] = applied_at
        if referral_count is not UNSET:
            field_dict["referral_count"] = referral_count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        state = AffiliateAccountState(d.pop("state"))

        code = d.pop("code")

        referral_url = d.pop("referral_url")

        commission_plan = AffiliateAccountCommissionPlan(d.pop("commission_plan"))

        payout_destination = AffiliateAccountPayoutDestination(d.pop("payout_destination"))

        kyc_state = AffiliateAccountKycState(d.pop("kyc_state"))

        review_note = d.pop("review_note", UNSET)

        def _parse_terms_accepted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                terms_accepted_at_type_0 = datetime.datetime.fromisoformat(data)

                return terms_accepted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        terms_accepted_at = _parse_terms_accepted_at(d.pop("terms_accepted_at", UNSET))

        _applied_at = d.pop("applied_at", UNSET)
        applied_at: datetime.datetime | Unset
        if isinstance(_applied_at, Unset):
            applied_at = UNSET
        else:
            applied_at = datetime.datetime.fromisoformat(_applied_at)

        referral_count = d.pop("referral_count", UNSET)

        affiliate_admin_row = cls(
            id=id,
            org_id=org_id,
            state=state,
            code=code,
            referral_url=referral_url,
            commission_plan=commission_plan,
            payout_destination=payout_destination,
            kyc_state=kyc_state,
            review_note=review_note,
            terms_accepted_at=terms_accepted_at,
            applied_at=applied_at,
            referral_count=referral_count,
        )

        affiliate_admin_row.additional_properties = d
        return affiliate_admin_row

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
