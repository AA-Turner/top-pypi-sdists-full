from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AccountCredit")


@_attrs_define
class AccountCredit:
    """An immutable staff-granted account credit (docs/05 §billing, §2.8).

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        amount_minor (int): The granted amount in integer minor units of `currency` (always positive).
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        granted_by (str): The staff actor who granted it (`user:<id>`).
        created_at (datetime.datetime):
        reason (str | Unset):
    """

    id: UUID
    org_id: UUID
    amount_minor: int
    currency: str
    granted_by: str
    created_at: datetime.datetime
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        amount_minor = self.amount_minor

        currency = self.currency

        granted_by = self.granted_by

        created_at = self.created_at.isoformat()

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "amount_minor": amount_minor,
                "currency": currency,
                "granted_by": granted_by,
                "created_at": created_at,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        granted_by = d.pop("granted_by")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        reason = d.pop("reason", UNSET)

        account_credit = cls(
            id=id,
            org_id=org_id,
            amount_minor=amount_minor,
            currency=currency,
            granted_by=granted_by,
            created_at=created_at,
            reason=reason,
        )

        account_credit.additional_properties = d
        return account_credit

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
