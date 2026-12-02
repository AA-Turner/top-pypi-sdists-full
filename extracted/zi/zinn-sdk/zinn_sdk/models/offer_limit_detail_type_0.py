from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OfferLimitDetailType0")


@_attrs_define
class OfferLimitDetailType0:
    """The allowance a near-limit offer is about, with its numbers, so the card can say which one is nearly full ("Team
    member seats: 9 of 10 used"). Present only on an offer whose signal is `near_plan_limit`; null on every other offer.
    `allowance` is the entitlement code the dashboard labels.

        Attributes:
            allowance (str):  Example: team_seats.
            used (int):  Example: 9.
            limit (int):  Example: 10.
    """

    allowance: str
    used: int
    limit: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        allowance = self.allowance

        used = self.used

        limit = self.limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "allowance": allowance,
                "used": used,
                "limit": limit,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        allowance = d.pop("allowance")

        used = d.pop("used")

        limit = d.pop("limit")

        offer_limit_detail_type_0 = cls(
            allowance=allowance,
            used=used,
            limit=limit,
        )

        offer_limit_detail_type_0.additional_properties = d
        return offer_limit_detail_type_0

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
