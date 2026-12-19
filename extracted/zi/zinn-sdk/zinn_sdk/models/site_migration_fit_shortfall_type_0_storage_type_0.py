from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteMigrationFitShortfallType0StorageType0")


@_attrs_define
class SiteMigrationFitShortfallType0StorageType0:
    """r26: when no plan holds the move, the extra storage that does: `count` packs of `gb` GB (`code` is the pack's add-on
    code). `null` when a plan is named, or packs are not on sale to the org, or the site's disk is not a limit a pack
    raises.

        Attributes:
            code (str):
            gb (int):
            count (int):
    """

    code: str
    gb: int
    count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        gb = self.gb

        count = self.count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "gb": gb,
                "count": count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        gb = d.pop("gb")

        count = d.pop("count")

        site_migration_fit_shortfall_type_0_storage_type_0 = cls(
            code=code,
            gb=gb,
            count=count,
        )

        site_migration_fit_shortfall_type_0_storage_type_0.additional_properties = d
        return site_migration_fit_shortfall_type_0_storage_type_0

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
