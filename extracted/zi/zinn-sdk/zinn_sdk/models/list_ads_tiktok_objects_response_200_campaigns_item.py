from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ListAdsTiktokObjectsResponse200CampaignsItem")


@_attrs_define
class ListAdsTiktokObjectsResponse200CampaignsItem:
    """
    Attributes:
        id (str):
        name (str):
        campaign_id (str):
        adgroup_id (str):
        status (str): TikTok's operation_status (ENABLE, DISABLE).
        serving (bool): TikTok reports it delivering now (secondary_status *_DELIVERY_OK).
        budget_micros (int | None): Its own budget (micros of the account currency); null when it has none of its own.
        bid_micros (int | None): Its own bid (ad groups); null when TikTok bids automatically.
        excluded_audience_ids (list[str]):
        spend_micros (int | None): Spend over the last since_days days; null when TikTok's figure is unreadable.
    """

    id: str
    name: str
    campaign_id: str
    adgroup_id: str
    status: str
    serving: bool
    budget_micros: int | None
    bid_micros: int | None
    excluded_audience_ids: list[str]
    spend_micros: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        campaign_id = self.campaign_id

        adgroup_id = self.adgroup_id

        status = self.status

        serving = self.serving

        budget_micros: int | None
        budget_micros = self.budget_micros

        bid_micros: int | None
        bid_micros = self.bid_micros

        excluded_audience_ids = self.excluded_audience_ids

        spend_micros: int | None
        spend_micros = self.spend_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "campaign_id": campaign_id,
                "adgroup_id": adgroup_id,
                "status": status,
                "serving": serving,
                "budget_micros": budget_micros,
                "bid_micros": bid_micros,
                "excluded_audience_ids": excluded_audience_ids,
                "spend_micros": spend_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        campaign_id = d.pop("campaign_id")

        adgroup_id = d.pop("adgroup_id")

        status = d.pop("status")

        serving = d.pop("serving")

        def _parse_budget_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        budget_micros = _parse_budget_micros(d.pop("budget_micros"))

        def _parse_bid_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        bid_micros = _parse_bid_micros(d.pop("bid_micros"))

        excluded_audience_ids = cast(list[str], d.pop("excluded_audience_ids"))

        def _parse_spend_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        spend_micros = _parse_spend_micros(d.pop("spend_micros"))

        list_ads_tiktok_objects_response_200_campaigns_item = cls(
            id=id,
            name=name,
            campaign_id=campaign_id,
            adgroup_id=adgroup_id,
            status=status,
            serving=serving,
            budget_micros=budget_micros,
            bid_micros=bid_micros,
            excluded_audience_ids=excluded_audience_ids,
            spend_micros=spend_micros,
        )

        list_ads_tiktok_objects_response_200_campaigns_item.additional_properties = d
        return list_ads_tiktok_objects_response_200_campaigns_item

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
