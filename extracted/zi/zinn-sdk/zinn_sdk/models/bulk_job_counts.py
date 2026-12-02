from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="BulkJobCounts")


@_attrs_define
class BulkJobCounts:
    """
    Attributes:
        total (int):  Example: 12.
        pending (int):  Example: 0.
        succeeded (int):  Example: 9.
        unsupported (int):  Example: 2.
        skipped (int):  Example: 0.
        failed (int):  Example: 1.
        paused (int): Held by Pause, not changed yet (P3-147). Example: 0.
        cancelled (int): Never reached: the job was stopped (P3-147). Example: 0.
    """

    total: int
    pending: int
    succeeded: int
    unsupported: int
    skipped: int
    failed: int
    paused: int
    cancelled: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        pending = self.pending

        succeeded = self.succeeded

        unsupported = self.unsupported

        skipped = self.skipped

        failed = self.failed

        paused = self.paused

        cancelled = self.cancelled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "pending": pending,
                "succeeded": succeeded,
                "unsupported": unsupported,
                "skipped": skipped,
                "failed": failed,
                "paused": paused,
                "cancelled": cancelled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        total = d.pop("total")

        pending = d.pop("pending")

        succeeded = d.pop("succeeded")

        unsupported = d.pop("unsupported")

        skipped = d.pop("skipped")

        failed = d.pop("failed")

        paused = d.pop("paused")

        cancelled = d.pop("cancelled")

        bulk_job_counts = cls(
            total=total,
            pending=pending,
            succeeded=succeeded,
            unsupported=unsupported,
            skipped=skipped,
            failed=failed,
            paused=paused,
            cancelled=cancelled,
        )

        bulk_job_counts.additional_properties = d
        return bulk_job_counts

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
