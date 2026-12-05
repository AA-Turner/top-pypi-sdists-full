from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LeadsFacetsFlags")


@_attrs_define
class LeadsFacetsFlags:
    """
    Attributes:
        role_only (int):
        verified_only (int):
        has_name (int):
        has_title (int):
    """

    role_only: int
    verified_only: int
    has_name: int
    has_title: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        role_only = self.role_only

        verified_only = self.verified_only

        has_name = self.has_name

        has_title = self.has_title

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "role_only": role_only,
                "verified_only": verified_only,
                "has_name": has_name,
                "has_title": has_title,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        role_only = d.pop("role_only")

        verified_only = d.pop("verified_only")

        has_name = d.pop("has_name")

        has_title = d.pop("has_title")

        leads_facets_flags = cls(
            role_only=role_only,
            verified_only=verified_only,
            has_name=has_name,
            has_title=has_title,
        )

        leads_facets_flags.additional_properties = d
        return leads_facets_flags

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
