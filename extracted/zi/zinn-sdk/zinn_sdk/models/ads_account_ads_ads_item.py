from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAccountAdsAdsItem")


@_attrs_define
class AdsAccountAdsAdsItem:
    """
    Attributes:
        resource (str):
        id (str):
        status (str):
        type_ (str): Google's ad type, e.g. RESPONSIVE_SEARCH_AD.
        headlines (list[str]):
        descriptions (list[str]):
        final_url (str):
        ad_strength (str):
        ad_group_id (str):
        campaign_id (str):
        rebuildable (bool): A delete of this ad can be rebuilt (a responsive search ad with its texts and final URL);
            other types are deleted with their snapshot but cannot be rebuilt.
    """

    resource: str
    id: str
    status: str
    type_: str
    headlines: list[str]
    descriptions: list[str]
    final_url: str
    ad_strength: str
    ad_group_id: str
    campaign_id: str
    rebuildable: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        resource = self.resource

        id = self.id

        status = self.status

        type_ = self.type_

        headlines = self.headlines

        descriptions = self.descriptions

        final_url = self.final_url

        ad_strength = self.ad_strength

        ad_group_id = self.ad_group_id

        campaign_id = self.campaign_id

        rebuildable = self.rebuildable

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "resource": resource,
                "id": id,
                "status": status,
                "type": type_,
                "headlines": headlines,
                "descriptions": descriptions,
                "final_url": final_url,
                "ad_strength": ad_strength,
                "ad_group_id": ad_group_id,
                "campaign_id": campaign_id,
                "rebuildable": rebuildable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        resource = d.pop("resource")

        id = d.pop("id")

        status = d.pop("status")

        type_ = d.pop("type")

        headlines = cast(list[str], d.pop("headlines"))

        descriptions = cast(list[str], d.pop("descriptions"))

        final_url = d.pop("final_url")

        ad_strength = d.pop("ad_strength")

        ad_group_id = d.pop("ad_group_id")

        campaign_id = d.pop("campaign_id")

        rebuildable = d.pop("rebuildable")

        ads_account_ads_ads_item = cls(
            resource=resource,
            id=id,
            status=status,
            type_=type_,
            headlines=headlines,
            descriptions=descriptions,
            final_url=final_url,
            ad_strength=ad_strength,
            ad_group_id=ad_group_id,
            campaign_id=campaign_id,
            rebuildable=rebuildable,
        )

        ads_account_ads_ads_item.additional_properties = d
        return ads_account_ads_ads_item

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
