from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.affiliate_commission_state import AffiliateCommissionState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.affiliate_money import AffiliateMoney


T = TypeVar("T", bound="AffiliateCommissionAdminRow")


@_attrs_define
class AffiliateCommissionAdminRow:
    """
    Attributes:
        id (UUID):
        referral_id (UUID):
        state (AffiliateCommissionState):
        amount (AffiliateMoney): An amount in integer minor units plus its ISO currency (§2.8 — money is never a float,
            and never a pre-formatted string the caller cannot sum or re-localise).
        basis (AffiliateMoney): An amount in integer minor units plus its ISO currency (§2.8 — money is never a float,
            and never a pre-formatted string the caller cannot sum or re-localise).
        rate_bps (int):
        earned_at (datetime.datetime):
        available_at (datetime.datetime): When the holdback elapses and the entry can be paid.
        paid_at (datetime.datetime | None | Unset):
        org_id (UUID | Unset):
    """

    id: UUID
    referral_id: UUID
    state: AffiliateCommissionState
    amount: AffiliateMoney
    basis: AffiliateMoney
    rate_bps: int
    earned_at: datetime.datetime
    available_at: datetime.datetime
    paid_at: datetime.datetime | None | Unset = UNSET
    org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        referral_id = str(self.referral_id)

        state = self.state.value

        amount = self.amount.to_dict()

        basis = self.basis.to_dict()

        rate_bps = self.rate_bps

        earned_at = self.earned_at.isoformat()

        available_at = self.available_at.isoformat()

        paid_at: None | str | Unset
        if isinstance(self.paid_at, Unset):
            paid_at = UNSET
        elif isinstance(self.paid_at, datetime.datetime):
            paid_at = self.paid_at.isoformat()
        else:
            paid_at = self.paid_at

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "referral_id": referral_id,
                "state": state,
                "amount": amount,
                "basis": basis,
                "rate_bps": rate_bps,
                "earned_at": earned_at,
                "available_at": available_at,
            }
        )
        if paid_at is not UNSET:
            field_dict["paid_at"] = paid_at
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.affiliate_money import AffiliateMoney  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        referral_id = UUID(d.pop("referral_id"))

        state = AffiliateCommissionState(d.pop("state"))

        amount = AffiliateMoney.from_dict(d.pop("amount"))

        basis = AffiliateMoney.from_dict(d.pop("basis"))

        rate_bps = d.pop("rate_bps")

        earned_at = datetime.datetime.fromisoformat(d.pop("earned_at"))

        available_at = datetime.datetime.fromisoformat(d.pop("available_at"))

        def _parse_paid_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paid_at_type_0 = datetime.datetime.fromisoformat(data)

                return paid_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        paid_at = _parse_paid_at(d.pop("paid_at", UNSET))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        affiliate_commission_admin_row = cls(
            id=id,
            referral_id=referral_id,
            state=state,
            amount=amount,
            basis=basis,
            rate_bps=rate_bps,
            earned_at=earned_at,
            available_at=available_at,
            paid_at=paid_at,
            org_id=org_id,
        )

        affiliate_commission_admin_row.additional_properties = d
        return affiliate_commission_admin_row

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
