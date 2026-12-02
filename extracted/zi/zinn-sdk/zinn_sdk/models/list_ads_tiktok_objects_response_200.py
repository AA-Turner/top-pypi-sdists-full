from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.list_ads_tiktok_objects_response_200_adgroups_item import ListAdsTiktokObjectsResponse200AdgroupsItem
    from ..models.list_ads_tiktok_objects_response_200_ads_item import ListAdsTiktokObjectsResponse200AdsItem
    from ..models.list_ads_tiktok_objects_response_200_campaigns_item import (
        ListAdsTiktokObjectsResponse200CampaignsItem,
    )
    from ..models.list_ads_tiktok_objects_response_200_grants import ListAdsTiktokObjectsResponse200Grants


T = TypeVar("T", bound="ListAdsTiktokObjectsResponse200")


@_attrs_define
class ListAdsTiktokObjectsResponse200:
    """
    Attributes:
        since_days (int):
        currency (str): ISO 4217 code of the ad account.
        grants (ListAdsTiktokObjectsResponse200Grants):
        campaigns (list[ListAdsTiktokObjectsResponse200CampaignsItem]):
        adgroups (list[ListAdsTiktokObjectsResponse200AdgroupsItem]):
        ads (list[ListAdsTiktokObjectsResponse200AdsItem]):
    """

    since_days: int
    currency: str
    grants: ListAdsTiktokObjectsResponse200Grants
    campaigns: list[ListAdsTiktokObjectsResponse200CampaignsItem]
    adgroups: list[ListAdsTiktokObjectsResponse200AdgroupsItem]
    ads: list[ListAdsTiktokObjectsResponse200AdsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        since_days = self.since_days

        currency = self.currency

        grants = self.grants.to_dict()

        campaigns = []
        for campaigns_item_data in self.campaigns:
            campaigns_item = campaigns_item_data.to_dict()
            campaigns.append(campaigns_item)

        adgroups = []
        for adgroups_item_data in self.adgroups:
            adgroups_item = adgroups_item_data.to_dict()
            adgroups.append(adgroups_item)

        ads = []
        for ads_item_data in self.ads:
            ads_item = ads_item_data.to_dict()
            ads.append(ads_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "since_days": since_days,
                "currency": currency,
                "grants": grants,
                "campaigns": campaigns,
                "adgroups": adgroups,
                "ads": ads,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_ads_tiktok_objects_response_200_adgroups_item import (
            ListAdsTiktokObjectsResponse200AdgroupsItem,  # noqa: PLC0415
        )
        from ..models.list_ads_tiktok_objects_response_200_ads_item import ListAdsTiktokObjectsResponse200AdsItem  # noqa: PLC0415
        from ..models.list_ads_tiktok_objects_response_200_campaigns_item import (
            ListAdsTiktokObjectsResponse200CampaignsItem,  # noqa: PLC0415
        )
        from ..models.list_ads_tiktok_objects_response_200_grants import ListAdsTiktokObjectsResponse200Grants  # noqa: PLC0415

        d = dict(src_dict)
        since_days = d.pop("since_days")

        currency = d.pop("currency")

        grants = ListAdsTiktokObjectsResponse200Grants.from_dict(d.pop("grants"))

        campaigns = []
        _campaigns = d.pop("campaigns")
        for campaigns_item_data in _campaigns:
            campaigns_item = ListAdsTiktokObjectsResponse200CampaignsItem.from_dict(campaigns_item_data)

            campaigns.append(campaigns_item)

        adgroups = []
        _adgroups = d.pop("adgroups")
        for adgroups_item_data in _adgroups:
            adgroups_item = ListAdsTiktokObjectsResponse200AdgroupsItem.from_dict(adgroups_item_data)

            adgroups.append(adgroups_item)

        ads = []
        _ads = d.pop("ads")
        for ads_item_data in _ads:
            ads_item = ListAdsTiktokObjectsResponse200AdsItem.from_dict(ads_item_data)

            ads.append(ads_item)

        list_ads_tiktok_objects_response_200 = cls(
            since_days=since_days,
            currency=currency,
            grants=grants,
            campaigns=campaigns,
            adgroups=adgroups,
            ads=ads,
        )

        list_ads_tiktok_objects_response_200.additional_properties = d
        return list_ads_tiktok_objects_response_200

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
