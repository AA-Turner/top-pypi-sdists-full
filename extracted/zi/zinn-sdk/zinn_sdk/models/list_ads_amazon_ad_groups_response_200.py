from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_amazon_ad_group import AdsAmazonAdGroup


T = TypeVar("T", bound="ListAdsAmazonAdGroupsResponse200")


@_attrs_define
class ListAdsAmazonAdGroupsResponse200:
    """
    Attributes:
        connection_id (UUID):
        campaign_id (str):
        step_pct (int):
        ad_groups (list[AdsAmazonAdGroup]):
    """

    connection_id: UUID
    campaign_id: str
    step_pct: int
    ad_groups: list[AdsAmazonAdGroup]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        campaign_id = self.campaign_id

        step_pct = self.step_pct

        ad_groups = []
        for ad_groups_item_data in self.ad_groups:
            ad_groups_item = ad_groups_item_data.to_dict()
            ad_groups.append(ad_groups_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "campaign_id": campaign_id,
                "step_pct": step_pct,
                "ad_groups": ad_groups,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_amazon_ad_group import AdsAmazonAdGroup  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        campaign_id = d.pop("campaign_id")

        step_pct = d.pop("step_pct")

        ad_groups = []
        _ad_groups = d.pop("ad_groups")
        for ad_groups_item_data in _ad_groups:
            ad_groups_item = AdsAmazonAdGroup.from_dict(ad_groups_item_data)

            ad_groups.append(ad_groups_item)

        list_ads_amazon_ad_groups_response_200 = cls(
            connection_id=connection_id,
            campaign_id=campaign_id,
            step_pct=step_pct,
            ad_groups=ad_groups,
        )

        list_ads_amazon_ad_groups_response_200.additional_properties = d
        return list_ads_amazon_ad_groups_response_200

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
