from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.bulk_restore_result_refused_item import BulkRestoreResultRefusedItem


T = TypeVar("T", bound="BulkRestoreResult")


@_attrs_define
class BulkRestoreResult:
    """The outcome of restoring every restorable site for one org.

    Attributes:
        restored_site_ids (list[UUID]):
        refused (list[BulkRestoreResultRefusedItem]): Each site that could not be restored, with the reason code.
    """

    restored_site_ids: list[UUID]
    refused: list[BulkRestoreResultRefusedItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        restored_site_ids = []
        for restored_site_ids_item_data in self.restored_site_ids:
            restored_site_ids_item = str(restored_site_ids_item_data)
            restored_site_ids.append(restored_site_ids_item)

        refused = []
        for refused_item_data in self.refused:
            refused_item = refused_item_data.to_dict()
            refused.append(refused_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "restored_site_ids": restored_site_ids,
                "refused": refused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.bulk_restore_result_refused_item import BulkRestoreResultRefusedItem  # noqa: PLC0415

        d = dict(src_dict)
        restored_site_ids = []
        _restored_site_ids = d.pop("restored_site_ids")
        for restored_site_ids_item_data in _restored_site_ids:
            restored_site_ids_item = UUID(restored_site_ids_item_data)

            restored_site_ids.append(restored_site_ids_item)

        refused = []
        _refused = d.pop("refused")
        for refused_item_data in _refused:
            refused_item = BulkRestoreResultRefusedItem.from_dict(refused_item_data)

            refused.append(refused_item)

        bulk_restore_result = cls(
            restored_site_ids=restored_site_ids,
            refused=refused,
        )

        bulk_restore_result.additional_properties = d
        return bulk_restore_result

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
