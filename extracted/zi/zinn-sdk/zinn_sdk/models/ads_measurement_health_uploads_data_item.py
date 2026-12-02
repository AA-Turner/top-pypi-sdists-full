from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdsMeasurementHealthUploadsDataItem")


@_attrs_define
class AdsMeasurementHealthUploadsDataItem:
    """
    Attributes:
        id (UUID):
        action (str):
        failed (int):
        total (int):
        error (str):
        last_upload (str):
        since (datetime.datetime):
    """

    id: UUID
    action: str
    failed: int
    total: int
    error: str
    last_upload: str
    since: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        action = self.action

        failed = self.failed

        total = self.total

        error = self.error

        last_upload = self.last_upload

        since = self.since.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "action": action,
                "failed": failed,
                "total": total,
                "error": error,
                "last_upload": last_upload,
                "since": since,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        action = d.pop("action")

        failed = d.pop("failed")

        total = d.pop("total")

        error = d.pop("error")

        last_upload = d.pop("last_upload")

        since = datetime.datetime.fromisoformat(d.pop("since"))

        ads_measurement_health_uploads_data_item = cls(
            id=id,
            action=action,
            failed=failed,
            total=total,
            error=error,
            last_upload=last_upload,
            since=since,
        )

        return ads_measurement_health_uploads_data_item
