from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_backup_file_restore_status import SiteBackupFileRestoreStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteBackupFileRestore")


@_attrs_define
class SiteBackupFileRestore:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backup_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        path (str):
        sha256 (str): The SHA-256 of the live file, read back after the write. Equal to the backup's checksum on
            success.
        restore_point_id (str): The backup taken of the site just before this restore (empty until it is taken). Restore
            it to undo this restore.
        status (SiteBackupFileRestoreStatus):
        error (str): Why it failed; empty otherwise.
        org_id (str | Unset):
        expected_sha256 (str | Unset): The file's SHA-256 in the backup (set when the restore was requested).
        requested_by (str | Unset):
        started_at (datetime.datetime | Unset):
        finished_at (datetime.datetime | None | Unset):
    """

    id: UUID
    site_id: UUID
    backup_id: UUID
    path: str
    sha256: str
    restore_point_id: str
    status: SiteBackupFileRestoreStatus
    error: str
    org_id: str | Unset = UNSET
    expected_sha256: str | Unset = UNSET
    requested_by: str | Unset = UNSET
    started_at: datetime.datetime | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        backup_id = str(self.backup_id)

        path = self.path

        sha256 = self.sha256

        restore_point_id = self.restore_point_id

        status = self.status.value

        error = self.error

        org_id = self.org_id

        expected_sha256 = self.expected_sha256

        requested_by = self.requested_by

        started_at: str | Unset = UNSET
        if not isinstance(self.started_at, Unset):
            started_at = self.started_at.isoformat()

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "backup_id": backup_id,
                "path": path,
                "sha256": sha256,
                "restore_point_id": restore_point_id,
                "status": status,
                "error": error,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if expected_sha256 is not UNSET:
            field_dict["expected_sha256"] = expected_sha256
        if requested_by is not UNSET:
            field_dict["requested_by"] = requested_by
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        backup_id = UUID(d.pop("backup_id"))

        path = d.pop("path")

        sha256 = d.pop("sha256")

        restore_point_id = d.pop("restore_point_id")

        status = SiteBackupFileRestoreStatus(d.pop("status"))

        error = d.pop("error")

        org_id = d.pop("org_id", UNSET)

        expected_sha256 = d.pop("expected_sha256", UNSET)

        requested_by = d.pop("requested_by", UNSET)

        _started_at = d.pop("started_at", UNSET)
        started_at: datetime.datetime | Unset
        if isinstance(_started_at, Unset):
            started_at = UNSET
        else:
            started_at = datetime.datetime.fromisoformat(_started_at)

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        site_backup_file_restore = cls(
            id=id,
            site_id=site_id,
            backup_id=backup_id,
            path=path,
            sha256=sha256,
            restore_point_id=restore_point_id,
            status=status,
            error=error,
            org_id=org_id,
            expected_sha256=expected_sha256,
            requested_by=requested_by,
            started_at=started_at,
            finished_at=finished_at,
        )

        site_backup_file_restore.additional_properties = d
        return site_backup_file_restore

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
