from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminSafeBrowsingPolicyUsage")


@_attrs_define
class AdminSafeBrowsingPolicyUsage:
    """
    Attributes:
        calls_24h (int):
        projected_month_minor (int):
    """

    calls_24h: int
    projected_month_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        calls_24h = self.calls_24h

        projected_month_minor = self.projected_month_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "calls_24h": calls_24h,
                "projected_month_minor": projected_month_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        calls_24h = d.pop("calls_24h")

        projected_month_minor = d.pop("projected_month_minor")

        admin_safe_browsing_policy_usage = cls(
            calls_24h=calls_24h,
            projected_month_minor=projected_month_minor,
        )

        admin_safe_browsing_policy_usage.additional_properties = d
        return admin_safe_browsing_policy_usage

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
