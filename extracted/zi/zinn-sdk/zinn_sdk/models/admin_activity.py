from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_activity_counts_item import AdminActivityCountsItem
    from ..models.admin_activity_item import AdminActivityItem
    from ..models.admin_activity_kinds_item import AdminActivityKindsItem


T = TypeVar("T", bound="AdminActivity")


@_attrs_define
class AdminActivity:
    """
    Attributes:
        cursor (datetime.datetime): Send back as `since` on the next poll.
        poll_seconds (int):
        groups (list[str]):
        kinds (list[AdminActivityKindsItem]):
        counts (list[AdminActivityCountsItem]):
        items (list[AdminActivityItem]):
    """

    cursor: datetime.datetime
    poll_seconds: int
    groups: list[str]
    kinds: list[AdminActivityKindsItem]
    counts: list[AdminActivityCountsItem]
    items: list[AdminActivityItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cursor = self.cursor.isoformat()

        poll_seconds = self.poll_seconds

        groups = self.groups

        kinds = []
        for kinds_item_data in self.kinds:
            kinds_item = kinds_item_data.to_dict()
            kinds.append(kinds_item)

        counts = []
        for counts_item_data in self.counts:
            counts_item = counts_item_data.to_dict()
            counts.append(counts_item)

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cursor": cursor,
                "poll_seconds": poll_seconds,
                "groups": groups,
                "kinds": kinds,
                "counts": counts,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_activity_counts_item import AdminActivityCountsItem  # noqa: PLC0415
        from ..models.admin_activity_item import AdminActivityItem  # noqa: PLC0415
        from ..models.admin_activity_kinds_item import AdminActivityKindsItem  # noqa: PLC0415

        d = dict(src_dict)
        cursor = datetime.datetime.fromisoformat(d.pop("cursor"))

        poll_seconds = d.pop("poll_seconds")

        groups = cast(list[str], d.pop("groups"))

        kinds = []
        _kinds = d.pop("kinds")
        for kinds_item_data in _kinds:
            kinds_item = AdminActivityKindsItem.from_dict(kinds_item_data)

            kinds.append(kinds_item)

        counts = []
        _counts = d.pop("counts")
        for counts_item_data in _counts:
            counts_item = AdminActivityCountsItem.from_dict(counts_item_data)

            counts.append(counts_item)

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AdminActivityItem.from_dict(items_item_data)

            items.append(items_item)

        admin_activity = cls(
            cursor=cursor,
            poll_seconds=poll_seconds,
            groups=groups,
            kinds=kinds,
            counts=counts,
            items=items,
        )

        admin_activity.additional_properties = d
        return admin_activity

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
