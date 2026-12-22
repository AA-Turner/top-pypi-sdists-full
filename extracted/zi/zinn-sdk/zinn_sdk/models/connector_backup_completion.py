from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.connector_backup_completion_status import ConnectorBackupCompletionStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectorBackupCompletion")


@_attrs_define
class ConnectorBackupCompletion:
    """
    Attributes:
        job_id (UUID):
        status (ConnectorBackupCompletionStatus):
        size_bytes (int | Unset): The plugin's own figure. A cross-check only — the recorded size comes from HEAD-ing
            the stored object.
        has_database (bool | None | Unset): Whether the archive carries the database dump (connector 1.5.30+). Recorded
            as the backup's `has_database`; absent leaves it unrecorded (null), never false. A hint only: a restore still
            looks for the dump itself.
        detail (str | Unset): Why it failed. Kept for staff and never rendered to the customer: untranslated English
            that can carry a path from their server.
    """

    job_id: UUID
    status: ConnectorBackupCompletionStatus
    size_bytes: int | Unset = UNSET
    has_database: bool | None | Unset = UNSET
    detail: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        job_id = str(self.job_id)

        status = self.status.value

        size_bytes = self.size_bytes

        has_database: bool | None | Unset
        if isinstance(self.has_database, Unset):
            has_database = UNSET
        else:
            has_database = self.has_database

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "job_id": job_id,
                "status": status,
            }
        )
        if size_bytes is not UNSET:
            field_dict["size_bytes"] = size_bytes
        if has_database is not UNSET:
            field_dict["has_database"] = has_database
        if detail is not UNSET:
            field_dict["detail"] = detail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        job_id = UUID(d.pop("job_id"))

        status = ConnectorBackupCompletionStatus(d.pop("status"))

        size_bytes = d.pop("size_bytes", UNSET)

        def _parse_has_database(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        has_database = _parse_has_database(d.pop("has_database", UNSET))

        detail = d.pop("detail", UNSET)

        connector_backup_completion = cls(
            job_id=job_id,
            status=status,
            size_bytes=size_bytes,
            has_database=has_database,
            detail=detail,
        )

        connector_backup_completion.additional_properties = d
        return connector_backup_completion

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
