from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ProviderAccountAssignmentRelease")


@_attrs_define
class ProviderAccountAssignmentRelease:
    """The body of a placement release. Both fields are required and neither defaults.

    Attributes:
        category (str): Which of the subject's placements to release — a subject may hold one per category. Example:
            cdn.
        acknowledge_no_migration (bool): Must be `true`. Confirms the caller understands the zone and pull zone are not
            moved by this call; `false` is a `422` naming what to do instead. Example: True.
    """

    category: str
    acknowledge_no_migration: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        category = self.category

        acknowledge_no_migration = self.acknowledge_no_migration

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "category": category,
                "acknowledge_no_migration": acknowledge_no_migration,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        category = d.pop("category")

        acknowledge_no_migration = d.pop("acknowledge_no_migration")

        provider_account_assignment_release = cls(
            category=category,
            acknowledge_no_migration=acknowledge_no_migration,
        )

        provider_account_assignment_release.additional_properties = d
        return provider_account_assignment_release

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
