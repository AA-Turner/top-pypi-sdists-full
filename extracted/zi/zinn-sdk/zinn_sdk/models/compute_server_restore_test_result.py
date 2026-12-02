from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.compute_server_restore_test_result_outcome import ComputeServerRestoreTestResultOutcome

T = TypeVar("T", bound="ComputeServerRestoreTestResult")


@_attrs_define
class ComputeServerRestoreTestResult:
    """
    Attributes:
        outcome (ComputeServerRestoreTestResultOutcome):
        reason (str): A short machine word for a failure or skip, or `""` when it passed.
        files (int): How many site files the scratch restore produced.
        duration_ms (int):
        started_at (datetime.datetime):
        finished_at (datetime.datetime):
    """

    outcome: ComputeServerRestoreTestResultOutcome
    reason: str
    files: int
    duration_ms: int
    started_at: datetime.datetime
    finished_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        outcome = self.outcome.value

        reason = self.reason

        files = self.files

        duration_ms = self.duration_ms

        started_at = self.started_at.isoformat()

        finished_at = self.finished_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "outcome": outcome,
                "reason": reason,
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
        outcome = ComputeServerRestoreTestResultOutcome(d.pop("outcome"))

        reason = d.pop("reason")

        files = d.pop("files")

        duration_ms = d.pop("duration_ms")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        finished_at = datetime.datetime.fromisoformat(d.pop("finished_at"))

        compute_server_restore_test_result = cls(
            outcome=outcome,
            reason=reason,
            files=files,
            duration_ms=duration_ms,
            started_at=started_at,
            finished_at=finished_at,
        )

        return compute_server_restore_test_result
