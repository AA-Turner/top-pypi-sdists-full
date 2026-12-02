from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="WholesaleRateImpact")


@_attrs_define
class WholesaleRateImpact:
    """One reseller, and how their resolved rate moves on the day it lands.

    Attributes:
        program_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_name (str):
        plan_code (str): The plan the movement was measured on. A programme can hold a narrower row for one plan and not
            another, so this names at least one of the plans they sell.
        old_discount_bps (int):
        new_discount_bps (int):
        is_increase (bool): Whether the reseller **pays more** — i.e. their discount got smaller. Stated as a fact
            rather than left to be inferred from two numbers, because a consumer that got the direction backwards would send
            a reassuring note about a price rise.
    """

    program_id: UUID
    org_id: UUID
    org_name: str
    plan_code: str
    old_discount_bps: int
    new_discount_bps: int
    is_increase: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        program_id = str(self.program_id)

        org_id = str(self.org_id)

        org_name = self.org_name

        plan_code = self.plan_code

        old_discount_bps = self.old_discount_bps

        new_discount_bps = self.new_discount_bps

        is_increase = self.is_increase

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "program_id": program_id,
                "org_id": org_id,
                "org_name": org_name,
                "plan_code": plan_code,
                "old_discount_bps": old_discount_bps,
                "new_discount_bps": new_discount_bps,
                "is_increase": is_increase,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        program_id = UUID(d.pop("program_id"))

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        plan_code = d.pop("plan_code")

        old_discount_bps = d.pop("old_discount_bps")

        new_discount_bps = d.pop("new_discount_bps")

        is_increase = d.pop("is_increase")

        wholesale_rate_impact = cls(
            program_id=program_id,
            org_id=org_id,
            org_name=org_name,
            plan_code=plan_code,
            old_discount_bps=old_discount_bps,
            new_discount_bps=new_discount_bps,
            is_increase=is_increase,
        )

        wholesale_rate_impact.additional_properties = d
        return wholesale_rate_impact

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
