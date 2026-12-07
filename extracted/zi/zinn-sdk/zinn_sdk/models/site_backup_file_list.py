from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_backup_file_list_files_item import SiteBackupFileListFilesItem


T = TypeVar("T", bound="SiteBackupFileList")


@_attrs_define
class SiteBackupFileList:
    """
    Attributes:
        backup_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        total (int): How many files match the search (all pages).
        files (list[SiteBackupFileListFilesItem]):
        next_cursor (int | None): Pass as `cursor` for the next page; `null` on the last page.
    """

    backup_id: UUID
    total: int
    files: list[SiteBackupFileListFilesItem]
    next_cursor: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        backup_id = str(self.backup_id)

        total = self.total

        files = []
        for files_item_data in self.files:
            files_item = files_item_data.to_dict()
            files.append(files_item)

        next_cursor: int | None
        next_cursor = self.next_cursor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "backup_id": backup_id,
                "total": total,
                "files": files,
                "next_cursor": next_cursor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_backup_file_list_files_item import SiteBackupFileListFilesItem  # noqa: PLC0415

        d = dict(src_dict)
        backup_id = UUID(d.pop("backup_id"))

        total = d.pop("total")

        files = []
        _files = d.pop("files")
        for files_item_data in _files:
            files_item = SiteBackupFileListFilesItem.from_dict(files_item_data)

            files.append(files_item)

        def _parse_next_cursor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        next_cursor = _parse_next_cursor(d.pop("next_cursor"))

        site_backup_file_list = cls(
            backup_id=backup_id,
            total=total,
            files=files,
            next_cursor=next_cursor,
        )

        site_backup_file_list.additional_properties = d
        return site_backup_file_list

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
