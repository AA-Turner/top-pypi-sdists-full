from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.list_ads_placement_goals_response_200_placements_item import (
    ListAdsPlacementGoalsResponse200PlacementsItem,
)

if TYPE_CHECKING:
    from ..models.ads_placement_goal import AdsPlacementGoal
    from ..models.list_ads_placement_goals_response_200_campaigns_item import (
        ListAdsPlacementGoalsResponse200CampaignsItem,
    )


T = TypeVar("T", bound="ListAdsPlacementGoalsResponse200")


@_attrs_define
class ListAdsPlacementGoalsResponse200:
    """
    Attributes:
        data (list[AdsPlacementGoal]):
        campaigns (list[ListAdsPlacementGoalsResponse200CampaignsItem]):
        placements (list[ListAdsPlacementGoalsResponse200PlacementsItem]):
        min_top_clicks (int): The budget floor: a budget must buy about this many top-of-page clicks a day.
        max_keywords (int):
    """

    data: list[AdsPlacementGoal]
    campaigns: list[ListAdsPlacementGoalsResponse200CampaignsItem]
    placements: list[ListAdsPlacementGoalsResponse200PlacementsItem]
    min_top_clicks: int
    max_keywords: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        campaigns = []
        for campaigns_item_data in self.campaigns:
            campaigns_item = campaigns_item_data.to_dict()
            campaigns.append(campaigns_item)

        placements = []
        for placements_item_data in self.placements:
            placements_item = placements_item_data.value
            placements.append(placements_item)

        min_top_clicks = self.min_top_clicks

        max_keywords = self.max_keywords

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "campaigns": campaigns,
                "placements": placements,
                "min_top_clicks": min_top_clicks,
                "max_keywords": max_keywords,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_placement_goal import AdsPlacementGoal  # noqa: PLC0415
        from ..models.list_ads_placement_goals_response_200_campaigns_item import (
            ListAdsPlacementGoalsResponse200CampaignsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsPlacementGoal.from_dict(data_item_data)

            data.append(data_item)

        campaigns = []
        _campaigns = d.pop("campaigns")
        for campaigns_item_data in _campaigns:
            campaigns_item = ListAdsPlacementGoalsResponse200CampaignsItem.from_dict(campaigns_item_data)

            campaigns.append(campaigns_item)

        placements = []
        _placements = d.pop("placements")
        for placements_item_data in _placements:
            placements_item = ListAdsPlacementGoalsResponse200PlacementsItem(placements_item_data)

            placements.append(placements_item)

        min_top_clicks = d.pop("min_top_clicks")

        max_keywords = d.pop("max_keywords")

        list_ads_placement_goals_response_200 = cls(
            data=data,
            campaigns=campaigns,
            placements=placements,
            min_top_clicks=min_top_clicks,
            max_keywords=max_keywords,
        )

        list_ads_placement_goals_response_200.additional_properties = d
        return list_ads_placement_goals_response_200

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
