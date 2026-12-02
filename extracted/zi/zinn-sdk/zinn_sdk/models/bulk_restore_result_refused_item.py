from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.bulk_restore_result_refused_item_reason_code import BulkRestoreResultRefusedItemReasonCode

T = TypeVar("T", bound="BulkRestoreResultRefusedItem")


@_attrs_define
class BulkRestoreResultRefusedItem:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        reason_code (BulkRestoreResultRefusedItemReasonCode):
    """

    site_id: UUID
    reason_code: BulkRestoreResultRefusedItemReasonCode
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        reason_code = self.reason_code.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "reason_code": reason_code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        reason_code = BulkRestoreResultRefusedItemReasonCode(d.pop("reason_code"))

        bulk_restore_result_refused_item = cls(
            site_id=site_id,
            reason_code=reason_code,
        )

        bulk_restore_result_refused_item.additional_properties = d
        return bulk_restore_result_refused_item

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
