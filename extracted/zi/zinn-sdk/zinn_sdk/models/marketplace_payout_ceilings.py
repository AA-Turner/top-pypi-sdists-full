from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplacePayoutCeilings")


@_attrs_define
class MarketplacePayoutCeilings:
    """
    Attributes:
        per_payout_minor (int):  Example: 500000.
        per_run_minor (int):  Example: 2000000.
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        updated_by (str | Unset):
        updated_at (datetime.datetime | Unset):
    """

    per_payout_minor: int
    per_run_minor: int
    currency: str
    updated_by: str | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        per_payout_minor = self.per_payout_minor

        per_run_minor = self.per_run_minor

        currency = self.currency

        updated_by = self.updated_by

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "per_payout_minor": per_payout_minor,
                "per_run_minor": per_run_minor,
                "currency": currency,
            }
        )
        if updated_by is not UNSET:
            field_dict["updated_by"] = updated_by
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        per_payout_minor = d.pop("per_payout_minor")

        per_run_minor = d.pop("per_run_minor")

        currency = d.pop("currency")

        updated_by = d.pop("updated_by", UNSET)

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        marketplace_payout_ceilings = cls(
            per_payout_minor=per_payout_minor,
            per_run_minor=per_run_minor,
            currency=currency,
            updated_by=updated_by,
            updated_at=updated_at,
        )

        marketplace_payout_ceilings.additional_properties = d
        return marketplace_payout_ceilings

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
