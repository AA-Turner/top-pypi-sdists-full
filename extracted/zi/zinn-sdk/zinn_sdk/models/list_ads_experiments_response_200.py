from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_experiment import AdsExperiment
    from ..models.list_ads_experiments_response_200_campaigns_item import ListAdsExperimentsResponse200CampaignsItem


T = TypeVar("T", bound="ListAdsExperimentsResponse200")


@_attrs_define
class ListAdsExperimentsResponse200:
    """
    Attributes:
        supported (bool):
        data (list[AdsExperiment]):
        campaigns (list[ListAdsExperimentsResponse200CampaignsItem]):
    """

    supported: bool
    data: list[AdsExperiment]
    campaigns: list[ListAdsExperimentsResponse200CampaignsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        supported = self.supported

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        campaigns = []
        for campaigns_item_data in self.campaigns:
            campaigns_item = campaigns_item_data.to_dict()
            campaigns.append(campaigns_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "supported": supported,
                "data": data,
                "campaigns": campaigns,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_experiment import AdsExperiment  # noqa: PLC0415
        from ..models.list_ads_experiments_response_200_campaigns_item import ListAdsExperimentsResponse200CampaignsItem  # noqa: PLC0415

        d = dict(src_dict)
        supported = d.pop("supported")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsExperiment.from_dict(data_item_data)

            data.append(data_item)

        campaigns = []
        _campaigns = d.pop("campaigns")
        for campaigns_item_data in _campaigns:
            campaigns_item = ListAdsExperimentsResponse200CampaignsItem.from_dict(campaigns_item_data)

            campaigns.append(campaigns_item)

        list_ads_experiments_response_200 = cls(
            supported=supported,
            data=data,
            campaigns=campaigns,
        )

        list_ads_experiments_response_200.additional_properties = d
        return list_ads_experiments_response_200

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
