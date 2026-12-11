from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_folder_php_versions_folders import SiteFolderPhpVersionsFolders


T = TypeVar("T", bound="SiteFolderPhpVersions")


@_attrs_define
class SiteFolderPhpVersions:
    """PHP per folder — folders below the site root running another PHP version.

    Attributes:
        folders (SiteFolderPhpVersionsFolders): Folder path (from the site root) to PHP version. Example: {'/legacy':
            '8.1'}.
        site_version (str): The PHP version every other folder runs. Example: 8.4.
        available (list[str]): The versions a folder may use.
        applied (bool | Unset): On a write only. `true` when the server was told and read back equal; `false` when no
            server serves the site yet and the map is recorded as desired state.
    """

    folders: SiteFolderPhpVersionsFolders
    site_version: str
    available: list[str]
    applied: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        folders = self.folders.to_dict()

        site_version = self.site_version

        available = self.available

        applied = self.applied

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "folders": folders,
                "siteVersion": site_version,
                "available": available,
            }
        )
        if applied is not UNSET:
            field_dict["applied"] = applied

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_folder_php_versions_folders import SiteFolderPhpVersionsFolders  # noqa: PLC0415

        d = dict(src_dict)
        folders = SiteFolderPhpVersionsFolders.from_dict(d.pop("folders"))

        site_version = d.pop("siteVersion")

        available = cast(list[str], d.pop("available"))

        applied = d.pop("applied", UNSET)

        site_folder_php_versions = cls(
            folders=folders,
            site_version=site_version,
            available=available,
            applied=applied,
        )

        site_folder_php_versions.additional_properties = d
        return site_folder_php_versions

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
