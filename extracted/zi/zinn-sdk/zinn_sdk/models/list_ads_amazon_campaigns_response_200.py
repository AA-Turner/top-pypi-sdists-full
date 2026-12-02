from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_amazon_campaign import AdsAmazonCampaign


T = TypeVar("T", bound="ListAdsAmazonCampaignsResponse200")


@_attrs_define
class ListAdsAmazonCampaignsResponse200:
    """
    Attributes:
        connection_id (UUID):
        step_pct (int):
        currency (str): ISO 4217 code of the profile.
        campaigns (list[AdsAmazonCampaign]):
    """

    connection_id: UUID
    step_pct: int
    currency: str
    campaigns: list[AdsAmazonCampaign]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        step_pct = self.step_pct

        currency = self.currency

        campaigns = []
        for campaigns_item_data in self.campaigns:
            campaigns_item = campaigns_item_data.to_dict()
            campaigns.append(campaigns_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "step_pct": step_pct,
                "currency": currency,
                "campaigns": campaigns,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_amazon_campaign import AdsAmazonCampaign  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        step_pct = d.pop("step_pct")

        currency = d.pop("currency")

        campaigns = []
        _campaigns = d.pop("campaigns")
        for campaigns_item_data in _campaigns:
            campaigns_item = AdsAmazonCampaign.from_dict(campaigns_item_data)

            campaigns.append(campaigns_item)

        list_ads_amazon_campaigns_response_200 = cls(
            connection_id=connection_id,
            step_pct=step_pct,
            currency=currency,
            campaigns=campaigns,
        )

        list_ads_amazon_campaigns_response_200.additional_properties = d
        return list_ads_amazon_campaigns_response_200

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
