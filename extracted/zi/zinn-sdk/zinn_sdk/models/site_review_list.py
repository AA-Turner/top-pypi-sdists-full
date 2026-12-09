from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_review_item import SiteReviewItem


T = TypeVar("T", bound="SiteReviewList")


@_attrs_define
class SiteReviewList:
    """
    Attributes:
        count (int):
        average (float | None):
        items (list[SiteReviewItem]):
    """

    count: int
    average: float | None
    items: list[SiteReviewItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        average: float | None
        average = self.average

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "count": count,
                "average": average,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_review_item import SiteReviewItem  # noqa: PLC0415

        d = dict(src_dict)
        count = d.pop("count")

        def _parse_average(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        average = _parse_average(d.pop("average"))

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = SiteReviewItem.from_dict(items_item_data)

            items.append(items_item)

        site_review_list = cls(
            count=count,
            average=average,
            items=items,
        )

        site_review_list.additional_properties = d
        return site_review_list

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
