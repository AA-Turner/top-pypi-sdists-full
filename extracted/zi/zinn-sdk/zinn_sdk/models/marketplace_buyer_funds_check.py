from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MarketplaceBuyerFundsCheck")


@_attrs_define
class MarketplaceBuyerFundsCheck:
    """s1014 L69 (docs/1068 §7, Q11) — staff saw proof that a buyer org can pay up to `amount_minor` (integer minor units)
    in `currency`, until `expires_at`.

        Attributes:
            id (UUID):
            org_id (UUID):
            amount_minor (int):
            currency (str):
            note (str):
            checked_by (str):
            checked_at (datetime.datetime):
            expires_at (datetime.datetime):
    """

    id: UUID
    org_id: UUID
    amount_minor: int
    currency: str
    note: str
    checked_by: str
    checked_at: datetime.datetime
    expires_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        amount_minor = self.amount_minor

        currency = self.currency

        note = self.note

        checked_by = self.checked_by

        checked_at = self.checked_at.isoformat()

        expires_at = self.expires_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "amount_minor": amount_minor,
                "currency": currency,
                "note": note,
                "checked_by": checked_by,
                "checked_at": checked_at,
                "expires_at": expires_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        note = d.pop("note")

        checked_by = d.pop("checked_by")

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        marketplace_buyer_funds_check = cls(
            id=id,
            org_id=org_id,
            amount_minor=amount_minor,
            currency=currency,
            note=note,
            checked_by=checked_by,
            checked_at=checked_at,
            expires_at=expires_at,
        )

        marketplace_buyer_funds_check.additional_properties = d
        return marketplace_buyer_funds_check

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
