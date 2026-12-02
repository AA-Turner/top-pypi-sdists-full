from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PlanMoveBlockedByItem")


@_attrs_define
class PlanMoveBlockedByItem:
    """
    Attributes:
        key (str): The entitlement key, for the client to localise. Example: max_sites.
        used (int):  Example: 7.
        limit (int):  Example: 5.
        label (str | Unset):  Example: max_sites.
        unit (str | Unset):  Example: sites.
        scope (str | Unset): The thing the numbers are about when the limit is per-domain rather than per-account. Empty
            for an account-wide limit.
    """

    key: str
    used: int
    limit: int
    label: str | Unset = UNSET
    unit: str | Unset = UNSET
    scope: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        used = self.used

        limit = self.limit

        label = self.label

        unit = self.unit

        scope = self.scope

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "used": used,
                "limit": limit,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label
        if unit is not UNSET:
            field_dict["unit"] = unit
        if scope is not UNSET:
            field_dict["scope"] = scope

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        used = d.pop("used")

        limit = d.pop("limit")

        label = d.pop("label", UNSET)

        unit = d.pop("unit", UNSET)

        scope = d.pop("scope", UNSET)

        plan_move_blocked_by_item = cls(
            key=key,
            used=used,
            limit=limit,
            label=label,
            unit=unit,
            scope=scope,
        )

        plan_move_blocked_by_item.additional_properties = d
        return plan_move_blocked_by_item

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
