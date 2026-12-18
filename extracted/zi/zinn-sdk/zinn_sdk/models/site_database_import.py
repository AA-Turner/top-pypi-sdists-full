from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_database_import_status import SiteDatabaseImportStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteDatabaseImport")


@_attrs_define
class SiteDatabaseImport:
    """
    Attributes:
        id (UUID):
        database (str):
        status (SiteDatabaseImportStatus):
        size (int):
        part_size (int):
        part_count (int):
        file_name (str):
        message (str): Why it failed, when `status` is `failed`.
        safety_export_id (UUID): The safety copy taken before the load; download it with `getSiteDatabaseExport` under
            this id once the import has run.
        expires_at (datetime.datetime):
        created_at (datetime.datetime):
        finished_at (datetime.datetime | None):
        message_key (str | Unset): The refusal key of `message` (`refusal.site.databaseImportClientCommand`,
            `refusal.site.databaseImportFailed`, or for a run that did not finish `refusal.site.databaseImportUnfinished`
            when the safety copy is in storage, `refusal.site.databaseImportUnfinishedNoCopy` when it is not and nothing was
            loaded, `refusal.site.databaseImportUnfinishedUnknown` when it could not be checked) so a screen can say it in
            the reader's language; empty when there is none.
        received_parts (list[int] | Unset): Parts already stored, while `status` is `open`.
    """

    id: UUID
    database: str
    status: SiteDatabaseImportStatus
    size: int
    part_size: int
    part_count: int
    file_name: str
    message: str
    safety_export_id: UUID
    expires_at: datetime.datetime
    created_at: datetime.datetime
    finished_at: datetime.datetime | None
    message_key: str | Unset = UNSET
    received_parts: list[int] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        database = self.database

        status = self.status.value

        size = self.size

        part_size = self.part_size

        part_count = self.part_count

        file_name = self.file_name

        message = self.message

        safety_export_id = str(self.safety_export_id)

        expires_at = self.expires_at.isoformat()

        created_at = self.created_at.isoformat()

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        message_key = self.message_key

        received_parts: list[int] | Unset = UNSET
        if not isinstance(self.received_parts, Unset):
            received_parts = self.received_parts

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "database": database,
                "status": status,
                "size": size,
                "part_size": part_size,
                "part_count": part_count,
                "file_name": file_name,
                "message": message,
                "safety_export_id": safety_export_id,
                "expires_at": expires_at,
                "created_at": created_at,
                "finished_at": finished_at,
            }
        )
        if message_key is not UNSET:
            field_dict["message_key"] = message_key
        if received_parts is not UNSET:
            field_dict["received_parts"] = received_parts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        database = d.pop("database")

        status = SiteDatabaseImportStatus(d.pop("status"))

        size = d.pop("size")

        part_size = d.pop("part_size")

        part_count = d.pop("part_count")

        file_name = d.pop("file_name")

        message = d.pop("message")

        safety_export_id = UUID(d.pop("safety_export_id"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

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

        message_key = d.pop("message_key", UNSET)

        received_parts = cast(list[int], d.pop("received_parts", UNSET))

        site_database_import = cls(
            id=id,
            database=database,
            status=status,
            size=size,
            part_size=part_size,
            part_count=part_count,
            file_name=file_name,
            message=message,
            safety_export_id=safety_export_id,
            expires_at=expires_at,
            created_at=created_at,
            finished_at=finished_at,
            message_key=message_key,
            received_parts=received_parts,
        )

        return site_database_import
