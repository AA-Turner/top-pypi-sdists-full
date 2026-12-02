from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.bulk_vendor_operation_request_operation import BulkVendorOperationRequestOperation

T = TypeVar("T", bound="BulkVendorOperationRequest")


@_attrs_define
class BulkVendorOperationRequest:
    """
    Attributes:
        operation (BulkVendorOperationRequestOperation): Which platform operation to run. ⛔ A closed set, not a
            passthrough — a client cannot name an upstream path. `block_country` and `delete` are deliberately absent and
            answer `422` with the reason if asked for.
        site_ids (list[UUID]): The sites to act on, in the caller's own organisation. ⚠️ Site ids only — never vendor
            package ids.
    """

    operation: BulkVendorOperationRequestOperation
    site_ids: list[UUID]

    def to_dict(self) -> dict[str, Any]:
        operation = self.operation.value

        site_ids = []
        for site_ids_item_data in self.site_ids:
            site_ids_item = str(site_ids_item_data)
            site_ids.append(site_ids_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "operation": operation,
                "site_ids": site_ids,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        operation = BulkVendorOperationRequestOperation(d.pop("operation"))

        site_ids = []
        _site_ids = d.pop("site_ids")
        for site_ids_item_data in _site_ids:
            site_ids_item = UUID(site_ids_item_data)

            site_ids.append(site_ids_item)

        bulk_vendor_operation_request = cls(
            operation=operation,
            site_ids=site_ids,
        )

        return bulk_vendor_operation_request
