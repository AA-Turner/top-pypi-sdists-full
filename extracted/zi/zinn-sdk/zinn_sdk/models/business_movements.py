from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="BusinessMovements")


@_attrs_define
class BusinessMovements:
    """Customers who MOVED rather than left (W26-K). Owner, 2026-08-24: *"allowing for people that switch between payment
    methods as that is not churn is just billing to different methods"*. Every counter here is an event that used to
    inflate the churn figure and now does not — kept in its own right so fixing churn costs none of the information he
    also asked for in the same breath.

        Attributes:
            plan_changes (int):
            upgrades (int):
            downgrades (int):
            lateral_changes (int): A same-price plan switch — neither an upgrade nor a downgrade, and counted as neither.
            line_moves (int):
            currency_changes (int):
            method_switches (int): Organisations that stored a DIFFERENT way to pay during the window, having already had
                one before it started. Derived from `PaymentMethod.created_at`, which is immutable — never `updated_at`, which
                is `auto_now` and moves on any write, so a figure from it would count customers who did nothing.
    """

    plan_changes: int
    upgrades: int
    downgrades: int
    lateral_changes: int
    line_moves: int
    currency_changes: int
    method_switches: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_changes = self.plan_changes

        upgrades = self.upgrades

        downgrades = self.downgrades

        lateral_changes = self.lateral_changes

        line_moves = self.line_moves

        currency_changes = self.currency_changes

        method_switches = self.method_switches

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_changes": plan_changes,
                "upgrades": upgrades,
                "downgrades": downgrades,
                "lateral_changes": lateral_changes,
                "line_moves": line_moves,
                "currency_changes": currency_changes,
                "method_switches": method_switches,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_changes = d.pop("plan_changes")

        upgrades = d.pop("upgrades")

        downgrades = d.pop("downgrades")

        lateral_changes = d.pop("lateral_changes")

        line_moves = d.pop("line_moves")

        currency_changes = d.pop("currency_changes")

        method_switches = d.pop("method_switches")

        business_movements = cls(
            plan_changes=plan_changes,
            upgrades=upgrades,
            downgrades=downgrades,
            lateral_changes=lateral_changes,
            line_moves=line_moves,
            currency_changes=currency_changes,
            method_switches=method_switches,
        )

        business_movements.additional_properties = d
        return business_movements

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
