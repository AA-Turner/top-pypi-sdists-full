from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_footprint_issue import AdminFootprintIssue


T = TypeVar("T", bound="AdminFootprintOverviewIssueQueue")


@_attrs_define
class AdminFootprintOverviewIssueQueue:
    """The fleet queue — one row per finding that is ours to fix, with what staff decided and how many customers and sites
    show it in their latest check today.

        Attributes:
            open_ (int): Rows that are `open` or `fixing`.
            items (list[AdminFootprintIssue]):
    """

    open_: int
    items: list[AdminFootprintIssue]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        open_ = self.open_

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "open": open_,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_footprint_issue import AdminFootprintIssue  # noqa: PLC0415

        d = dict(src_dict)
        open_ = d.pop("open")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AdminFootprintIssue.from_dict(items_item_data)

            items.append(items_item)

        admin_footprint_overview_issue_queue = cls(
            open_=open_,
            items=items,
        )

        admin_footprint_overview_issue_queue.additional_properties = d
        return admin_footprint_overview_issue_queue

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
