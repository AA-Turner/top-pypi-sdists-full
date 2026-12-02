from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="XeroSyncCounts")


@_attrs_define
class XeroSyncCounts:
    """How this organization's invoices stand with Xero.

    Attributes:
        pending (int): Waiting to be sent. Non-zero with a dead connection is the queue.
        synced (int):
        failed (int): Refused by Xero for a reason retrying will not fix.
    """

    pending: int
    synced: int
    failed: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pending = self.pending

        synced = self.synced

        failed = self.failed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pending": pending,
                "synced": synced,
                "failed": failed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pending = d.pop("pending")

        synced = d.pop("synced")

        failed = d.pop("failed")

        xero_sync_counts = cls(
            pending=pending,
            synced=synced,
            failed=failed,
        )

        xero_sync_counts.additional_properties = d
        return xero_sync_counts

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
