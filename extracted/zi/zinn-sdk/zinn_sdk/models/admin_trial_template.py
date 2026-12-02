from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminTrialTemplate")


@_attrs_define
class AdminTrialTemplate:
    """A configurable trial offer. `plans` empty = the whole `product_line`.

    Attributes:
        code (str):
        name (str):
        product_line (str):
        duration_days (int):
        max_sites (int):
        requires_card (bool):
        is_active (bool):
        plans (list[str]): Plan codes this trial is offered on. Empty = every plan in the line.
        min_duration_days (int): Lower bound staff may set. Served rather than hardcoded in the console, so the two
            cannot drift into a form that rejects a value the API accepts.
        max_duration_days (int):
    """

    code: str
    name: str
    product_line: str
    duration_days: int
    max_sites: int
    requires_card: bool
    is_active: bool
    plans: list[str]
    min_duration_days: int
    max_duration_days: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        product_line = self.product_line

        duration_days = self.duration_days

        max_sites = self.max_sites

        requires_card = self.requires_card

        is_active = self.is_active

        plans = self.plans

        min_duration_days = self.min_duration_days

        max_duration_days = self.max_duration_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "product_line": product_line,
                "duration_days": duration_days,
                "max_sites": max_sites,
                "requires_card": requires_card,
                "is_active": is_active,
                "plans": plans,
                "min_duration_days": min_duration_days,
                "max_duration_days": max_duration_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        product_line = d.pop("product_line")

        duration_days = d.pop("duration_days")

        max_sites = d.pop("max_sites")

        requires_card = d.pop("requires_card")

        is_active = d.pop("is_active")

        plans = cast(list[str], d.pop("plans"))

        min_duration_days = d.pop("min_duration_days")

        max_duration_days = d.pop("max_duration_days")

        admin_trial_template = cls(
            code=code,
            name=name,
            product_line=product_line,
            duration_days=duration_days,
            max_sites=max_sites,
            requires_card=requires_card,
            is_active=is_active,
            plans=plans,
            min_duration_days=min_duration_days,
            max_duration_days=max_duration_days,
        )

        admin_trial_template.additional_properties = d
        return admin_trial_template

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
