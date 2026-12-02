from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_analytics_impact_waste_items_item import AdsAnalyticsImpactWasteItemsItem


T = TypeVar("T", bound="AdsAnalyticsImpactWaste")


@_attrs_define
class AdsAnalyticsImpactWaste:
    """
    Attributes:
        count (int):
        cost_micros (int):
        clicks (int):
        items (list[AdsAnalyticsImpactWasteItemsItem]):
    """

    count: int
    cost_micros: int
    clicks: int
    items: list[AdsAnalyticsImpactWasteItemsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        cost_micros = self.cost_micros

        clicks = self.clicks

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "count": count,
                "cost_micros": cost_micros,
                "clicks": clicks,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_impact_waste_items_item import AdsAnalyticsImpactWasteItemsItem  # noqa: PLC0415

        d = dict(src_dict)
        count = d.pop("count")

        cost_micros = d.pop("cost_micros")

        clicks = d.pop("clicks")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AdsAnalyticsImpactWasteItemsItem.from_dict(items_item_data)

            items.append(items_item)

        ads_analytics_impact_waste = cls(
            count=count,
            cost_micros=cost_micros,
            clicks=clicks,
            items=items,
        )

        ads_analytics_impact_waste.additional_properties = d
        return ads_analytics_impact_waste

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
