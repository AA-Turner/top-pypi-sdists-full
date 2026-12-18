from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_folder_usage_folders_item import SiteFolderUsageFoldersItem


T = TypeVar("T", bound="SiteFolderUsage")


@_attrs_define
class SiteFolderUsage:
    """One level of a site's folders by size, from `getSiteFolderUsage`. Sizes are disk usage in bytes. When `complete` is
    false the walk ran out of time: `folders` holds what was measured and `total_bytes`/`files_bytes` are null.

        Attributes:
            path (str): The folder measured, relative to the root.
            complete (bool):
            total_bytes (int | None):
            files_bytes (int | None): The loose files directly in this folder (not in a sub-folder).
            folders (list[SiteFolderUsageFoldersItem]):
    """

    path: str
    complete: bool
    total_bytes: int | None
    files_bytes: int | None
    folders: list[SiteFolderUsageFoldersItem]

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        complete = self.complete

        total_bytes: int | None
        total_bytes = self.total_bytes

        files_bytes: int | None
        files_bytes = self.files_bytes

        folders = []
        for folders_item_data in self.folders:
            folders_item = folders_item_data.to_dict()
            folders.append(folders_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "path": path,
                "complete": complete,
                "total_bytes": total_bytes,
                "files_bytes": files_bytes,
                "folders": folders,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_folder_usage_folders_item import SiteFolderUsageFoldersItem  # noqa: PLC0415

        d = dict(src_dict)
        path = d.pop("path")

        complete = d.pop("complete")

        def _parse_total_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        total_bytes = _parse_total_bytes(d.pop("total_bytes"))

        def _parse_files_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        files_bytes = _parse_files_bytes(d.pop("files_bytes"))

        folders = []
        _folders = d.pop("folders")
        for folders_item_data in _folders:
            folders_item = SiteFolderUsageFoldersItem.from_dict(folders_item_data)

            folders.append(folders_item)

        site_folder_usage = cls(
            path=path,
            complete=complete,
            total_bytes=total_bytes,
            files_bytes=files_bytes,
            folders=folders,
        )

        return site_folder_usage
