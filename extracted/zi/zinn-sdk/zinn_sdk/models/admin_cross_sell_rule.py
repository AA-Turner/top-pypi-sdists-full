from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_cross_sell_rule_enrollments import AdminCrossSellRuleEnrollments


T = TypeVar("T", bound="AdminCrossSellRule")


@_attrs_define
class AdminCrossSellRule:
    """
    Attributes:
        key (str):
        holder_lines (list[str]):
        offer_extra_code (str):
        offer_extra_name (str):
        offer_extra_available (bool): False when the add-on is no longer active and public — the rule then offers
            nothing.
        enabled (bool):
        priority (int):
        is_seeded (bool):
        updated_by (str):
        updated_at (datetime.datetime):
        enrollments (AdminCrossSellRuleEnrollments):
    """

    key: str
    holder_lines: list[str]
    offer_extra_code: str
    offer_extra_name: str
    offer_extra_available: bool
    enabled: bool
    priority: int
    is_seeded: bool
    updated_by: str
    updated_at: datetime.datetime
    enrollments: AdminCrossSellRuleEnrollments
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        holder_lines = self.holder_lines

        offer_extra_code = self.offer_extra_code

        offer_extra_name = self.offer_extra_name

        offer_extra_available = self.offer_extra_available

        enabled = self.enabled

        priority = self.priority

        is_seeded = self.is_seeded

        updated_by = self.updated_by

        updated_at = self.updated_at.isoformat()

        enrollments = self.enrollments.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "holder_lines": holder_lines,
                "offer_extra_code": offer_extra_code,
                "offer_extra_name": offer_extra_name,
                "offer_extra_available": offer_extra_available,
                "enabled": enabled,
                "priority": priority,
                "is_seeded": is_seeded,
                "updated_by": updated_by,
                "updated_at": updated_at,
                "enrollments": enrollments,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_cross_sell_rule_enrollments import AdminCrossSellRuleEnrollments  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        holder_lines = cast(list[str], d.pop("holder_lines"))

        offer_extra_code = d.pop("offer_extra_code")

        offer_extra_name = d.pop("offer_extra_name")

        offer_extra_available = d.pop("offer_extra_available")

        enabled = d.pop("enabled")

        priority = d.pop("priority")

        is_seeded = d.pop("is_seeded")

        updated_by = d.pop("updated_by")

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        enrollments = AdminCrossSellRuleEnrollments.from_dict(d.pop("enrollments"))

        admin_cross_sell_rule = cls(
            key=key,
            holder_lines=holder_lines,
            offer_extra_code=offer_extra_code,
            offer_extra_name=offer_extra_name,
            offer_extra_available=offer_extra_available,
            enabled=enabled,
            priority=priority,
            is_seeded=is_seeded,
            updated_by=updated_by,
            updated_at=updated_at,
            enrollments=enrollments,
        )

        admin_cross_sell_rule.additional_properties = d
        return admin_cross_sell_rule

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
