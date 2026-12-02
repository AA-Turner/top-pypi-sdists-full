from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_budget_decision import AdsBudgetDecision
    from ..models.ads_budget_decision_list_campaigns_item import AdsBudgetDecisionListCampaignsItem


T = TypeVar("T", bound="AdsBudgetDecisionList")


@_attrs_define
class AdsBudgetDecisionList:
    """
    Attributes:
        currency (str): The account's ISO 4217 currency.
        time_zone (str): ACCTTZ (docs/1006 §84) — the Google Ads account's own time zone (IANA name, Google's
            customer.time_zone, refreshed on every sync). Every date in this list (starts_on, ends_on) is that account's
            calendar day and starts at 00:00 in this zone. Empty until the first sync has read it; the dates are then UTC
            days.
        campaigns (list[AdsBudgetDecisionListCampaignsItem]): The campaigns a person can pick (those the daily audit
            stored figures for lately).
        data (list[AdsBudgetDecision]):
    """

    currency: str
    time_zone: str
    campaigns: list[AdsBudgetDecisionListCampaignsItem]
    data: list[AdsBudgetDecision]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        time_zone = self.time_zone

        campaigns = []
        for campaigns_item_data in self.campaigns:
            campaigns_item = campaigns_item_data.to_dict()
            campaigns.append(campaigns_item)

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "time_zone": time_zone,
                "campaigns": campaigns,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_budget_decision import AdsBudgetDecision  # noqa: PLC0415
        from ..models.ads_budget_decision_list_campaigns_item import AdsBudgetDecisionListCampaignsItem  # noqa: PLC0415

        d = dict(src_dict)
        currency = d.pop("currency")

        time_zone = d.pop("time_zone")

        campaigns = []
        _campaigns = d.pop("campaigns")
        for campaigns_item_data in _campaigns:
            campaigns_item = AdsBudgetDecisionListCampaignsItem.from_dict(campaigns_item_data)

            campaigns.append(campaigns_item)

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsBudgetDecision.from_dict(data_item_data)

            data.append(data_item)

        ads_budget_decision_list = cls(
            currency=currency,
            time_zone=time_zone,
            campaigns=campaigns,
            data=data,
        )

        ads_budget_decision_list.additional_properties = d
        return ads_budget_decision_list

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
