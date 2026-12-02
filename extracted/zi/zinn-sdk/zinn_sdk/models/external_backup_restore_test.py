from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.external_backup_restore_test_outcome import ExternalBackupRestoreTestOutcome

T = TypeVar("T", bound="ExternalBackupRestoreTest")


@_attrs_define
class ExternalBackupRestoreTest:
    """
    Attributes:
        outcome (ExternalBackupRestoreTestOutcome):
        reason (str): Empty on a pass. Otherwise a machine reason: `no_backup`, `unsupported_layout` (skipped);
            `archive_unavailable`, `extract_failed`, `unsafe_member`, `size_mismatch`, `no_files`, `no_database`,
            `wordpress_tables_missing` (failed). The dashboard words each one.
        files (int): Regular files restored and size-checked.
        tables (int): Tables found in the restored database dump.
        bytes_restored (int):
        finished_at (datetime.datetime):
    """

    outcome: ExternalBackupRestoreTestOutcome
    reason: str
    files: int
    tables: int
    bytes_restored: int
    finished_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        outcome = self.outcome.value

        reason = self.reason

        files = self.files

        tables = self.tables

        bytes_restored = self.bytes_restored

        finished_at = self.finished_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "outcome": outcome,
                "reason": reason,
                "files": files,
                "tables": tables,
                "bytes_restored": bytes_restored,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        outcome = ExternalBackupRestoreTestOutcome(d.pop("outcome"))

        reason = d.pop("reason")

        files = d.pop("files")

        tables = d.pop("tables")

        bytes_restored = d.pop("bytes_restored")

        finished_at = datetime.datetime.fromisoformat(d.pop("finished_at"))

        external_backup_restore_test = cls(
            outcome=outcome,
            reason=reason,
            files=files,
            tables=tables,
            bytes_restored=bytes_restored,
            finished_at=finished_at,
        )

        external_backup_restore_test.additional_properties = d
        return external_backup_restore_test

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
