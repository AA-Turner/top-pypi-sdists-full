from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_business_live_summary_hosting_funnels_rows_item import (
        AdminBusinessLiveSummaryHostingFunnelsRowsItem,
    )


T = TypeVar("T", bound="AdminBusinessLiveSummaryHostingFunnels")


@_attrs_define
class AdminBusinessLiveSummaryHostingFunnels:
    """
    Attributes:
        visits_available (bool):
        visits_reason (str):
        rows (list[AdminBusinessLiveSummaryHostingFunnelsRowsItem]):
    """

    visits_available: bool
    visits_reason: str
    rows: list[AdminBusinessLiveSummaryHostingFunnelsRowsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        visits_available = self.visits_available

        visits_reason = self.visits_reason

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "visits_available": visits_available,
                "visits_reason": visits_reason,
                "rows": rows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_business_live_summary_hosting_funnels_rows_item import (
            AdminBusinessLiveSummaryHostingFunnelsRowsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        visits_available = d.pop("visits_available")

        visits_reason = d.pop("visits_reason")

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = AdminBusinessLiveSummaryHostingFunnelsRowsItem.from_dict(rows_item_data)

            rows.append(rows_item)

        admin_business_live_summary_hosting_funnels = cls(
            visits_available=visits_available,
            visits_reason=visits_reason,
            rows=rows,
        )

        admin_business_live_summary_hosting_funnels.additional_properties = d
        return admin_business_live_summary_hosting_funnels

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
