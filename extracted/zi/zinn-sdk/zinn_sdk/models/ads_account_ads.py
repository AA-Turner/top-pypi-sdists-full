from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_account_ads_ad_groups_item import AdsAccountAdsAdGroupsItem
    from ..models.ads_account_ads_ads_item import AdsAccountAdsAdsItem
    from ..models.ads_account_ads_campaigns_item import AdsAccountAdsCampaignsItem


T = TypeVar("T", bound="AdsAccountAds")


@_attrs_define
class AdsAccountAds:
    """
    Attributes:
        connection_id (UUID):
        campaigns (list[AdsAccountAdsCampaignsItem]):
        ad_groups (list[AdsAccountAdsAdGroupsItem]):
        ads (list[AdsAccountAdsAdsItem]):
    """

    connection_id: UUID
    campaigns: list[AdsAccountAdsCampaignsItem]
    ad_groups: list[AdsAccountAdsAdGroupsItem]
    ads: list[AdsAccountAdsAdsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        campaigns = []
        for campaigns_item_data in self.campaigns:
            campaigns_item = campaigns_item_data.to_dict()
            campaigns.append(campaigns_item)

        ad_groups = []
        for ad_groups_item_data in self.ad_groups:
            ad_groups_item = ad_groups_item_data.to_dict()
            ad_groups.append(ad_groups_item)

        ads = []
        for ads_item_data in self.ads:
            ads_item = ads_item_data.to_dict()
            ads.append(ads_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "campaigns": campaigns,
                "ad_groups": ad_groups,
                "ads": ads,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_account_ads_ad_groups_item import AdsAccountAdsAdGroupsItem  # noqa: PLC0415
        from ..models.ads_account_ads_ads_item import AdsAccountAdsAdsItem  # noqa: PLC0415
        from ..models.ads_account_ads_campaigns_item import AdsAccountAdsCampaignsItem  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        campaigns = []
        _campaigns = d.pop("campaigns")
        for campaigns_item_data in _campaigns:
            campaigns_item = AdsAccountAdsCampaignsItem.from_dict(campaigns_item_data)

            campaigns.append(campaigns_item)

        ad_groups = []
        _ad_groups = d.pop("ad_groups")
        for ad_groups_item_data in _ad_groups:
            ad_groups_item = AdsAccountAdsAdGroupsItem.from_dict(ad_groups_item_data)

            ad_groups.append(ad_groups_item)

        ads = []
        _ads = d.pop("ads")
        for ads_item_data in _ads:
            ads_item = AdsAccountAdsAdsItem.from_dict(ads_item_data)

            ads.append(ads_item)

        ads_account_ads = cls(
            connection_id=connection_id,
            campaigns=campaigns,
            ad_groups=ad_groups,
            ads=ads,
        )

        ads_account_ads.additional_properties = d
        return ads_account_ads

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
