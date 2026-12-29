from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_backup_kind import ContainerBackupKind
from ..models.container_backup_status import ContainerBackupStatus

T = TypeVar("T", bound="ContainerBackup")


@_attrs_define
class ContainerBackup:
    """
    Attributes:
        id (UUID):
        kind (ContainerBackupKind):
        status (ContainerBackupStatus):
        size_bytes (int | None):
        error (str): Plain-English reason after a failed backup or restore.
        created_at (datetime.datetime | None):
        finished_at (datetime.datetime | None):
        restored_at (datetime.datetime | None):
    """

    id: UUID
    kind: ContainerBackupKind
    status: ContainerBackupStatus
    size_bytes: int | None
    error: str
    created_at: datetime.datetime | None
    finished_at: datetime.datetime | None
    restored_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        status = self.status.value

        size_bytes: int | None
        size_bytes = self.size_bytes

        error = self.error

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        restored_at: None | str
        if isinstance(self.restored_at, datetime.datetime):
            restored_at = self.restored_at.isoformat()
        else:
            restored_at = self.restored_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "status": status,
                "size_bytes": size_bytes,
                "error": error,
                "created_at": created_at,
                "finished_at": finished_at,
                "restored_at": restored_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = ContainerBackupKind(d.pop("kind"))

        status = ContainerBackupStatus(d.pop("status"))

        def _parse_size_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        size_bytes = _parse_size_bytes(d.pop("size_bytes"))

        error = d.pop("error")

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        def _parse_restored_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                restored_at_type_0 = datetime.datetime.fromisoformat(data)

                return restored_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        restored_at = _parse_restored_at(d.pop("restored_at"))

        container_backup = cls(
            id=id,
            kind=kind,
            status=status,
            size_bytes=size_bytes,
            error=error,
            created_at=created_at,
            finished_at=finished_at,
            restored_at=restored_at,
        )

        container_backup.additional_properties = d
        return container_backup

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
