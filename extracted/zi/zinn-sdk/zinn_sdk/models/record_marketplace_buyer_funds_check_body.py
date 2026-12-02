from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="RecordMarketplaceBuyerFundsCheckBody")


@_attrs_define
class RecordMarketplaceBuyerFundsCheckBody:
    """
    Attributes:
        org_id (UUID):
        amount_minor (int):
        currency (str):
        note (str | Unset):
        valid_days (int | Unset):
    """

    org_id: UUID
    amount_minor: int
    currency: str
    note: str | Unset = UNSET
    valid_days: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        amount_minor = self.amount_minor

        currency = self.currency

        note = self.note

        valid_days = self.valid_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note
        if valid_days is not UNSET:
            field_dict["valid_days"] = valid_days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        note = d.pop("note", UNSET)

        valid_days = d.pop("valid_days", UNSET)

        record_marketplace_buyer_funds_check_body = cls(
            org_id=org_id,
            amount_minor=amount_minor,
            currency=currency,
            note=note,
            valid_days=valid_days,
        )

        record_marketplace_buyer_funds_check_body.additional_properties = d
        return record_marketplace_buyer_funds_check_body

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
