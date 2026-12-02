from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.affiliate_referral_plan import AffiliateReferralPlan
from ..models.affiliate_referral_state import AffiliateReferralState
from ..types import UNSET, Unset

T = TypeVar("T", bound="AffiliateReferral")


@_attrs_define
class AffiliateReferral:
    """A customer attributed to an affiliate, with the commission terms **frozen at the moment they converted**.

    Attributes:
        id (UUID):
        referred_org_id (UUID):
        state (AffiliateReferralState):
        plan (AffiliateReferralPlan):
        rate_bps (int):
        converted_at (datetime.datetime):
        duration_months (int | None | Unset):
        expires_at (datetime.datetime | None | Unset): End of the earning window; `null` for a lifetime referral.
    """

    id: UUID
    referred_org_id: UUID
    state: AffiliateReferralState
    plan: AffiliateReferralPlan
    rate_bps: int
    converted_at: datetime.datetime
    duration_months: int | None | Unset = UNSET
    expires_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        referred_org_id = str(self.referred_org_id)

        state = self.state.value

        plan = self.plan.value

        rate_bps = self.rate_bps

        converted_at = self.converted_at.isoformat()

        duration_months: int | None | Unset
        if isinstance(self.duration_months, Unset):
            duration_months = UNSET
        else:
            duration_months = self.duration_months

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "referred_org_id": referred_org_id,
                "state": state,
                "plan": plan,
                "rate_bps": rate_bps,
                "converted_at": converted_at,
            }
        )
        if duration_months is not UNSET:
            field_dict["duration_months"] = duration_months
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        referred_org_id = UUID(d.pop("referred_org_id"))

        state = AffiliateReferralState(d.pop("state"))

        plan = AffiliateReferralPlan(d.pop("plan"))

        rate_bps = d.pop("rate_bps")

        converted_at = datetime.datetime.fromisoformat(d.pop("converted_at"))

        def _parse_duration_months(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        duration_months = _parse_duration_months(d.pop("duration_months", UNSET))

        def _parse_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        expires_at = _parse_expires_at(d.pop("expires_at", UNSET))

        affiliate_referral = cls(
            id=id,
            referred_org_id=referred_org_id,
            state=state,
            plan=plan,
            rate_bps=rate_bps,
            converted_at=converted_at,
            duration_months=duration_months,
            expires_at=expires_at,
        )

        affiliate_referral.additional_properties = d
        return affiliate_referral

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
