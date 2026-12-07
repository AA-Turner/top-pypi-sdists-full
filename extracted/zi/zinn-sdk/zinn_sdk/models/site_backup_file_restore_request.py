from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteBackupFileRestoreRequest")


@_attrs_define
class SiteBackupFileRestoreRequest:
    """
    Attributes:
        path (str): One path exactly as `GET …/backups/{backupId}/files` returned it. A path the backup does not list is
            refused with 422.
    """

    path: str

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "path": path,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        site_backup_file_restore_request = cls(
            path=path,
        )

        return site_backup_file_restore_request
