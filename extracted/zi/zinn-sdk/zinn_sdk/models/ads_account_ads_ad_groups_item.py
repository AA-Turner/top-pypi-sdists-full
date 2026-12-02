from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAccountAdsAdGroupsItem")


@_attrs_define
class AdsAccountAdsAdGroupsItem:
    """
    Attributes:
        resource (str):
        id (str):
        name (str):
        status (str):
        campaign_id (str):
    """

    resource: str
    id: str
    name: str
    status: str
    campaign_id: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        resource = self.resource

        id = self.id

        name = self.name

        status = self.status

        campaign_id = self.campaign_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "resource": resource,
                "id": id,
                "name": name,
                "status": status,
                "campaign_id": campaign_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        resource = d.pop("resource")

        id = d.pop("id")

        name = d.pop("name")

        status = d.pop("status")

        campaign_id = d.pop("campaign_id")

        ads_account_ads_ad_groups_item = cls(
            resource=resource,
            id=id,
            name=name,
            status=status,
            campaign_id=campaign_id,
        )

        ads_account_ads_ad_groups_item.additional_properties = d
        return ads_account_ads_ad_groups_item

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
