from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_database_export_ready_status import SiteDatabaseExportReadyStatus

T = TypeVar("T", bound="SiteDatabaseExportReady")


@_attrs_define
class SiteDatabaseExportReady:
    """
    Attributes:
        export_id (UUID):
        status (SiteDatabaseExportReadyStatus):
        url (str): Signed download link. It is a credential; it expires at `expires_at`.
        expires_at (datetime.datetime):
        size_bytes (int):
        filename (str): Suggested file name, `<database>.sql.gz`.
    """

    export_id: UUID
    status: SiteDatabaseExportReadyStatus
    url: str
    expires_at: datetime.datetime
    size_bytes: int
    filename: str

    def to_dict(self) -> dict[str, Any]:
        export_id = str(self.export_id)

        status = self.status.value

        url = self.url

        expires_at = self.expires_at.isoformat()

        size_bytes = self.size_bytes

        filename = self.filename

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "export_id": export_id,
                "status": status,
                "url": url,
                "expires_at": expires_at,
                "size_bytes": size_bytes,
                "filename": filename,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        export_id = UUID(d.pop("export_id"))

        status = SiteDatabaseExportReadyStatus(d.pop("status"))

        url = d.pop("url")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        size_bytes = d.pop("size_bytes")

        filename = d.pop("filename")

        site_database_export_ready = cls(
            export_id=export_id,
            status=status,
            url=url,
            expires_at=expires_at,
            size_bytes=size_bytes,
            filename=filename,
        )

        return site_database_export_ready
