from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_folder_php_versions_update_folders import SiteFolderPhpVersionsUpdateFolders


T = TypeVar("T", bound="SiteFolderPhpVersionsUpdate")


@_attrs_define
class SiteFolderPhpVersionsUpdate:
    """The whole PHP-per-folder map to enforce (`{}` removes every override).

    Attributes:
        folders (SiteFolderPhpVersionsUpdateFolders):  Example: {'/legacy': '8.1'}.
    """

    folders: SiteFolderPhpVersionsUpdateFolders
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        folders = self.folders.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "folders": folders,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_folder_php_versions_update_folders import SiteFolderPhpVersionsUpdateFolders  # noqa: PLC0415

        d = dict(src_dict)
        folders = SiteFolderPhpVersionsUpdateFolders.from_dict(d.pop("folders"))

        site_folder_php_versions_update = cls(
            folders=folders,
        )

        site_folder_php_versions_update.additional_properties = d
        return site_folder_php_versions_update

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
