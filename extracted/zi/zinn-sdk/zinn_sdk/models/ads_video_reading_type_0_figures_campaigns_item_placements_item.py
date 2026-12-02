from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsVideoReadingType0FiguresCampaignsItemPlacementsItem")


@_attrs_define
class AdsVideoReadingType0FiguresCampaignsItemPlacementsItem:
    """
    Attributes:
        placement (str):
        type_ (str):
        name (str):
        url (str):
        impressions (int):
        clicks (int):
        cost_micros (int):
        conversions (float):
        view_through (float):
    """

    placement: str
    type_: str
    name: str
    url: str
    impressions: int
    clicks: int
    cost_micros: int
    conversions: float
    view_through: float
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        placement = self.placement

        type_ = self.type_

        name = self.name

        url = self.url

        impressions = self.impressions

        clicks = self.clicks

        cost_micros = self.cost_micros

        conversions = self.conversions

        view_through = self.view_through

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "placement": placement,
                "type": type_,
                "name": name,
                "url": url,
                "impressions": impressions,
                "clicks": clicks,
                "cost_micros": cost_micros,
                "conversions": conversions,
                "view_through": view_through,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        placement = d.pop("placement")

        type_ = d.pop("type")

        name = d.pop("name")

        url = d.pop("url")

        impressions = d.pop("impressions")

        clicks = d.pop("clicks")

        cost_micros = d.pop("cost_micros")

        conversions = d.pop("conversions")

        view_through = d.pop("view_through")

        ads_video_reading_type_0_figures_campaigns_item_placements_item = cls(
            placement=placement,
            type_=type_,
            name=name,
            url=url,
            impressions=impressions,
            clicks=clicks,
            cost_micros=cost_micros,
            conversions=conversions,
            view_through=view_through,
        )

        ads_video_reading_type_0_figures_campaigns_item_placements_item.additional_properties = d
        return ads_video_reading_type_0_figures_campaigns_item_placements_item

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
