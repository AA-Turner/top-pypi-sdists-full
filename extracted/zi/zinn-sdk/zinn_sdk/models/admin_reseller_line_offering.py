from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminResellerLineOffering")


@_attrs_define
class AdminResellerLineOffering:
    """
    Attributes:
        code (str):
        name (str):
        enabled (bool):
        by_default (bool): True when `enabled` comes from the ABSENCE of a row rather than a row saying so. Lets the
            screen tell a reseller who chose to sell a line from one who has never opened the screen.
        site_count (int):
    """

    code: str
    name: str
    enabled: bool
    by_default: bool
    site_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        enabled = self.enabled

        by_default = self.by_default

        site_count = self.site_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "enabled": enabled,
                "by_default": by_default,
                "site_count": site_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        enabled = d.pop("enabled")

        by_default = d.pop("by_default")

        site_count = d.pop("site_count")

        admin_reseller_line_offering = cls(
            code=code,
            name=name,
            enabled=enabled,
            by_default=by_default,
            site_count=site_count,
        )

        admin_reseller_line_offering.additional_properties = d
        return admin_reseller_line_offering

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
