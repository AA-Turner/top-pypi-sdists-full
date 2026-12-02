from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_footprint_overview_platform_issues_items_item import (
        AdminFootprintOverviewPlatformIssuesItemsItem,
    )


T = TypeVar("T", bound="AdminFootprintOverviewPlatformIssues")


@_attrs_define
class AdminFootprintOverviewPlatformIssues:
    """Findings that are ours to fix, from each organisation's latest finished check only — so a fixed one leaves the list
    by itself on the next check. `total` is every open issue, not only those listed.

        Attributes:
            total (int):
            items (list[AdminFootprintOverviewPlatformIssuesItemsItem]):
    """

    total: int
    items: list[AdminFootprintOverviewPlatformIssuesItemsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_footprint_overview_platform_issues_items_item import (
            AdminFootprintOverviewPlatformIssuesItemsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        total = d.pop("total")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AdminFootprintOverviewPlatformIssuesItemsItem.from_dict(items_item_data)

            items.append(items_item)

        admin_footprint_overview_platform_issues = cls(
            total=total,
            items=items,
        )

        admin_footprint_overview_platform_issues.additional_properties = d
        return admin_footprint_overview_platform_issues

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
