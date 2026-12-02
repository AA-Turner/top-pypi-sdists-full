from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_analytics_impact_refunds_items_item import AdsAnalyticsImpactRefundsItemsItem


T = TypeVar("T", bound="AdsAnalyticsImpactRefunds")


@_attrs_define
class AdsAnalyticsImpactRefunds:
    """
    Attributes:
        count (int):
        credited_micros (int):
        items (list[AdsAnalyticsImpactRefundsItemsItem]):
    """

    count: int
    credited_micros: int
    items: list[AdsAnalyticsImpactRefundsItemsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        credited_micros = self.credited_micros

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "count": count,
                "credited_micros": credited_micros,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_impact_refunds_items_item import AdsAnalyticsImpactRefundsItemsItem  # noqa: PLC0415

        d = dict(src_dict)
        count = d.pop("count")

        credited_micros = d.pop("credited_micros")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AdsAnalyticsImpactRefundsItemsItem.from_dict(items_item_data)

            items.append(items_item)

        ads_analytics_impact_refunds = cls(
            count=count,
            credited_micros=credited_micros,
            items=items,
        )

        ads_analytics_impact_refunds.additional_properties = d
        return ads_analytics_impact_refunds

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
