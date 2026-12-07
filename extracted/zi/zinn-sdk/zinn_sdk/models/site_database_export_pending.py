from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_database_export_pending_status import SiteDatabaseExportPendingStatus

T = TypeVar("T", bound="SiteDatabaseExportPending")


@_attrs_define
class SiteDatabaseExportPending:
    """
    Attributes:
        export_id (UUID):
        status (SiteDatabaseExportPendingStatus):
        retry_after_seconds (int):
    """

    export_id: UUID
    status: SiteDatabaseExportPendingStatus
    retry_after_seconds: int

    def to_dict(self) -> dict[str, Any]:
        export_id = str(self.export_id)

        status = self.status.value

        retry_after_seconds = self.retry_after_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "export_id": export_id,
                "status": status,
                "retry_after_seconds": retry_after_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        export_id = UUID(d.pop("export_id"))

        status = SiteDatabaseExportPendingStatus(d.pop("status"))

        retry_after_seconds = d.pop("retry_after_seconds")

        site_database_export_pending = cls(
            export_id=export_id,
            status=status,
            retry_after_seconds=retry_after_seconds,
        )

        return site_database_export_pending
