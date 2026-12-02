from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteRepoSyncWrite")


@_attrs_define
class SiteRepoSyncWrite:
    """
    Attributes:
        enabled (bool):
        subdir (str | Unset): Restrict the sync to one directory of the site. Empty syncs the whole document root, which
            for a WordPress site is usually not what the customer wants.
    """

    enabled: bool
    subdir: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        subdir = self.subdir

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
            }
        )
        if subdir is not UNSET:
            field_dict["subdir"] = subdir

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        subdir = d.pop("subdir", UNSET)

        site_repo_sync_write = cls(
            enabled=enabled,
            subdir=subdir,
        )

        site_repo_sync_write.additional_properties = d
        return site_repo_sync_write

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
