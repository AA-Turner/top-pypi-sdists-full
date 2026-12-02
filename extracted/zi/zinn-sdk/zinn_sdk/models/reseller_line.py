from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerLine")


@_attrs_define
class ResellerLine:
    """
    Attributes:
        code (str):
        name (str):
        description (str):
        enabled (bool): Whether your clients may buy from this line. A line you have never decided about is on.
        plan_count (int): Sellable plans in this line.
        active_client_count (int): Your clients holding a live subscription in this line. They keep it if you turn the
            line off — the switch refuses new orders only.
    """

    code: str
    name: str
    description: str
    enabled: bool
    plan_count: int
    active_client_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        description = self.description

        enabled = self.enabled

        plan_count = self.plan_count

        active_client_count = self.active_client_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "description": description,
                "enabled": enabled,
                "plan_count": plan_count,
                "active_client_count": active_client_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        description = d.pop("description")

        enabled = d.pop("enabled")

        plan_count = d.pop("plan_count")

        active_client_count = d.pop("active_client_count")

        reseller_line = cls(
            code=code,
            name=name,
            description=description,
            enabled=enabled,
            plan_count=plan_count,
            active_client_count=active_client_count,
        )

        reseller_line.additional_properties = d
        return reseller_line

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
