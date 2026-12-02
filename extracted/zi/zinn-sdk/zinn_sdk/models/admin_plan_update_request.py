from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminPlanUpdateRequest")


@_attrs_define
class AdminPlanUpdateRequest:
    """A plan's mutable metadata. Deliberately NOT the entitlements: those live on an immutable version, so changing them
    is `revisePlan` rather than another field here. At least one of `name`/`is_active`/`sort_order`/`recommended` is
    required.

        Attributes:
            name (str | Unset):
            is_active (bool | Unset): false hides the plan from the public catalogue.
            sort_order (int | Unset):
            recommended (bool | Unset): Mark (true) or unmark (false) the plan for the public plan cards' "Recommended"
                badge (owner ruling 2026-10-26).
            reason (str | Unset):
    """

    name: str | Unset = UNSET
    is_active: bool | Unset = UNSET
    sort_order: int | Unset = UNSET
    recommended: bool | Unset = UNSET
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        is_active = self.is_active

        sort_order = self.sort_order

        recommended = self.recommended

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if is_active is not UNSET:
            field_dict["is_active"] = is_active
        if sort_order is not UNSET:
            field_dict["sort_order"] = sort_order
        if recommended is not UNSET:
            field_dict["recommended"] = recommended
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        is_active = d.pop("is_active", UNSET)

        sort_order = d.pop("sort_order", UNSET)

        recommended = d.pop("recommended", UNSET)

        reason = d.pop("reason", UNSET)

        admin_plan_update_request = cls(
            name=name,
            is_active=is_active,
            sort_order=sort_order,
            recommended=recommended,
            reason=reason,
        )

        admin_plan_update_request.additional_properties = d
        return admin_plan_update_request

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
