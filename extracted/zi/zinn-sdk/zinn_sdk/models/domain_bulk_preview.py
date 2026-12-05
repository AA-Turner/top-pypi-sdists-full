from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.domain_bulk_preview_counts import DomainBulkPreviewCounts
    from ..models.domain_bulk_preview_row import DomainBulkPreviewRow


T = TypeVar("T", bound="DomainBulkPreview")


@_attrs_define
class DomainBulkPreview:
    """
    Attributes:
        action (str):
        rows (list[DomainBulkPreviewRow]):
        counts (DomainBulkPreviewCounts):
    """

    action: str
    rows: list[DomainBulkPreviewRow]
    counts: DomainBulkPreviewCounts
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        counts = self.counts.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "rows": rows,
                "counts": counts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_bulk_preview_counts import DomainBulkPreviewCounts  # noqa: PLC0415
        from ..models.domain_bulk_preview_row import DomainBulkPreviewRow  # noqa: PLC0415

        d = dict(src_dict)
        action = d.pop("action")

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = DomainBulkPreviewRow.from_dict(rows_item_data)

            rows.append(rows_item)

        counts = DomainBulkPreviewCounts.from_dict(d.pop("counts"))

        domain_bulk_preview = cls(
            action=action,
            rows=rows,
            counts=counts,
        )

        domain_bulk_preview.additional_properties = d
        return domain_bulk_preview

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
