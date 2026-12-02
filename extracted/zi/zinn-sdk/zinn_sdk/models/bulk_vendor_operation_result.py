from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.bulk_vendor_site_result import BulkVendorSiteResult


T = TypeVar("T", bound="BulkVendorOperationResult")


@_attrs_define
class BulkVendorOperationResult:
    """
    Attributes:
        operation (str): The operation that was run.
        requested (int): How many sites were asked for. ⛔ `succeeded + failed + skipped` always equals this — the three
            lists are disjoint and complete, so a client can never quietly lose a site.
        succeeded (list[BulkVendorSiteResult]):
        failed (list[BulkVendorSiteResult]): Asked for, and the platform did not confirm it.
        skipped (list[BulkVendorSiteResult]): Could not be asked about at all — not on a vendor hosting package, or no
            recorded package id. Neither a success nor a failure, and shown to the customer as its own outcome.
        vendor_calls (int): How many upstream calls this took. The whole point of the endpoint is that this is much
            smaller than `requested`.
    """

    operation: str
    requested: int
    succeeded: list[BulkVendorSiteResult]
    failed: list[BulkVendorSiteResult]
    skipped: list[BulkVendorSiteResult]
    vendor_calls: int

    def to_dict(self) -> dict[str, Any]:
        operation = self.operation

        requested = self.requested

        succeeded = []
        for succeeded_item_data in self.succeeded:
            succeeded_item = succeeded_item_data.to_dict()
            succeeded.append(succeeded_item)

        failed = []
        for failed_item_data in self.failed:
            failed_item = failed_item_data.to_dict()
            failed.append(failed_item)

        skipped = []
        for skipped_item_data in self.skipped:
            skipped_item = skipped_item_data.to_dict()
            skipped.append(skipped_item)

        vendor_calls = self.vendor_calls

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "operation": operation,
                "requested": requested,
                "succeeded": succeeded,
                "failed": failed,
                "skipped": skipped,
                "vendor_calls": vendor_calls,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.bulk_vendor_site_result import BulkVendorSiteResult  # noqa: PLC0415

        d = dict(src_dict)
        operation = d.pop("operation")

        requested = d.pop("requested")

        succeeded = []
        _succeeded = d.pop("succeeded")
        for succeeded_item_data in _succeeded:
            succeeded_item = BulkVendorSiteResult.from_dict(succeeded_item_data)

            succeeded.append(succeeded_item)

        failed = []
        _failed = d.pop("failed")
        for failed_item_data in _failed:
            failed_item = BulkVendorSiteResult.from_dict(failed_item_data)

            failed.append(failed_item)

        skipped = []
        _skipped = d.pop("skipped")
        for skipped_item_data in _skipped:
            skipped_item = BulkVendorSiteResult.from_dict(skipped_item_data)

            skipped.append(skipped_item)

        vendor_calls = d.pop("vendor_calls")

        bulk_vendor_operation_result = cls(
            operation=operation,
            requested=requested,
            succeeded=succeeded,
            failed=failed,
            skipped=skipped,
            vendor_calls=vendor_calls,
        )

        return bulk_vendor_operation_result
