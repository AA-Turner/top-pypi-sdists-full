from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.principal_account_restrictions_item_reason import PrincipalAccountRestrictionsItemReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="PrincipalAccountRestrictionsItem")


@_attrs_define
class PrincipalAccountRestrictionsItem:
    """
    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        reason (PrincipalAccountRestrictionsItemReason): `past_due` — a subscription the dunning ladder suspended for
            non-payment; `suspended` — the organisation itself is suspended.
        payment_lifts (bool | Unset): Whether paying what is owed lifts this restriction. `false` means it was set for
            another reason (or the reason could not be read): contact support, a payment does not lift it.
        closes_on (datetime.date | Unset): Only for `suspended`: the day the account will be CLOSED if it is still
            suspended with nothing being paid for. After closure its sites and data are kept for a further period and then
            deleted. Absent when no closure is scheduled (the account still pays for a plan, or it is not suspended).
    """

    org_id: UUID
    reason: PrincipalAccountRestrictionsItemReason
    payment_lifts: bool | Unset = UNSET
    closes_on: datetime.date | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        reason = self.reason.value

        payment_lifts = self.payment_lifts

        closes_on: str | Unset = UNSET
        if not isinstance(self.closes_on, Unset):
            closes_on = self.closes_on.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "reason": reason,
            }
        )
        if payment_lifts is not UNSET:
            field_dict["payment_lifts"] = payment_lifts
        if closes_on is not UNSET:
            field_dict["closes_on"] = closes_on

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        reason = PrincipalAccountRestrictionsItemReason(d.pop("reason"))

        payment_lifts = d.pop("payment_lifts", UNSET)

        _closes_on = d.pop("closes_on", UNSET)
        closes_on: datetime.date | Unset
        if isinstance(_closes_on, Unset):
            closes_on = UNSET
        else:
            closes_on = datetime.date.fromisoformat(_closes_on)

        principal_account_restrictions_item = cls(
            org_id=org_id,
            reason=reason,
            payment_lifts=payment_lifts,
            closes_on=closes_on,
        )

        principal_account_restrictions_item.additional_properties = d
        return principal_account_restrictions_item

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
