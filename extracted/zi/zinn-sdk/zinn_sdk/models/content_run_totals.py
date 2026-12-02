from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ContentRunTotals")


@_attrs_define
class ContentRunTotals:
    """
    Attributes:
        sites (int):
        succeeded (int):
        failed (int):
        skipped (int):
        pending (int):
    """

    sites: int
    succeeded: int
    failed: int
    skipped: int
    pending: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sites = self.sites

        succeeded = self.succeeded

        failed = self.failed

        skipped = self.skipped

        pending = self.pending

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sites": sites,
                "succeeded": succeeded,
                "failed": failed,
                "skipped": skipped,
                "pending": pending,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sites = d.pop("sites")

        succeeded = d.pop("succeeded")

        failed = d.pop("failed")

        skipped = d.pop("skipped")

        pending = d.pop("pending")

        content_run_totals = cls(
            sites=sites,
            succeeded=succeeded,
            failed=failed,
            skipped=skipped,
            pending=pending,
        )

        content_run_totals.additional_properties = d
        return content_run_totals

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
