from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_restore_test_result_outcome import SiteRestoreTestResultOutcome

T = TypeVar("T", bound="SiteRestoreTestResult")


@_attrs_define
class SiteRestoreTestResult:
    """
    Attributes:
        outcome (SiteRestoreTestResultOutcome):
        reason (str): A short machine word for a failure or skip, or `""` when it passed.
        backup_id (None | UUID): The backup that was tested; `null` when there was none to test.
        files (int): How many site files the scratch restore produced.
        duration_ms (int):
        started_at (datetime.datetime):
        finished_at (datetime.datetime):
    """

    outcome: SiteRestoreTestResultOutcome
    reason: str
    backup_id: None | UUID
    files: int
    duration_ms: int
    started_at: datetime.datetime
    finished_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        outcome = self.outcome.value

        reason = self.reason

        backup_id: None | str
        if isinstance(self.backup_id, UUID):
            backup_id = str(self.backup_id)
        else:
            backup_id = self.backup_id

        files = self.files

        duration_ms = self.duration_ms

        started_at = self.started_at.isoformat()

        finished_at = self.finished_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "outcome": outcome,
                "reason": reason,
                "backup_id": backup_id,
                "files": files,
                "duration_ms": duration_ms,
                "started_at": started_at,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        outcome = SiteRestoreTestResultOutcome(d.pop("outcome"))

        reason = d.pop("reason")

        def _parse_backup_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                backup_id_type_0 = UUID(data)

                return backup_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        backup_id = _parse_backup_id(d.pop("backup_id"))

        files = d.pop("files")

        duration_ms = d.pop("duration_ms")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        finished_at = datetime.datetime.fromisoformat(d.pop("finished_at"))

        site_restore_test_result = cls(
            outcome=outcome,
            reason=reason,
            backup_id=backup_id,
            files=files,
            duration_ms=duration_ms,
            started_at=started_at,
            finished_at=finished_at,
        )

        return site_restore_test_result
